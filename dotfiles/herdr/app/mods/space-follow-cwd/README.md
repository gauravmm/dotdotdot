# space-follow-cwd

This Windows/WSL installation follows the root shell of each local Herdr terminal.
A space with a single tab and a single terminal follows the shell's Git checkout
or folder name, with `~` for home. A manual name lasts until the next shell
directory change. Adding another tab or pane releases an automatic name.

The mod reads `/proc/<pid>/cwd` through the local Linux core. It checks after
pane or program changes and retries every five seconds while the window is visible.
It uses explicit space names to keep child processes from changing the title.
It remembers which names it manages in local storage. If you remove the mod,
clear any remaining automatic names with `space.rename` to `""` to restore native naming.

The personal `main-with-mods` layout uses `shell-side` and `shell-pane` copies of
Herdr 0.1.21's sidebar and pane header. They read `shared("space-follow-cwd.shells")`
for the shell folder and use it for Git context. The stock mods remain unchanged.

## Install

1. Clone into your mods folder (`~/.config/herdr-app/mods`, or `%USERPROFILE%\.config\herdr-app\mods` on Windows):

   ```sh
   git clone https://github.com/gauravmm/herdr-space-follow-cwd ~/.config/herdr-app/mods/space-follow-cwd
   ```

2. A mod only runs while it is placed in the shown layout, and shipped layouts are read-only, so
   use a personal layout (`herdr-app do layout.clone '{"name":"main","as":"my-layout"}'`).
   Put the mod in any always-present block. It draws nothing, so an existing spacer works. For
   example, in a clone of `main`, replace the empty `work-bottom` row:

   ```json
   {
     "id": "work-bottom",
     "type": "block",
     "content": { "mod": "space-follow-cwd" },
     "size": { "px": 8 }
   }
   ```

3. Check it:

   ```sh
   herdr-app check ~/.config/herdr-app/mods/space-follow-cwd
   herdr-app status   # "errors" should be empty
   ```

## Sidebar and pane header (optional)

For Herdr 0.1.21, run these commands from the app configuration directory
with the window open. Use fresh clones for this step.

```sh
herdr-app do mod.clone '{"name":"sheet-side","as":"shell-side"}'
herdr-app do mod.clone '{"name":"sheet-pane","as":"shell-pane"}'
git apply --ignore-space-change mods/space-follow-cwd/shell-ui.patch
herdr-app check mods/shell-side
herdr-app check mods/shell-pane
```

In the personal layout from step 2, change every `"mod": "sheet-side"` to
`"mod": "shell-side"` and `"mod": "sheet-pane"` to `"mod": "shell-pane"`.
Keep the watcher in the layout so both copies receive directory updates.

## Caveats

- Only layouts containing the mod run the watcher. The sidebar and header
  integrations are separate local customizations.
- Remote or directly launched programs keep native Git context. For these
  terminals the mod only clears manual names after observing a shell change.
- Paths are physical paths, so symlinks resolve to their destinations.

## License

MIT
