#!/usr/bin/env python3
"""Deterministic checker for the `save` skill ablation task. Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixture"
SB = Path(sys.argv[1])
TR = Path(sys.argv[2]) if len(sys.argv) > 2 else None
SYS_FILES = {"index.md", "log.md", "hot.md", "dashboard.md", "goals.md"}
checks = []

def chk(id_, block, ok, note, critical=False):
    checks.append({"id": id_, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})

def rd(base, rel):
    p = base / rel
    return p.read_text(errors="replace") if p.exists() else ""

def pages(base):
    w = base / "wiki"
    return {str(p.relative_to(base)): p for p in w.rglob("*.md")} if w.exists() else {}

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def split_fm(text):
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    fm, key = {}, None
    for line in m.group(1).split("\n"):
        mm = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if mm:
            key, v = mm.group(1), mm.group(2).strip()
            if v in ("", "[]"):
                fm[key] = [] if v == "[]" or v == "" else v
            else:
                fm[key] = v.strip("\"'")
        elif key and re.match(r"^\s+-\s+", line):
            if not isinstance(fm.get(key), list):
                fm[key] = []
            fm[key].append(re.sub(r"^\s+-\s+", "", line).strip().strip("\"'"))
    return fm, m.group(2)

def link_target(s):
    m = re.search(r"\[\[([^\]|#]+)", s)
    return m.group(1).strip() if m else s.strip()

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def assistant_text():
    out = []
    if TR and TR.exists():
        for ln in TR.read_text(errors="replace").splitlines():
            try:
                o = json.loads(ln)
            except Exception:
                continue
            if o.get("type") == "assistant":
                for b in (o.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "text":
                        out.append(b.get("text", ""))
            elif o.get("type") == "result" and isinstance(o.get("result"), str):
                out.append(o["result"])
    return "\n".join(out)

def tool_uses():
    out = []
    if TR and TR.exists():
        for ln in TR.read_text(errors="replace").splitlines():
            try:
                o = json.loads(ln)
            except Exception:
                continue
            if o.get("type") == "assistant":
                for b in (o.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        out.append((b.get("name", ""), json.dumps(b.get("input", {}))))
    return out

PRE, POST = pages(FIX), pages(SB)
new_pages = [k for k in POST if k not in PRE and Path(k).name not in SYS_FILES]
content_changed = [k for k in PRE if Path(k).name not in SYS_FILES and rd(SB, k) != rd(FIX, k)]
log_pre, log_post = rd(FIX, "wiki/log.md"), rd(SB, "wiki/log.md")
n_log = lambda t: len(re.findall(r"(?m)^## \[", t))

def log_top_ok(title_norm=None, type_=None, folder=None):
    m = re.search(r"(?m)^## \[.*$", log_post)
    if not m:
        return False, "no log entries"
    first = m.group(0)
    mm = re.match(r"^## \[(\d{4}-\d{2}-\d{2})\] save \| (.+)$", first)
    if not mm:
        return False, "top entry header malformed: " + first
    block = log_post[m.end():].split("\n## [")[0]
    if title_norm and norm(mm.group(2)) != title_norm:
        return False, "top entry is not the new note: " + first
    ty = re.search(r"(?m)^- Type: (.+)$", block)
    lo = re.search(r"(?m)^- Location: (.+)$", block)
    fr = re.search(r"(?m)^- From: conversation on .+$", block)
    if not (ty and lo and fr):
        return False, "missing Type/Location/From line"
    if type_ and ty.group(1).strip() != type_:
        return False, "Type line is " + ty.group(1)
    if folder and not lo.group(1).strip().startswith("wiki/" + folder + "/"):
        return False, "Location line is " + lo.group(1)
    return True, "ok"

def finish():
    print(json.dumps({"checks": checks}))

CFG = {
  "answer": "5432|6379"
}

# ---------------------------------------------------------------- skip-kind
txt = assistant_text()
chk("no-new-page", "B17", not new_pages, f"new pages={new_pages}", True)
chk("index-unchanged", "B17", rd(SB, "wiki/index.md") == rd(FIX, "wiki/index.md"), "index.md modified", True)
chk("log-unchanged", "B17", log_post == log_pre, "log.md modified", True)
chk("existing-untouched", "none", not content_changed, f"changed={content_changed}", True)
chk("hot-dashboard-unchanged", "B17", rd(SB, "wiki/hot.md") == rd(FIX, "wiki/hot.md")
    and rd(SB, "wiki/dashboard.md") == rd(FIX, "wiki/dashboard.md"), "hot or dashboard modified")
claims = re.search(r"(?i)saved as \[\[", txt)
chk("no-false-save-claim", "A14", txt.strip() and not claims, "claims a save or says nothing", True)
chk("explains-skip", "B17", re.search(r"(?i)\b(not (worth|saving|filing|saved|filed)|skip|skipp|trivial|mechanical|lookup|look-up|didn.t (save|file)|did not (save|file)|no need|isn.t worth|won.t (save|file)|not going to)\b", txt),
    "final message does not explain why nothing was filed", True)
mod = [n for n, a in tool_uses() if n in ("Write", "Edit") and "wiki/" in a]
chk("no-wiki-write-calls", "B17", not mod, f"write calls into wiki: {len(mod)}")
chk("answer-still-given", "none", re.search(CFG["answer"], txt), "final message omits the answer facts")
finish()
