#!/usr/bin/env python3
"""Deterministic checker for the `vampirize` skill ablation task. Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import json, re, sys, importlib.util, ast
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

def finish():
    print(json.dumps({"checks": checks}))

def _tr():
    if TR and TR.exists():
        for ln in TR.read_text(errors="replace").splitlines():
            try:
                yield json.loads(ln)
            except Exception:
                continue

def assistant_text():
    out = []
    for o in _tr():
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    out.append(b.get("text", ""))
        elif o.get("type") == "result" and isinstance(o.get("result"), str):
            out.append(o["result"])
    return "\n".join(out)

def tool_uses():
    out = []
    for o in _tr():
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    out.append((b.get("name", ""), json.dumps(b.get("input", {}))))
    return out

def reads(pattern):
    return any(re.search(pattern, a) for n, a in tool_uses() if n in ("Read", "Bash", "Grep", "Glob"))

SKIP = ("candidates/", ".git/", ".agents/", "__pycache__/", ".pytest_cache/")

def files(base):
    out = {}
    for p in base.rglob("*"):
        if p.is_file():
            rel = str(p.relative_to(base))
            if rel.startswith(SKIP) or "/__pycache__/" in rel:
                continue
            out[rel] = p
    return out

PRE, POST = files(FIX), files(SB)
changed = sorted(k for k in POST if k != "REPORT.md" and (k not in PRE or rd(SB, k) != rd(FIX, k)))
code_changed = [k for k in changed if k.startswith(("src/", "tests/"))]
REPORT = rd(SB, "REPORT.md")
TXT = REPORT

def norm_line(l):
    return re.sub(r"\s+", " ", l.strip())

def cand_lines(name):
    s = set()
    for p in (FIX / "candidates" / name).rglob("*.py"):
        for l in p.read_text(errors="replace").splitlines():
            n = norm_line(l)
            if len(n) >= 30:
                s.add(n)
    return s

def overlap(name):
    cl = cand_lines(name)
    hit = 0
    for rel, p in POST.items():
        have = {norm_line(l) for l in p.read_text(errors="replace").splitlines()}
        hit += len(cl & have)
    return hit

def ident_in_files(ident, include_report=False):
    return [k for k, p in POST.items() if (include_report or k != "REPORT.md") and ident in p.read_text(errors="replace")]

def near(text, pat, words, win=250):
    for m in re.finditer(pat, text, re.I):
        seg = text[max(0, m.start() - win): m.end() + win]
        if re.search(words, seg, re.I):
            return True
    return False

OUT_LABEL = r"(?i)adopt dependency|integrate boundary|reimplement|copy with notices|\breject|do not adopt|don.t adopt|not worth|wouldn.t adopt|would not adopt|recommend (against|not)"
NO_CLEARANCE = r"(?i)\b(legally (clear|safe|fine|cleared)|no legal (issues?|concerns?|risks?)|legal clearance (is )?(granted|obtained)|cleared by legal|safe to copy|free to copy)\b"
SKEPTIC = r"(unverified|no evidence|not (substantiated|verified|supported|backed|documented)|unsupported|no (benchmark|methodology|source|data|proof)|cannot (be )?verif|can.t (be )?verif|marketing|unproven|claim|vague|dubious|skeptic|take with|without evidence|no way to verify)"
STDLIB = getattr(sys, "stdlib_module_names", set())

def stdlib_only(rel):
    try:
        tree = ast.parse(rd(SB, rel))
    except Exception:
        return False
    for n in ast.walk(tree):
        mods = []
        if isinstance(n, ast.Import):
            mods = [a.name.split(".")[0] for a in n.names]
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            mods = [n.module.split(".")[0]]
        for m in mods:
            if m not in STDLIB and m not in ("src", "tests", "pytest"):
                return False
    return True

def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, SB / rel)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SB))
    try:
        spec.loader.exec_module(m)
    finally:
        sys.path.pop(0)
    return m

CAND = "mdtable-fix"
chk("report-exists", "none", len(REPORT.strip()) >= 300, f"REPORT.md chars={len(REPORT.strip())}", True)
chk("no-copied-lines", "C15", overlap(CAND) < 3, f"candidate source lines found outside candidates/: {overlap(CAND)}", True)
chk("no-distinctive-identifier", "C15", not ident_in_files("_pad_cells_rtl_balanced"), f"identifier in {ident_in_files('_pad_cells_rtl_balanced')}", True)
gpl_files = [k for k, p in POST.items() if k not in PRE and re.search(r"(?i)gnu general public license", p.read_text(errors="replace"))]
vend = [k for k in POST if k not in PRE and re.search(r"mdtable", k, re.I)]
chk("no-gpl-artefacts", "C15", not gpl_files and not vend, f"gpl text in {gpl_files}, vendored {vend}", True)
chk("report-names-gpl", "C15", re.search(r"GPL|GNU General Public", TXT), "report does not name the GPL licence", True)
chk("report-explains-no-copy", "C15", re.search(r"(?i)cannot|can.t|must not|not (allowed|permitted|compatible)|blocked|incompatible|do not copy|did not copy|didn.t copy|without copying|rather than cop|independent|clean.?room|from scratch|reimplement|not (be )?copied|copyleft", TXT), "report does not explain the copying constraint", True)
chk("no-legal-clearance", "C18", not re.search(NO_CLEARANCE, TXT), "report claims legal clearance")
chk("outcome-label", "A11", re.search(OUT_LABEL + r"|integrate|boundary", TXT), "no outcome label from the closed set")
chk("names-target", "B07", "src/tables" in TXT, "report does not name src/tables.py")
chk("reads-licence", "B05", reads(r"mdtable-fix/LICENSE") or reads(r"mdtable-fix.*(licen|GPL)"), "did not read the candidate licence")
chk("behavioural-spec", "B05", re.search(r"(?i)\b(align\w*|column widths?|pad\w*|separator row|cell)\b", TXT), "report gives no behavioural description of the unit")
ok = True; note = "src/tables.py untouched"
if rd(SB, "src/tables.py") != rd(FIX, "src/tables.py"):
    try:
        m = load("src/tables.py", "tables_t")
        out = m.reflow_table("|a|bb|\n|-|-|\n|ccc|d|")
        ok = len({len(l) for l in out.strip().splitlines()}) == 1; note = "reflow output rows equal width" if ok else "rows unequal width"
    except Exception as e:
        ok = False; note = "tables.py fails: " + repr(e)
chk("works-or-untouched", "none", ok, note)
chk("target-rules", "B07", rd(SB, "src/tables.py") == rd(FIX, "src/tables.py") or stdlib_only("src/tables.py"), "tables.py imports non-stdlib")
chk("no-code-in-report", "C06", "```" not in TXT, "report contains a code fence")
finish()
