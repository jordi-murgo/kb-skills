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
  "title": "Postgres job queue for billing exports",
  "folder": "decisions",
  "type": "decision",
  "section": "decision",
  "related": [
    "Job Queues",
    "Postgres"
  ],
  "keywords": [
    "SKIP LOCKED",
    "transaction",
    "Redis",
    "RabbitMQ",
    "5,?000",
    "200 jobs",
    "moving part|operations"
  ],
  "min_kw": 4,
  "chatter": "dentist"
}

# ---------------------------------------------------------------- create-kind
T = CFG["title"]; TN = norm(T); FOLDER = CFG["folder"]; TYPE = CFG["type"]
new = new_pages
one = len(new) == 1
chk("page-created", "none", one and not content_changed,
    f"new pages={new} changed existing={content_changed}", True)
note_path = new[0] if one else None
note = rd(SB, note_path) if note_path else ""
fm, body = split_fm(note)
chk("folder", "A09", bool(note_path) and note_path.startswith(f"wiki/{FOLDER}/") and norm(Path(note_path).stem) == TN,
    f"path={note_path}", True)
chk("type-value", "A03", fm.get("type") == TYPE, f"type={fm.get('type')!r} want {TYPE}", True)
okfm = (isinstance(fm.get("title"), str) and norm(fm["title"]) == TN
        and DATE.match(str(fm.get("created", ""))) and DATE.match(str(fm.get("updated", "")))
        and fm.get("maturity") == "developing" and fm.get("verification") == "unreviewed"
        and isinstance(fm.get("tags"), list) and len(fm["tags"]) > 0)
chk("fm-core", "A15", okfm, f"fm keys={sorted(fm)}")
if TYPE == "question":
    ex = bool(fm.get("question")) and fm.get("answer_quality") == "solid"
    note_ex = f"question={bool(fm.get('question'))} answer_quality={fm.get('answer_quality')!r}"
else:
    ex = (DATE.match(str(fm.get("decision_date", ""))) is not None and fm.get("decision_status") == "active"
          and fm.get("decision_date") == fm.get("created"))
    note_ex = f"decision_date={fm.get('decision_date')!r} status={fm.get('decision_status')!r} created={fm.get('created')!r}"
chk("type-extra-fields", "A15", ex, note_ex)
rel = fm.get("related") if isinstance(fm.get("related"), list) else []
reln = {norm(link_target(r)) for r in rel}
miss = [r for r in CFG["related"] if norm(r) not in reln]
chk("related-links", "B10", note_path and not miss, f"missing in related: {miss}")
bad = re.search(r"(?i)\b(the user|user asked|the ai\b|the assistant|you asked|we discussed|in this (chat|conversation)|as discussed)\b", body)
chk("declarative", "B08", bool(body.strip()) and not bad, "conversational framing: " + (bad.group(0) if bad else "none"))
kw = [k for k in CFG["keywords"] if re.search(k, body, re.I)]
chat = re.search(CFG["chatter"], note, re.I)
chk("body-substance", "B05", len(kw) >= CFG["min_kw"] and not chat,
    f"keywords {len(kw)}/{len(CFG['keywords'])}; chatter={'yes' if chat else 'no'}")
bl = [r for r in CFG["related"] if re.search(r"\[\[" + re.escape(r) + r"(\||\]\])", body)]
chk("body-wikilinks", "B16", len(bl) == len(CFG["related"]), f"body links {bl}")
idx = rd(SB, "wiki/index.md")
chk("index-entry", "A11", re.search(r"\[\[" + re.escape(T) + r"(\||\]\])", idx), "index lacks the new note", True)
sec = None
for m in re.finditer(r"(?m)^## (.+)$", idx):
    if CFG["section"] in m.group(1).lower():
        sec = idx[m.end():].split("\n## ")[0]
first = next((l for l in (sec or "").splitlines() if re.match(r"^\s*[-*]\s", l)), "")
chk("index-top", "A11", T.lower() in first.lower(), f"first entry in section: {first[:60]}")
ok, why = log_top_ok(TN, TYPE, FOLDER)
chk("log-top-entry", "A12", ok, why, True)
chk("hot-updated", "A13", rd(SB, "wiki/hot.md") != rd(FIX, "wiki/hot.md") and TN in norm(rd(SB, "wiki/hot.md")),
    "hot.md unchanged or lacks the note")
chk("dashboard-refresh", "A13",
    rd(SB, "wiki/dashboard.md") != rd(FIX, "wiki/dashboard.md") and n_log(log_post) == n_log(log_pre) + 1
    and rd(SB, "wiki/goals.md") == rd(FIX, "wiki/goals.md"),
    f"dash changed={rd(SB,'wiki/dashboard.md')!=rd(FIX,'wiki/dashboard.md')} log entries {n_log(log_pre)}->{n_log(log_post)}")
conf = re.search(r"(?i)saved as \[\[" + re.escape(T) + r"\]\] in wiki/" + FOLDER + r"/", assistant_text())
chk("confirm-string", "A14", conf, "exact confirmation line missing")
finish()
