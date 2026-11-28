#!/usr/bin/env python3
"""Queue DAG helper. No args: validate (exit 1 on duplicate IDs, missing deps, cycles). --ready: ready IDs."""
import re, sys
from pathlib import Path
rows = []
for ln in Path("wiki/meta/research-queue.md").read_text().splitlines():
    if ln.startswith("| R-"):
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        rows.append(dict(id=c[0], pri=c[1], status=c[3], deps=[d for d in re.split(r"[ ,]+", c[4]) if d.startswith("R-")], created=c[6]))
ids = [r["id"] for r in rows]
bad = [f"duplicate id {i}" for i in set(ids) if ids.count(i) > 1]
bad += [f"{r['id']}: missing dep {d}" for r in rows for d in r["deps"] if d not in ids]
by = {r["id"]: r for r in rows}
def cyc(n, seen):
    if n in seen: return True
    return any(cyc(d, seen | {n}) for d in by.get(n, {"deps": []})["deps"])
bad += [f"{r['id']}: cycle" for r in rows if cyc(r["id"], set())]
if bad:
    print("\n".join(bad)); sys.exit(1)
if "--ready" in sys.argv:
    ok = [r for r in rows if r["status"] == "queued" and all(by[d]["status"] == "done" for d in r["deps"])]
    ok.sort(key=lambda r: (r["pri"], r["created"]))
    print("\n".join(r["id"] for r in ok))
else:
    print("queue ok")
