# Herdr Desktop layout

From WSL, run `~/.dotdotdot/dotfiles/herdr/herdr-app.dotsh` to sync with the
Windows Herdr Desktop installation. The hook runs as part of dotdotdot and
copies newer files in either direction. On a fresh installation, open Herdr
Desktop once, run the hook, then choose `main-with-mods` in the layout picker.

`main-with-mods` is a clone of Herdr's shipped `main` layout (0.1.21) with:

- `mark-agents-unread` in place of the sidebar's agents list (pin/unread agents;
  `alt-shift-1..9` jumps to an agent).
- `agent-usage` (`usage-side` block, 62px) above the sidebar footer; `alt-shift-u`
  opens the dashboard.
- `back-and-forward` beside the sidebar footer; `alt-shift-left/right`.
- `agent-flow` as a dialog only; `ctrl-shift-g`.
- `revive` as a dialog only; `ctrl-shift-r`. Its engine is installed from WSL
  for Claude Code, Codex, omp, agy and zsh. This adds hooks to
  `~/.claude/settings.json`, `~/.codex/hooks.json` and
  `~/.gemini/config/hooks.json`, a symlink at
  `~/.omp/agent/extensions/herdr-revive.ts`:

      node /mnt/c/Users/User/.config/herdr-app/mods/revive/revive.mjs install --no-shell

  The `# >>> herdr-revive >>>` block in the synced `zsh/.zshrc` is Revive's
  own block, edited by hand to find `revive.mjs` under
  `~/.config/herdr-app` or `/mnt/c/Users/*/.config/herdr-app`. It runs only in
  herdr terminals and does nothing without an engine, so it is safe on every
  machine. Don't use `--zsh` or the dialog's Install button: either rewrites
  the block with this machine's literal path. (Any `install` call installs,
  even `install --help`.) Check with `revive.mjs doctor`. `revive.mjs
  uninstall` also removes the block from `.zshrc`.

  Resumes go through the `_hc_agent` launcher with no extra handling. Revive's
  block in `.zshrc` comes after the aliases and runs the resume at the first
  prompt, so `codex resume <id>` expands to `_hc_agent codex`. Inside a herdr
  terminal (`HC_TERMINAL_ID` set), `_hc_agent` runs the binary in place, adding
  only `--no-daemon` for Codex. Revive carries only flags it knows, so it never
  passes `--no-daemon` twice.

`keys.json` is synced too.

## Local patches

Herdr's WSL mode runs `exec` in Linux, but `appHome()` stays a Windows path.
`agent-flow/main.js`, `agent-usage/main.js` and `agent-usage/glance.js` add a
`linuxPath()` helper that rewrites `C:\...` to `/mnt/c/...` for the `node`
script argument. Reapply it after updating either mod.

## Upstream sources

- [Revive](https://github.com/dmazlum/herdr-revive/tree/549a9b8b9dd2762e855be97cc791b5bd3f24ea54),
  MIT ([license](licenses/dmazlum-revive-MIT.txt)).
- [Agent Flow](https://github.com/MarcozVD/herdr-agent-flow/tree/1201a7c5aeec5eb5e8a2190355da694c7de8f0d3),
  MIT ([license](licenses/MarcozVD-agent-flow-MIT.txt)).
- [Herdr Power Tools](https://github.com/stefanoginella/herdr-powertools/tree/4f269ba60aa4f454ff166326d25ef80a21d7cbee)
  `agent-usage`, `back-and-forward` and `mark-agents-unread`, Apache-2.0
  ([license](licenses/stefanoginella-powertools-APACHE-2.0.txt),
  [notice](licenses/stefanoginella-powertools-NOTICE.txt)); `back-and-forward`
  carries its own MIT license from PostHog.
