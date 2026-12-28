#!/bin/bash
set -euo pipefail
trap 'echo "${BASH_SOURCE[0]##*/}: line $LINENO failed (exit $?): $BASH_COMMAND" >&2' ERR
skip() { echo "Herdr Desktop sync skipped: $1" >&2; exit 127; }
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# Find this machine's Herdr Desktop folder and its key bindings.
platform=windows # Linux uses the same Ctrl/Alt bindings as Windows.
[[ "$(uname -s)" != Darwin ]] || platform=macos
if [[ -n "${HERDR_APP_HOME:-}" ]]; then
    app_dir=$HERDR_APP_HOME
    if [[ "$app_dir" == [A-Za-z]:* ]]; then app_dir=$(wslpath -u "$app_dir"); fi
elif command -v wslpath >/dev/null; then
    # From WSL, use the Windows profile, even when Windows tools are absent from PATH.
    if ! powershell=$(command -v powershell.exe); then
        powershell=$(wslpath -u 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe')
    fi
    [[ -x "$powershell" ]] || skip "powershell.exe not found at $powershell"
    windows_app_dir=$("$powershell" -NoProfile -NonInteractive -Command '
        [Console]::OutputEncoding = [Text.Encoding]::UTF8
        if ($env:HERDR_APP_HOME) { $env:HERDR_APP_HOME }
        else { Join-Path $env:USERPROFILE ".config/herdr-app" }
    ' | tr -d '\r')
    app_dir=$(wslpath -u "$windows_app_dir")
else
    app_dir="$HOME/.config/herdr-app"
fi
[[ -f "$app_dir/AGENTS.md" ]] || skip "no Herdr Desktop in $app_dir; if it is installed, open it once first"

# Newest copy wins, like the other dotfiles hooks.
sync2() {
    local repo=$1 installed=$2
    shift 2
    [[ ! -e "$repo" ]] || rsync -rtu --checksum "$@" -- "$repo" "$installed"
    [[ ! -e "$installed" ]] || rsync -rtu --checksum "$@" -- "$installed" "$repo"
}

# The sync never deletes, so files dropped by a mod update are listed here. Otherwise
# the app's old copy would come back into the repository.
rm -f "$app_dir"/mods/mark-agents-unread/{menu,pins}.js

# Mods first, so the layout never names one that is missing.
for mod in revive agent-flow agent-usage back-and-forward mark-agents-unread \
    git-panel git-diff go-to space-follow-cwd shell-side shell-pane; do
    mkdir -p "app/mods/$mod" "$app_dir/mods/$mod"
    sync2 "app/mods/$mod/" "$app_dir/mods/$mod/" \
        --exclude='.*' --exclude='*.error' --exclude='gpui-kit.d.ts' --exclude='herdr.d.ts'
done

mkdir -p "$app_dir/layouts"
sync2 app/layouts/main-with-mods.json "$app_dir/layouts/main-with-mods.json"

# Last, because it stops with an error when the app holds unsaved key edits.
../uv.dotsh
"${HOME}/.local/bin/uv" run -q --script sync_keys.py "$platform" "$app_dir/keys.json"
