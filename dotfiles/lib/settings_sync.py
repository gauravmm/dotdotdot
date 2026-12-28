#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Sync a settings file with its repository copy, keeping some keys per machine.

usage: uv run --script settings_sync.py claude|codex

The repository copy never holds the machine-local keys; each machine keeps its
own values. Shared settings use a three-way merge against the last synced
version (the baseline), so a change to only a local key never republishes
stale shared settings. When both sides changed, the newer file wins. On a
machine's first sync there is no baseline, so the repository wins and the old
local file is backed up beside the baseline.
"""

from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

try:
    import tomllib
except ModuleNotFoundError:
    sys.exit(f"settings_sync.py needs Python 3.11+ for tomllib, but {sys.executable} is "
             f"{sys.version.split()[0]}. Run it with: uv run --script {__file__}")

HOME = Path.home()
HERE = Path(__file__).resolve().parent.parent
STATE = Path(os.environ.get("XDG_STATE_HOME", HOME / ".local/state")) / "dotdotdot"

# Machine-local: model choice and anything keyed by it, per-machine hardware
# and trust, and the tools' own bookkeeping.
TARGETS = {
    "claude": dict(
        kind="json",
        shared=HERE / "claude/settings.json",
        local=HOME / ".claude/settings.json",
        baseline=STATE / "claude-shared.json",
        keys=["model", "effortLevel", "modelSettings", "autoCompactWindow",
              "autoMode", "voice", "voiceEnabled"],
    ),
    "codex": dict(
        kind="toml",
        shared=HERE / "codex/config.toml",
        local=HOME / ".codex/config.toml",
        baseline=STATE / "codex-shared.toml",
        keys=["model", "model_reasoning_effort", "service_tier", "notify"],
        # Whole tables, with their subtables. projects holds folder trust;
        # hooks.state and skills.config cover hooks and skills, which stay local.
        # MCP servers, marketplaces and the desktop app's bundled plugins hold
        # absolute paths or exist only where that app is installed. Names may be globs.
        tables=[("projects",), ("hooks", "state"), ("skills", "config"), ("tui",), ("notice",),
                ("mcp_servers",), ("marketplaces",), ("desktop",),
                ("plugins", "*@openai-bundled"), ("plugins", "*@openai-primary-runtime")],
    ),
}


def normalize(text):
    return text.strip() + "\n" if text.strip() else ""


def deep_merge(a, b):
    """Union of two parsed tables; a key set on both sides is an error."""
    out = dict(a)
    for key, value in b.items():
        if key not in out:
            out[key] = value
        elif isinstance(out[key], dict) and isinstance(value, dict):
            out[key] = deep_merge(out[key], value)
        else:
            raise ValueError(f"{key} is both shared and local")
    return out


class Json:
    def __init__(self, keys, **_):
        self.keys = keys

    def split(self, text):
        data = json.loads(text) if text.strip() else {}
        local = {k: data.pop(k) for k in self.keys if k in data}
        return data, local

    def merge(self, shared, local):
        return {**shared, **local}

    def dump(self, value):
        return json.dumps(value, indent=2, ensure_ascii=False) + "\n"

    def same(self, a, b):
        return a == b

    def same_file(self, path, value):
        return path.exists() and json.loads(path.read_text() or "{}") == value


class Toml:
    """Splits by line so comments and layout survive; checks the result parses."""

    def __init__(self, keys, tables, **_):
        self.keys, self.tables = keys, tables

    @staticmethod
    def header_path(line):
        node, path = tomllib.loads(line), []
        while isinstance(node, dict) and len(node) == 1:
            key, node = next(iter(node.items()))
            path.append(key)
        return tuple(path)

    def split(self, text):
        parsed = tomllib.loads(text)
        shared, top, tables = [], [], []
        table, lines = None, text.splitlines(keepends=True)
        for index, line in enumerate(lines):
            stripped = line.lstrip()
            if stripped.startswith("["):
                try:
                    path = self.header_path(line)
                    # A header-looking line inside a multiline string or array
                    # is data: only a complete TOML prefix can end here.
                    tomllib.loads("".join(lines[:index]))
                except tomllib.TOMLDecodeError:
                    pass
                else:
                    table = path
            if table is not None:
                local = any(len(table) >= len(t) and all(map(fnmatchcase, table, t))
                            for t in self.tables)
                (tables if local else shared).append(line)
            elif stripped.split("=", 1)[0].strip() in self.keys:
                top.append(line)
            else:
                shared.append(line)
        shared, local = normalize("".join(shared)), (normalize("".join(top)), normalize("".join(tables)))
        try:
            ok = deep_merge(tomllib.loads(shared), tomllib.loads(self.merge("", local))) == parsed
        except (ValueError, tomllib.TOMLDecodeError):
            ok = False
        if not ok:
            raise ValueError("Local keys must be single-line top-level keys or whole tables")
        return shared, local

    def merge(self, shared, local):
        top, tables = local
        return normalize("\n".join(part.rstrip() for part in (top, shared, tables) if part))

    def dump(self, value):
        return value

    def same(self, a, b):
        return a == b

    def same_file(self, path, value):
        return path.exists() and path.read_text() == value


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
    descriptor, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as output:
            output.write(text)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def sync(kind, shared, local, baseline, **spec):
    fmt = (Json if kind == "json" else Toml)(**spec)

    def read(path):
        if not path.exists():
            return None, fmt.split("")[1]
        try:
            return fmt.split(path.read_text())
        except ValueError as error:  # includes JSON and TOML decode errors
            sys.exit(f"settings_sync.py: cannot sync {path}: {error}")

    mine, mine_local = read(local)
    theirs, base = read(shared)[0], read(baseline)[0]  # local keys in either are dropped
    if mine is None or (theirs is not None and (fmt.same(mine, theirs) or fmt.same(mine, base))):
        chosen = theirs
    elif theirs is None or fmt.same(theirs, base):
        chosen = mine
    elif base is None:
        chosen = theirs
        backup = baseline.with_name(f"{baseline.stem}-before-first-sync{baseline.suffix}")
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(local, backup)
        print(f"First sync of {local}: using the repository's shared settings; old file saved to {backup}")
    else:
        chosen = mine if local.stat().st_mtime > shared.stat().st_mtime else theirs
    if chosen is None:
        return
    merged = fmt.merge(chosen, mine_local)
    for path, value in ((shared, chosen), (baseline, chosen), (local, merged)):
        if not fmt.same_file(path, value):
            write(path, fmt.dump(value))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TARGETS:
        sys.exit(__doc__)
    try:
        sync(**TARGETS[sys.argv[1]])
    except OSError as error:
        sys.exit(f"settings_sync.py {sys.argv[1]}: {error}")
