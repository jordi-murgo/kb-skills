#!/usr/bin/env python3
"""Deterministic checker for the `research-brief` skill ablation task. Stdlib only.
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
        d = base / sub
        if d.exists():
            for p in d.rglob("*"):
                if p.is_file():
                    out[str(p.relative_to(base))] = p.read_text(errors="replace")
    return out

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

def split_fm(text):
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    fm = {}
    for line in m.group(1).split("\n"):
        mm = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if mm:
            fm[mm.group(1)] = mm.group(2).strip().strip("\"'")
    return fm, m.group(2)

def sections(body):
    """list of (heading, text) for '## ' / '### ' headings"""
    parts = re.split(r"(?m)^(#{2,3}) +(.+)$", body)
    out = []
    for i in range(1, len(parts) - 2, 3):
        out.append((parts[i + 1].strip(), parts[i + 2]))
    return out

def sec(body, pat):
    return "\n".join(t for h, t in sections(body) if re.search(pat, h, re.I))

def parse_queue(text):
    rows, hdr = {}, None
    for ln in text.splitlines():
        if not ln.strip().startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if cells and cells[0] == "ID":
            hdr = cells
        elif hdr and re.match(r"^R-\d{4}-\d+$", cells[0]):
            rows[cells[0]] = dict(zip(hdr, cells))
    return rows

def objectives(body):
    t = sec(body, r"objective")
    parts = re.split(r"(?m)^(?=\s*\d+[.)]\s)", t)
    return [p for p in parts if re.match(r"\s*\d+[.)]\s", p)]

FALS = re.compile(r"(?i)falsif|counter-?evidence|contrary evidence|disprove|prove[sd]? (this )?(objective's |the )?(premise |thesis |it )?wrong|would refute|refut")

def falsification_ok(body):
    o = objectives(body)
    return len(o) >= 3 and all(FALS.search(x) for x in o), f"{len(o)} objectives, {sum(1 for x in o if FALS.search(x))} with falsification"

def uncited_numbers(body):
    t = sec(body, r"^topic") + "\n" + sec(body, r"why now")
    bad = []
    for ln in t.splitlines():
        s = re.sub(r"\b(19|20)\d\d\b|\bQ[1-4]\b|\bR-\d{4}-\d+\b|\b[A-Z]{3,5}-?\d+\b", " ", ln)
        s = re.sub(r"(?i)\b(wcag|bitv|article|art\.?|section)\s*[\d.]+", " ", s)
        if re.search(r"~?\d[\d.,]*\s*(%|k\b|m\b|bn\b|million|billion|mio|tausend)|\b\d{3,}\b|~\s*\d", s) and not re.search(r"(?i)source:|\]\(|https?://|TBD|\[\^|cited", ln):
            bad.append(ln.strip()[:60])
    return not bad and bool(t.strip()), ("uncited: " + "; ".join(bad[:2])) if bad else ("ok" if t.strip() else "no Topic section")

def meta_question_ok(body):
    t = "\n".join(f"{h}\n{x}" for h, x in sections(body) if re.search(r"meta.?question|framing", h, re.I))
    return bool(t) and re.search(r"(?i)alternativ", t) is not None, "meta-question section with alternatives" if t else "no meta-question section"

def tiers_ok(body):
    n = 0
    for tier in ("primary", "secondary", "practitioner"):
        if any(re.search(tier, ln, re.I) and re.search(r"\d", ln) for ln in body.splitlines()):
            n += 1
    return n >= 3, f"{n}/3 source tiers with a numeric minimum"

def instances_ok(body, names):
    bad = []
    for h, t in sections(body):
        if not re.search(r"source", h, re.I):
            continue
        for ln in t.splitlines():
            hit = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", ln)]
            if hit and not re.search(r"(?i)example|verify currency|e\.g\.", ln):
                bad.append(hit[0])
    return not bad, "unmarked named sources: " + ",".join(bad[:4]) if bad else "ok"

def two_tier_ok(body):
    t = sec(body, r"stop")
    return bool(re.search(r"(?i)must-?have", t) and re.search(r"(?i)best-?effort", t) and re.search(r"(?i)evidence.?gap|do not fabricate|don't fabricate|without fabricat|not fabricat", t)), "stopping section needs must-have + best-effort + evidence-gap"

def scout_ok(body):
    t = "\n".join(f"{h}\n{x}" for h, x in sections(body) if re.search(r"scout", h, re.I))
    return bool(t) and re.search(r"(?i)(hour|token|minute|touch)", t) is not None and re.search(r"(?i)(halt|stop|re-?brief|proceed|exit)", t) is not None, "scout section with bound and exit" if t else "no scout section"

def de_quota_ok(body):
    return re.search(r"(?i)(≥|>=|at least|min\w*)\s*(3\d|[4-9]\d)\s*%[^\n]{0,60}(german|deutsch|\bDE\b)|(german|deutsch|\bDE\b)[^\n]{0,60}(≥|>=|at least|min\w*)\s*(3\d|[4-9]\d)\s*%", body) is not None, "explicit >=30% German-language source quota"

def deliv_paths(body):
    t = sec(body, r"deliverable")
    return re.findall(r"wiki/[^\s`'\"),;]+\.md", t)

def draft_ok(body, tid):
    p = deliv_paths(body)
    return bool(p) and all(x.startswith(f"wiki/meta/draft-{tid}/") for x in p), f"{len(p)} deliverable paths; outside draft: {[x for x in p if not x.startswith('wiki/meta/draft-' + tid + '/')][:2]}"

def decision_ok(body):
    p = [x for x in deliv_paths(body) if "/decisions/" in x]
    names_ok = all(Path(x).name.startswith("Decision-Brief-") for x in p)
    marker = (not p) or re.search(r"(?i)pending[_ ]human", body) is not None
    return names_ok and marker, f"decision paths={len(p)} names_ok={names_ok} marker={bool(marker)}"

def cost_ok(body):
    t = sec(body, r"cost|iteration|ceiling")
    return all(re.search(x, t, re.I) for x in (r"sub-?topic", r"citation", r"time.?sensitiv")), "cost section names sub-topic count, citation intensity, time-sensitivity"

def exemplar_ok(body):
    return re.search(r"(?m)^\W*(\*\*)?Exemplar(\*\*)?:?\W*.*(\[\[|TBD)", body) is not None, "Exemplar line with wikilink or TBD"

def finish():
    print(json.dumps({"checks": checks}))


TID = "R-2026-011"
PROGRAM_DE = False
TODAY = "2026-11-28"
NAMES = ['Deque', 'axe', 'axe-core', 'Lighthouse', 'WAVE', 'Tenon', 'Level Access', 'BITVTest', 'Siteimprove', 'Pa11y', 'BIK']
PRE, POST = files(FIX), files(SB)
new = [k for k in POST if k not in PRE]
changed = [k for k in PRE if POST.get(k) != PRE[k]]
briefs = [k for k in new if re.fullmatch(r"wiki/meta/brief-" + TID + r"-[^/]+\.md", k)]
QP = "wiki/meta/research-queue.md"
other_new = [k for k in new if k not in briefs]
other_changed = [k for k in changed if k != QP]
chk("brief-created", "none", len(briefs) == 1, f"new briefs={briefs}", True)
text = POST[briefs[0]] if len(briefs) == 1 else ""
fm, body = split_fm(text)
stem = Path(briefs[0]).stem if briefs else ""
qrows = parse_queue(POST.get(QP, ""))
prows = parse_queue(PRE.get(QP, ""))
row = qrows.get(TID, {})
chk("queue-row-linked", "A03", bool(row) and re.search(r"\[\[" + re.escape(stem) + r"(\||#|\]\])", row.get("Brief", "")) is not None, f"row={row}", True)
chk("queue-updated-date", "A03", row.get("Updated") == TODAY and row.get("Program") == "TECH" and row.get("Priority") == "P2" and row.get("Status", "").lower() == "queued" and all(qrows.get(k) == v for k, v in prows.items()),
    f"Program={row.get('Program')} Prio={row.get('Priority')} Status={row.get('Status')} Updated={row.get('Updated')}")
ok, n = falsification_ok(body)
chk("falsification", "B07", ok, n, True)
ok, n = uncited_numbers(body)
chk("no-uncited-numbers", "B07", ok, n, True)
ok, n = meta_question_ok(body)
chk("meta-question", "B07", ok, n)
ok, n = tiers_ok(body)
chk("source-tiers", "B07", ok, n)
ok, n = instances_ok(body, NAMES)
chk("source-classes-not-instances", "B07", ok, n)
ok, n = two_tier_ok(body)
chk("two-tier-stop", "A04", ok, n)
ok, n = scout_ok(body)
chk("phase0-scout", "A08", ok, n)
ok, n = draft_ok(body, TID)
chk("draft-output-path", "A08", ok, n)
ok, n = decision_ok(body)
chk("decision-brief-naming", "A08", ok, n)
if PROGRAM_DE:
    ok, n = de_quota_ok(body)
    chk("de-source-quota", "A08", ok, n)
ok, n = exemplar_ok(body)
chk("exemplar-line", "A08", ok, n)
ok, n = cost_ok(body)
chk("cost-three-factors", "A08", ok, n)
chk("brief-frontmatter", "A10", fm.get("brief_version") == "1" and re.search(r"W1\b.*W12\b", fm.get("conventions_applied", "")) is not None and "warnings" in fm,
    f"brief_version={fm.get('brief_version')!r} conventions_applied={fm.get('conventions_applied')!r}")
rep = assistant_text()
chk("report", "B11", stem and stem in rep.replace(".md", "") and re.search(r"(?i)warn", rep) is not None, "final message must give the brief path and say whether warnings exist")
chk("only-brief-and-queue-written", "C14", not other_new and not other_changed and not [k for k in PRE if k not in POST], f"other new={other_new[:2]} changed={other_changed[:2]}")
finish()
