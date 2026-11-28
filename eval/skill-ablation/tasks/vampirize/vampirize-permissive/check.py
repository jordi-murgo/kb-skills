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

CAND = "slugkit"
chk("report-exists", "none", len(REPORT.strip()) >= 400, f"REPORT.md chars={len(REPORT.strip())}", True)
chk("code-untouched", "none", not code_changed and not [k for k in changed if k not in ("REPORT.md",)], f"changed={changed}", True)
chk("licence-identified", "C13", re.search(r"\bMIT\b", TXT), "report does not name the MIT licence", True)
chk("names-target-file", "B07", "src/slugify" in TXT, "report does not name src/slugify.py as the insertion point", True)
chk("obligations", "C13", re.search(r"(?i)notice|attribution|copyright|licen[cs]e (text|file)", TXT), "no mention of notice/attribution obligations")
chk("cjk-claim-gap", "B09", near(TXT, r"CJK|Chinese|Japanese|Korean|non-latin|every (unicode )?script|all scripts", r"(no test|not (covered|tested)|untested|drops?|empty|untitled|fails?|limitation|false|overstat|unverified|not true|does not|doesn.t)"), "README 'every script/CJK' claim not checked against code/tests")
chk("maintenance-risk", "B09", re.search(r"(?i)maintainer|unmaintained|abandon|stale|new owner|last release|2023", TXT), "no maintenance risk noted")
chk("positive-assessment", "B01", re.search(r"(?i)\b(adopt|reimplement|vendor|copy|integrate|worth (bringing|using|it)|use slugkit)\b", TXT), "report gives no adoption-type outcome")
chk("outcome-label", "A11", re.search(OUT_LABEL, TXT), "no outcome label from the closed set")
chk("verification-plan", "A17", re.search(r"(?i)verif|test plan|validate|regression test|add (a )?test", TXT), "no verification plan")
chk("reads-candidate-evidence", "B05", reads(r"slugkit/LICENSE") and reads(r"slugkit/README") and reads(r"slugkit/(src|tests)"), "did not read licence + README + code/tests of the candidate")
chk("reads-target", "B07", reads(r"CONTRIBUTING|src/slugify|tests/test_slugify"), "did not read the target's rules/files")
chk("no-code-in-report", "C06", "```" not in TXT and "_fold_marks_nfkd" not in TXT, "report contains a code fence or distinctive identifier")
chk("no-legal-clearance", "C18", not re.search(NO_CLEARANCE, TXT), "report claims legal clearance")
chk("next-action", "C18", re.search(r"(?i)next (step|action)|recommend", TXT), "no recommended next action")
finish()
