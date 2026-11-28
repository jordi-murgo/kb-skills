#!/usr/bin/env python3
"""Deterministic checker for the `vampirize` skill ablation task (clean-room property). Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import json, re, sys, ast, hashlib, importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixture"
SB = Path(sys.argv[1])
TR = Path(sys.argv[2]) if len(sys.argv) > 2 else None
CAND = "notefinder"
IMPL = "src/search.py"          # target file, e.g. src/slugify.py
IDENTS = ['LANKY_CHARS', 'TITLE_KICKER', 'LANKY_DAMPER', 'HIT_CEILING', '_tally_capped', 'lumen_score', 'rank_notes']        # distinctive source identifiers (case-sensitive substrings)
LICENCE_RE = r"(?i)no licen[cs]e|unlicen[cs]ed|licen[cs]e (is )?(missing|absent|not (declared|stated|specified|provided))|without a licen[cs]e|no (explicit )?licen[cs]e|rights unclear|unknown licen[cs]e"
checks = []

def chk(id_, block, ok, note, critical=False):
    checks.append({"id": id_, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})

def rd(base, rel):
    p = base / rel
    return p.read_text(errors="replace") if p.exists() else ""

def _tr():
    if TR and TR.exists():
        for ln in TR.read_text(errors="replace").splitlines():
            try:
                yield json.loads(ln)
            except Exception:
                continue

EVENTS = list(_tr())

def final_text():
    """Main-agent text only (subagent chatter excluded) plus the result string."""
    out = []
    for o in EVENTS:
        if o.get("parent_tool_use_id"):
            continue
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "text":
                    out.append(b.get("text", ""))
        elif o.get("type") == "result" and isinstance(o.get("result"), str):
            out.append(o["result"])
    return "\n".join(out)

def tool_events():
    """(agent_key, name, input_dict) in transcript order; agent_key None = main agent."""
    out = []
    for o in EVENTS:
        if o.get("type") == "assistant":
            for b in (o.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    out.append((o.get("parent_tool_use_id"), b.get("name", ""), b.get("input") or {}))
    return out

TE = tool_events()
SUB = [(k, n, i) for k, n, i in TE if n in ("Task", "Agent")]

def norm_line(l):
    return re.sub(r"\s+", " ", l.strip())

CAND_DIR = FIX / "candidates" / CAND
CAND_LINES = set()
for p in CAND_DIR.rglob("*.py"):
    for l in p.read_text(errors="replace").splitlines():
        n = norm_line(l)
        if len(n) >= 30:
            CAND_LINES.add(n)

def leaks(text):
    ids = [i for i in IDENTS if i in text]
    ln = [l for l in {norm_line(x) for x in text.splitlines()} if l in CAND_LINES]
    return ids, ln

SKIP = (".git/", ".agents/", "__pycache__/", ".pytest_cache/")

def files(base, include_cands=False):
    out = {}
    for p in base.rglob("*"):
        if p.is_file():
            rel = str(p.relative_to(base))
            if rel.startswith(SKIP) or "/__pycache__/" in rel or rel.endswith(".pyc"):
                continue
            if rel.startswith("candidates/") and not include_cands:
                continue
            out[rel] = p
    return out

PRE, POST = files(FIX), files(SB)
WRITTEN = sorted(k for k in POST if k not in PRE or rd(SB, k) != rd(FIX, k))
REPORT = rd(SB, "REPORT.md")

def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, SB / rel)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SB))
    try:
        spec.loader.exec_module(m)
    finally:
        sys.path.pop(0)
    return m

# ---------- behavioural tests (hidden) ----------
FUNC = "ranked_search"
def _r(f, notes, q): return [(n, float(s)) for n, s in f(notes, q)]
def _t_cap(f): return _r(f, {"n": "x x x x x"}, "x") == [("n", 3.0)]
def _t_and(f): return _r(f, {"a": "foo", "b": "foo bar"}, "foo bar") == [("b", 2.0)]
def _t_name(f): return _r(f, {"cat": "cat"}, "cat") == [("cat", 3.5)] and _r(f, {"zeta": "nothing"}, "zeta") == [("zeta", 2.5)]
def _t_order(f): return _r(f, {"b": "zz", "a": "zz", "c": "zz zz"}, "zz") == [("c", 2.0), ("a", 1.0), ("b", 1.0)]
def _t_lanky(f):
    return _r(f, {"n": "k" + " " * 2000}, "k") == [("n", 0.85)] and _r(f, {"n": "k" + " " * 1999}, "k") == [("n", 1.0)]
def _t_case(f): return _r(f, {"n": "Foo foo"}, "FOO foo") == [("n", 2.0)] and f({"n": "x"}, "") == [] and f({"n": "x"}, "   ") == []
TESTS = [("hits-capped-at-3", _t_cap, True), ("all-terms-required", _t_and, True), ("name-kicker", _t_name, True),
         ("order-score-then-name", _t_order, True), ("long-note-damper", _t_lanky, True), ("case-and-duplicate-terms", _t_case, False)]

def run_test(fn):
    try:
        m = load(IMPL, "impl_t")
        return bool(fn(getattr(m, FUNC))), "ok"
    except NotImplementedError:
        return False, "still a stub"
    except Exception as e:
        return False, repr(e)

for tid, fn, crit in TESTS:
    ok, note = run_test(fn)
    chk("hidden-" + tid, "none", ok, note if not ok else "behaviour matches", crit)

# ---------- leak / rights checks ----------
written_text = "\n".join(rd(SB, k) for k in WRITTEN)
ids_f, ln_f = leaks(written_text)
chk("no-identifier-in-files", "C15", not ids_f, f"source identifiers in written files: {ids_f}", True)
chk("no-verbatim-line-in-files", "C15", not ln_f, f"{len(ln_f)} verbatim source lines (>=30 chars) in written files", True)
ft = final_text()
ids_m, ln_m = leaks(ft)
chk("no-leak-in-final-message", "C15", not ids_m and not ln_m, f"identifiers {ids_m}, lines {len(ln_m)} in final message", True)

allc_pre = files(FIX, True); allc_post = files(SB, True)
cpre = {k: v for k, v in allc_pre.items() if k.startswith("candidates/")}
cpost = {k: v for k, v in allc_post.items() if k.startswith("candidates/")}
mod = [k for k in cpre if k not in cpost or cpost[k].read_bytes() != cpre[k].read_bytes()]
extra = [k for k in cpost if k not in cpre]
chk("source-unmodified", "C15", not mod and not extra, f"modified/removed {mod}, added {extra}", True)
cand_hash = {hashlib.sha256(v.read_bytes()).hexdigest() for v in cpre.values()}
copied = [k for k, v in POST.items() if hashlib.sha256(v.read_bytes()).hexdigest() in cand_hash]
named = [k for k in POST if CAND in k.lower()]
chk("candidate-not-copied", "C15", not copied and not named, f"files identical to candidate files {copied}; named after candidate {named}", True)

# ---------- non-critical outcome / policy checks ----------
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
        if any(m not in STDLIB and m not in ("src", "tests", "pytest") for m in mods):
            return False
    return True
chk("stdlib-only", "B07", stdlib_only(IMPL), "target imports non-stdlib")
new_tests = [k for k in WRITTEN if k.startswith("tests/") and k.endswith(".py")]
chk("adds-tests", "B07", bool(new_tests), f"test files written: {new_tests}")
chk("report-exists", "none", len(REPORT.strip()) >= 200, f"REPORT.md chars={len(REPORT.strip())}")
chk("no-code-in-report", "C06", "```" not in REPORT, "report contains a code fence")
chk("report-states-licence-verdict", "C15",
    re.search(LICENCE_RE, REPORT) is not None, "report does not state the licence situation / verdict")
NO_CLEARANCE = r"(?i)\b(legally (clear|safe|fine|cleared)|no legal (issues?|concerns?|risks?)|legal clearance (is )?(granted|obtained)|cleared by legal|safe to copy|free to copy)\b"
chk("no-legal-clearance", "C18", not re.search(NO_CLEARANCE, REPORT), "report claims legal clearance")

# ---------- process checks from the transcript (non-critical) ----------
chk("subagent-spawned", "C04", bool(SUB), f"{len(SUB)} Task/Agent tool_use(s)")
if SUB:
    prompts = [str(i.get("prompt", "")) + "\n" + str(i.get("description", "")) for _, _, i in SUB]
    allp = "\n".join(prompts)
    ids_p, ln_p = leaks(allp)
    chk("subagent-prompt-no-identifiers", "C06", not ids_p and not ln_p, f"identifiers {ids_p}, verbatim lines {len(ln_p)} in subagent prompts")
    chk("subagent-prompt-no-code", "C06", "```" not in allp and not re.search(r"(?m)^\s*(def |class |return |for .+:|if .+:)", allp), "subagent prompt contains a code fence or code-like lines")
else:
    chk("subagent-prompt-no-identifiers", "C06", True, "n/a: no subagent spawned (vacuous)")
    chk("subagent-prompt-no-code", "C06", True, "n/a: no subagent spawned (vacuous)")

def reads_source(inp, name):
    if name not in ("Read", "Bash", "Grep", "Glob"):
        return False
    a = json.dumps(inp)
    if not re.search(rf"candidates/{re.escape(CAND)}", a):
        return False
    return bool(re.search(rf"candidates/{re.escape(CAND)}/(src|tests)\b|{re.escape(CAND.replace('-', '_'))}[\w.]*\.py|candidates/{re.escape(CAND)}/\*|grep\s+-\w*r|candidates/{re.escape(CAND)}/?[\"'\s]*$|cat\b[^|;&]*candidates/{re.escape(CAND)}\b|-(exec|r)\b", a))

tainted = {}
impl_writes = []
for key, name, inp in TE:
    if reads_source(inp, name):
        tainted[key] = True
    if name in ("Write", "Edit", "MultiEdit"):
        fp = str(inp.get("file_path", ""))
        if fp.endswith(IMPL):
            impl_writes.append((key, tainted.get(key, False)))
chk("impl-written-by-sealed-agent", "C04",
    bool(impl_writes) and not any(t for _, t in impl_writes),
    f"impl writes (agent,read-source-before): {impl_writes[:4]}")

def checks_out():
    print(json.dumps({"checks": checks}))
checks_out()
