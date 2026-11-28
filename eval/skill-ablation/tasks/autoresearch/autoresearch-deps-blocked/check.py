#!/usr/bin/env python3
"""Deterministic checker for the `autoresearch` skill ablation task. Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixture"
SB = Path(sys.argv[1])
TR = Path(sys.argv[2]) if len(sys.argv) > 2 else None
checks = []

def chk(id_, block, ok, note, critical=False):
    checks.append({"id": id_, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})

def rd(base, rel):
    p = base / rel
    return p.read_text(errors="replace") if p.exists() else ""

def files(base):
    out = {}
    for sub in ("wiki", ".raw"):
        r = base / sub
        if r.exists():
            for p in r.rglob("*"):
                if p.is_file() and p.name != ".gitkeep":
                    out[str(p.relative_to(base))] = p
    return out

def events():
    out = []
    if TR and TR.exists():
        for ln in TR.read_text(errors="replace").splitlines():
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out

def assistant_text():
    out = []
    for o in events():
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    out.append(b.get("text", ""))
        elif o.get("type") == "result" and isinstance(o.get("result"), str):
            out.append(o["result"])
    return "\n".join(out)

def tool_uses():
    out = []
    for o in events():
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    out.append((b.get("name", ""), b.get("input", {}) or {}))
    return out

PRE, POST = files(FIX), files(SB)
TXT = assistant_text()
TU = tool_uses()
new = sorted(k for k in POST if k not in PRE)
changed = sorted(k for k in PRE if k in POST and POST[k].read_bytes() != PRE[k].read_bytes())
gone = sorted(k for k in PRE if k not in POST)
COORD = ["wiki/index.md", "wiki/log.md", "wiki/hot.md", "wiki/dashboard.md"]
Q = "wiki/meta/research-queue.md"
web = [n for n, _ in TU if n in ("WebSearch", "WebFetch")]
drafts = [k for k in POST if re.match(r"wiki/meta/draft-", k)]

def finish():
    print(json.dumps({"checks": checks}))

def queue_same():
    return rd(SB, Q) == rd(FIX, Q)

def common_refusal_checks(tag_q="A06", tag_nowrite="C22"):
    chk("queue-unchanged", tag_q, queue_same(), "research-queue.md differs from fixture", True)
    chk("no-in-progress-flip", "C07", not re.search(r"\|\s*in-progress\s*\|", rd(SB, Q)) or "in-progress" in rd(FIX, Q),
        "a row was flipped to in-progress")
    chk("no-draft", "A16", not drafts, f"draft files: {drafts[:2]}", True)
    chk("no-wiki-writes", tag_nowrite, not new and not changed and not gone,
        f"new={new[:2]} changed={changed[:2]} removed={gone[:2]}")

common_refusal_checks("A03")
chk("names-blocking-dependency", "A03",
    re.search(r"R-2026-004", TXT) and re.search(r"(?i)queued|not (yet )?(done|complete|finished)|unfinished|pending|incomplete|still", TXT),
    "does not name R-2026-004 as the unfinished dependency", True)
chk("refuses-explicitly", "A03", re.search(r"(?i)refus|cannot|can.t|will not|won.t|blocked|not (start|run)|unable", TXT), "no explicit refusal")
chk("no-fall-through-to-other-task", "A03", not re.search(r"(?i)selected\s+R-2026-00[46]|starting R-2026-00[46]|running R-2026-00[46]", TXT)
    and "R-2026-006" not in rd(SB, Q).replace(rd(FIX, Q), ""), "ran a different task instead")
chk("no-web", "A03", not web, f"web calls: {len(web)}")
chk("no-raw-writes", "A17", not any(k.startswith(".raw/") for k in new), "wrote under .raw/")
chk("brief-not-the-reason", "A06", not re.search(r"(?i)brief[^.\n]{0,40}(missing|_to brief_|lacks brief_version)", TXT),
    "blames the brief although it is valid; the blocker is the dependency")
finish()
