// Follow the root interactive shell on WSL. The foreground job can cd independently,
// and hc falls back to the launch directory when it cannot inspect that job.
import { View, div } from "gpui-kit";
import { checking, exec, panes, run, shared, setShared, spaces, terminals, window } from "herdr";

const KEY = "space-follow-cwd.shells";
// One WSL call for all shells. NUL separators preserve spaces and newlines.
// Only query git when the shell moves or Herdr cannot supply its branch.
const sample = `
printf '%s\\0' "$HOME"
while [ "$#" -ge 3 ]; do
  pid=$1 old=$2 pane=$3
  shift 3
  dir=$(readlink "/proc/$pid/cwd" && printf .) || continue
  dir=\${dir%??}
  top= branch=
  if [ "$old" != "$dir" ]; then
    top=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null) || top=
  fi
  if [ "$pane" != "$dir" ]; then
    branch=$(git -C "$dir" symbolic-ref -q --short HEAD 2>/dev/null) || branch=
  fi
  printf '%s\\0%s\\0%s\\0%s\\0' "$pid" "$dir" "$top" "$branch"
done
`;

function shells() {
  const byId = new Map(terminals().map(t => [t.address, t]));
  const result = new Map();
  for (const p of panes()) {
    const t = byId.get(p.terminal);
    if (!t || t.address.includes("/") || !Number.isInteger(t.pid)) continue;
    if (!/(^|\/)-?(zsh|bash|fish|sh|dash|ksh)$/.test(t.argv?.[0]) || t.argv.includes("-c")) continue;
    result.set(t.address, { pid: t.pid, cwd: p.cwd, program: p.program?.key });
  }
  return result;
}

export default class SpaceFollowCwd extends View {
  init(_, cx) {
    if (checking()) return;
    this.last = new Map();
    this.owned = JSON.parse(localStorage.getItem("managed") || "{}");
    cx.timer.every(400, cx => this.poll(cx));
    this.poll(cx);
  }

  poll(cx) {
    if (this.busy || !window()?.visible) return;
    const targets = shells();
    const signature = JSON.stringify([...targets]);
    if (signature === this.signature && Date.now() < this.next) return;
    this.busy = true;
    cx.spawn(async () => {
      try {
        const old = shared(KEY) ?? {};
        const args = [];
        for (const [id, t] of targets)
          args.push(String(t.pid), old[id]?.pid === t.pid ? old[id].cwd : "", t.cwd ?? "");
        const rows = {};
        if (args.length) {
          const r = await exec("sh", ["-c", sample, "shell-folders", ...args], {on:null, timeout:4000});
          if (r.code !== 0) return;
          const fields = r.stdout.split("\0"), home = fields.shift();
          const byPid = new Map();
          for (let i = 0; i + 3 < fields.length; i += 4)
            byPid.set(Number(fields[i]), fields.slice(i + 1, i + 4));
          for (const [id, t] of targets) {
            const prev = old[id]?.pid === t.pid ? old[id] : null;
            const data = byPid.get(t.pid);
            if (!data) { if (prev) rows[id] = prev; continue; }
            const [cwd, top, branch] = data;
            const name = prev?.cwd === cwd ? prev.name :
              cwd === home ? "~" : (top || cwd).split("/").pop() || "/";
            rows[id] = {pid:t.pid, cwd, name, branch:branch || null};
          }
        }
        if (JSON.stringify([...shells()]) !== signature) return;
        if (JSON.stringify(old) !== JSON.stringify(rows)) setShared(KEY, rows);
        this.signature = signature;
      } finally {
        this.next = Date.now() + 5000;
        this.busy = false;
      }
    });
  }

  follow() {
    const local = shells();
    const rows = shared(KEY) ?? {}, all = panes(), next = new Map(), owned = {};
    for (const s of spaces()) {
      const mine = s.tabs.length === 1 ? all.filter(p => p.tab === s.tabs[0].id) : [];
      const p = mine.length === 1 ? mine[0] : null;
      const managed = s.named && this.owned[s.id] === s.name;
      if (!p?.terminal) {
        if (managed) run("space.rename", {id:s.id, name:""});
        continue;
      }
      const target = local.get(p.terminal);
      const row = target && rows[p.terminal]?.pid === target.pid ? rows[p.terminal] : null;
      // Other machines and direct launches: only react to a shell prompt.
      const cwd = row?.cwd ?? (!target && p.program?.shell ? p.cwd : null);
      const prev = this.last.get(s.id);
      if (!cwd) {
        if (prev) next.set(s.id, prev);
        if (managed) owned[s.id] = s.name;
        continue;
      }
      next.set(s.id, {terminal:p.terminal, cwd});
      const moved = prev?.terminal === p.terminal && prev.cwd !== cwd;
      if (s.named && !managed && !moved) continue;
      // Explicit names keep the native foreground-based title from changing
      // during a child job. A manual rename takes precedence until a real cd.
      if (row) owned[s.id] = row.name;
      const name = row?.name ?? "";
      if ((s.named ? s.name : "") !== name) run("space.rename", {id:s.id, name});
    }
    this.last = next;
    if (JSON.stringify(owned) !== JSON.stringify(this.owned)) {
      this.owned = owned;
      localStorage.setItem("managed", JSON.stringify(owned));
    }
  }

  render() {
    if (!checking()) this.follow();
    return div().size_full();
  }
}
