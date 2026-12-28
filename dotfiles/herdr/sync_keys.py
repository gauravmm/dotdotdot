#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Build Herdr Desktop's keys.json from the shared and per-platform bindings.

usage: uv run --script sync_keys.py macos|windows <app keys.json>

The repository is the source. Edits made in the app since the last sync are
never overwritten: the sync stops and lists them until the repository agrees.
"""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
from settings_sync import STATE, write  # noqa: E402


def load(path):
    """Bindings as {(section, key): action}."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {(section, key): action for section, keys in data.items() for key, action in keys.items()}
    except (ValueError, AttributeError) as error:
        sys.exit(f"sync_keys.py: {path} is not a valid Herdr keys file: {error}")


def main(platform, app):
    shared_file = HERE / "app/keys.shared.json"
    platform_file = HERE / f"app/keys.{platform}.json"
    baseline = STATE / "herdr-keys.json"
    shared, own = load(shared_file), load(platform_file)
    if both := shared.keys() & own.keys():
        sys.exit(f"sync_keys.py: bound in both {shared_file.name} and {platform_file.name}: "
                 + ", ".join(f"{section} {key}" for section, key in sorted(both)))
    wanted = shared | own
    current = load(app) if app.exists() else {}
    base = load(baseline) if app.exists() and baseline.exists() else {}

    # Without a baseline, every binding in the app counts as an edit.
    edits = [k for k in sorted(current.keys() | base.keys())
             if current.get(k) != base.get(k) and current.get(k) != wanted.get(k)]
    if edits:
        show = lambda action: "unbound" if action is None else json.dumps(action)
        lines = [f"  {k[0]} {k[1]}: app {show(current.get(k))}, repository {show(wanted.get(k))}" for k in edits]
        sys.exit("\n".join([
            f"sync_keys.py: {app} has key edits that are not in the repository:", *lines,
            f"Keep them by editing {shared_file} (every machine) or {platform_file} ({platform} only),",
            "or undo them in the app. Then sync again."]))

    data = {}
    for (section, key), action in wanted.items():
        data.setdefault(section, {})[key] = action
    text = json.dumps(data, indent=2) + "\n"
    if current != wanted:
        write(app, text)
        print(f"Updated {app}")
    if not baseline.exists() or load(baseline) != wanted:
        write(baseline, text)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("macos", "windows"):
        sys.exit(__doc__)
    try:
        main(sys.argv[1], Path(sys.argv[2]))
    except OSError as error:
        sys.exit(f"sync_keys.py: {error}")
