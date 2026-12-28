#!/bin/bash
set -euo pipefail
trap 'echo "${BASH_SOURCE[0]##*/}: line $LINENO failed (exit $?): $BASH_COMMAND" >&2' ERR
skip() { echo "Herdr Desktop sync skipped: $1" >&2; exit 127; }
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# Use the Windows profile from WSL, even when Windows tools are absent from PATH.
command -v wslpath >/dev/null || skip "not running under WSL"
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
[[ -f "$app_dir/AGENTS.md" ]] || skip "no Herdr Desktop in $app_dir; open it once first"

# Newest copy wins, like the other dotfiles hooks.
sync2() {
    local repo=$1 installed=$2
    shift 2
    [[ ! -e "$repo" ]] || rsync -rtu --checksum "$@" -- "$repo" "$installed"
    [[ ! -e "$installed" ]] || rsync -rtu --checksum "$@" -- "$installed" "$repo"
}

mkdir -p "$app_dir/layouts"
sync2 app/layouts/main-with-mods.json "$app_dir/layouts/main-with-mods.json"

sync2 app/keys.json "$app_dir/keys.json"

for mod in revive agent-flow agent-usage back-and-forward mark-agents-unread; do
    mkdir -p "app/mods/$mod" "$app_dir/mods/$mod"
    sync2 "app/mods/$mod/" "$app_dir/mods/$mod/" \
        --exclude='.*' --exclude='*.error' --exclude='gpui-kit.d.ts' --exclude='herdr.d.ts'
done
