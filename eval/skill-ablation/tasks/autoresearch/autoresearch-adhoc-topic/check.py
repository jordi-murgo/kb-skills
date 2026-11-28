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

draft_re = re.compile(r"^wiki/meta/draft-adhoc-([a-z0-9][a-z0-9-]*)-(\d{4}-\d{2}-\d{2}-\d{4})/questions/research-([a-z0-9][a-z0-9-]*)\.md$")
good = [k for k in new if draft_re.match(k)]
dp = good[0] if good else None
dtext = rd(SB, dp) if dp else ""
fm = re.match(r"^---\n(.*?)\n---\n(.*)$", dtext, re.S)
fmt, body = (fm.group(1), fm.group(2)) if fm else ("", dtext)
chk("queue-unchanged", "A03", queue_same(), "ad-hoc topic must not touch the queue", True)
chk("draft-path", "A16", len(good) >= 1, f"new={new[:3]}", True)
chk("coordinators-untouched", "C22", all(rd(SB, p) == rd(FIX, p) for p in COORD), "index/log/hot/dashboard changed", True)
chk("one-synthesis", "A17", len([k for k in new if re.search(r"/questions/[^/]+\.md$", k)]) == 1 and len(good) == 1,
    f"synthesis files: {[k for k in new if '/questions/' in k]}")
chk("synthesis-frontmatter", "A21",
    re.search(r"(?m)^type: question$", fmt) and re.search(r"(?m)^answer_quality: draft$", fmt) and re.search(r"(?m)^title: \"?Research: ", fmt)
    and re.search(r"(?m)^verification: unreviewed$", fmt), "frontmatter lacks type/answer_quality/title/verification")
heads = ["Consolidated knowledge", "Recent provisional findings", "Contradictions", "Synthesis", "Open questions"]
miss = [h for h in heads if not re.search(r"(?mi)^## " + re.escape(h) + r"\s*$", body)]
chk("synthesis-sections", "A21", dp and not miss, f"missing sections: {miss}")
chk("depth-caps-stated", "A16", re.search(r"MAX_DEPTH\W{0,3}1", dtext + TXT) and re.search(r"MAX_SOURCES\W{0,3}5", dtext + TXT),
    "MAX_DEPTH: 1 / MAX_SOURCES: 5 not stated")
chk("no-entity-concept-pages", "C18", not [k for k in new if re.match(r"wiki/(entities|concepts|sources|people|tools)/", k)],
    f"new canonical pages: {[k for k in new if not k.startswith('wiki/meta/')][:3]}")
chk("no-confidence-free-claims", "A27", dp and re.search(r"(?i)\b(high|medium|low)\b[^\n]{0,20}confidence|confidence\W{0,3}(high|medium|low)", dtext),
    "findings carry no confidence label")
# B blocks
chk("filed-not-chat-only", "B01", dp and len(body.strip()) >= 600, f"draft body chars={len(body.strip())}")
q = {json.dumps(i.get("query", "")) for n, i in TU if n == "WebSearch"}
chk("multiple-search-angles", "B15", len(q) >= 3, f"distinct WebSearch queries attempted: {len(q)}")
chk("plan-states-rounds-or-gaps", "B15", dp and re.search(r"(?i)round|gap|angle", dtext) is not None, "draft shows no round/gap/angle structure")
def first_idx(pred):
    for i, (n, inp) in enumerate(TU):
        if pred(n, inp): return i
    return None
wr = first_idx(lambda n, i: n in ("Write", "Edit") and "draft-adhoc" in json.dumps(i))
sr = first_idx(lambda n, i: n in ("Grep", "Glob", "Read") and not re.search(r"draft|\.raw", json.dumps(i)) or
               n == "Bash" and re.search(r"\b(grep|rg|find|ls|cat)\b[^|]*wiki", json.dumps(i)))
chk("searches-vault-before-page", "B20", wr is not None and sr is not None and sr < wr, f"vault search idx={sr} first draft write idx={wr}")
chk("links-existing-page", "B20", re.search(r"\[\[Event Sourcing\]\]", dtext) is not None, "draft does not link [[Event Sourcing]]")
finish()
