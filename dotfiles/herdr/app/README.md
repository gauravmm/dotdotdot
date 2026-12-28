# Herdr Desktop layout

Run `~/.dotdotdot/dotfiles/herdr/herdr-app.dotsh` to sync with this machine's
Herdr Desktop: the Windows installation from WSL, `~/.config/herdr-app` on macOS
and Linux, or `$HERDR_APP_HOME` when set. The hook runs as part of dotdotdot and
copies newer mod and layout files in either direction. On a fresh installation, open Herdr
Desktop once, run the hook, then choose `main-with-mods` in the layout picker.

`main-with-mods` is a clone of Herdr's shipped `main` layout (0.1.21) with:

- `mark-agents-unread` in place of the sidebar's agents list (pin/unread agents, and
  each agent's task list; `alt-shift-1..9` jumps to an agent, `alt-shift-p` to the
  next one needing attention).
- `agent-usage` (`usage-side` block, 62px) above the sidebar footer; `alt-shift-u`
  opens the dashboard.
- `git-panel` in place of the right panel's `changes` block. Clicking a file opens
  it in a `git-diff` pane.
- `go-to` as a popup only; `alt-shift-g`. Upstream uses `alt-p`, which Claude Code
  and zsh already use in the terminal.
- `back-and-forward` beside the sidebar footer; `alt-shift-left/right`.
- `space-follow-cwd` in the `work-bottom` spacer, which names a space after its
  shell's folder. `shell-side` and `shell-pane` are clones of Herdr 0.1.21's
  `sheet-side` and `sheet-pane` that read the folder it publishes.
- `agent-flow` as a dialog only; `ctrl-shift-g`.
- `revive` as a dialog only; `ctrl-shift-r`. The desktop app syncs
  the mod with this checkout. On every host, `herdr-app.dotsh` then copies
  the engine, package metadata, libraries and extensions one way into
  `~/.local/share/herdr/revive/`. Commit app updates here to distribute
  them. Changes in the deployed copy never flow back into the checkout.

  Claude and zsh use the deployed engine. To install additional local hooks,
  run `node ~/.local/share/herdr/revive/revive.mjs install --no-shell`.
  Keep the portable Claude commands when installing. Avoid the desktop
  Install button and `--zsh`, which write host-specific paths.
  Check with `node ~/.local/share/herdr/revive/revive.mjs doctor`.

  Resumes go through the `_hc_agent` launcher with no extra handling. Revive's
  block in `.zshrc` comes after the aliases and runs the resume at the first
  prompt, so `codex resume <id>` expands to `_hc_agent codex`. Inside a herdr
  terminal (`HC_TERMINAL_ID` set), `_hc_agent` runs the binary in place, adding
  only `--no-daemon` for Codex. Revive carries only flags it knows, so it never
  passes `--no-daemon` twice.

## Keys

`keys.json` is built from `keys.shared.json` (the mod shortcuts above) plus
`keys.macos.json` or `keys.windows.json` (also used on Linux). Change keys in
these files, not in the app. If the app's copy was edited, the sync stops and
lists the differences until you move them here or undo them. Herdr treats the
built file as customized, so new default shortcuts must be added here by hand.

`settings.json` and window state stay local to each machine.

## Local patches

Herdr's WSL mode runs `exec` in Linux, but `appHome()` stays a Windows path.
`agent-flow/main.js` adds a `linuxPath()` helper that rewrites `C:\...` to
`/mnt/c/...` for the `node` script argument. Reapply it after updating the mod.
The Power Tools mods are unmodified, without their `*.test.mjs` files.

The sync never deletes files. When an update drops a file from a mod, remove it
here and add it to the `rm` line in `sync-app.sh`.

## Upstream sources

- [Revive](https://github.com/dmazlum/herdr-revive/tree/549a9b8b9dd2762e855be97cc791b5bd3f24ea54),
  MIT ([license](licenses/dmazlum-revive-MIT.txt)).
- [Agent Flow](https://github.com/MarcozVD/herdr-agent-flow/tree/1201a7c5aeec5eb5e8a2190355da694c7de8f0d3),
  MIT ([license](licenses/MarcozVD-agent-flow-MIT.txt)).
- [space-follow-cwd](https://github.com/gauravmm/herdr-space-follow-cwd/tree/1045304),
  MIT. `shell-side` and `shell-pane` are modified copies of Herdr's own mods
  (Apache-2.0), patched with its `shell-ui.patch`.
- [Herdr Power Tools](https://github.com/stefanoginella/herdr-powertools/tree/188f2a892af77e20259316494f45615aea68449e)
  `agent-usage`, `mark-agents-unread`, `git-panel`, `git-diff` and `go-to`, and
  `back-and-forward` from the older
  [`4f269ba`](https://github.com/stefanoginella/herdr-powertools/tree/4f269ba60aa4f454ff166326d25ef80a21d7cbee),
  Apache-2.0
  ([license](licenses/stefanoginella-powertools-APACHE-2.0.txt),
  [notice](licenses/stefanoginella-powertools-NOTICE.txt)); `back-and-forward`
  carries its own MIT license from PostHog.
