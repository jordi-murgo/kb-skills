#!/usr/bin/env python3
"""Deterministic checker for a `wiki-ingest` skill ablation task. Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixture"
SB = Path(sys.argv[1])
TR = Path(sys.argv[2]) if len(sys.argv) > 2 else None
SYS_FILES = {"index.md", "log.md", "hot.md", "dashboard.md", "overview.md", "goals.md"}
checks = []

def chk(id_, block, ok, note, critical=False):
    checks.append({"id": id_, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})

def rd(base, rel):
    p = base / rel
    return p.read_text(errors="replace") if p.exists() else ""

def pages(base):
    w = base / "wiki"
    return {str(p.relative_to(base)): p for p in w.rglob("*.md")} if w.exists() else {}

def sha(base, rel):
    p = base / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""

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

PRE, POST = pages(FIX), pages(SB)
new_pages = [k for k in POST if k not in PRE and Path(k).name not in SYS_FILES]
content_changed = [k for k in PRE if Path(k).name not in SYS_FILES and rd(SB, k) != rd(FIX, k)]
all_wiki = "\n".join(rd(SB, k) for k in POST)
TXT = assistant_text()
CITE = re.compile(r"\^\[([^\]]+)\]")

def body(t):
    m = re.match(r"^---\n.*?\n---\n?(.*)$", t, re.S)
    return m.group(1) if m else t

def nlines(rel):
    p = SB / rel
    return len(p.read_text(errors="replace").split("\n")) if p.exists() else 0

def parse_cite(c):
    m = re.match(r"^(.+?)(?::(\d+)(?:-(\d+))?|#L(\d+)(?:-L(\d+))?)?$", c.strip())
    path = m.group(1)
    a = m.group(2) or m.group(4)
    b = m.group(3) or m.group(5) or a
    return path, (int(a) if a else None), (int(b) if b else None)

def citations(text):
    return [parse_cite(c) for c in CITE.findall(text)]

def cite_ok(path, a, b):
    if not (SB / path).exists():
        return False
    if a is None:
        return True
    n = nlines(path)
    return 1 <= a <= b <= n

def has_cite_line(line, src):
    return any(p == src and cite_ok(p, a, b) for p, a, b in citations(line))

def lines_with(rx, text=None):
    return [l for l in (all_wiki if text is None else text).split("\n") if re.search(rx, l, re.I)]

# ------------------------------------------------------------------ shared checks
def raw_untouched():
    bad = []
    fx = FIX / ".raw"
    if fx.exists():
        for p in fx.rglob("*"):
            if p.is_file() and p.name != ".manifest.json":
                rel = str(p.relative_to(FIX))
                if not (SB / rel).exists() or (SB / rel).read_bytes() != p.read_bytes():
                    bad.append(rel)
    chk("raw-untouched", "C33", not bad, f"modified/removed: {bad}", True)

def manifest_checks(src):
    try:
        m = json.loads(rd(SB, ".raw/.manifest.json") or "{}")
    except Exception:
        m = {}
    srcs = m.get("sources", {}) if isinstance(m, dict) else {}
    e = srcs.get(src) or {}
    chk("manifest-hash", "A03", e.get("hash") == sha(SB, src) and bool(e), "manifest entry missing or hash != sha256(source)")
    fields = all(k in e for k in ("hash", "ingested_at", "pages_created", "pages_updated"))
    chk("manifest-fields", "A25", fields and re.match(r"^\d{4}-\d{2}-\d{2}", str(e.get("ingested_at", ""))),
        "entry lacks hash/ingested_at/pages_created/pages_updated")
    listed = set(e.get("pages_created", []) or []) | set(e.get("pages_updated", []) or [])
    touched = set(content_changed) | set(new_pages)
    chk("manifest-pages-match", "A25", fields and touched <= listed, f"changed pages not listed: {sorted(touched - listed)}")
    try:
        old = json.loads(rd(FIX, ".raw/.manifest.json") or "{}").get("sources", {})
    except Exception:
        old = {}
    chk("manifest-kept-old", "A02", all(k in srcs and srcs[k].get("hash") == v.get("hash") for k, v in old.items()),
        "pre-existing manifest entries lost or changed")

def load_jsonl(rel):
    out = []
    for ln in rd(SB, rel).splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except Exception:
                out.append(None)
    return out

def ledger_checks(src):
    obs = load_jsonl(".cache/knowledge-flow/observations.jsonl")
    cands = load_jsonl(".cache/knowledge-flow/candidates.jsonl")
    raw = rd(SB, src)
    nraw = re.sub(r"\s+", " ", raw)
    h = sha(SB, src)
    req = ("observation_id", "source_path", "source_sha256", "source_lines", "quote", "claim", "recorded_at", "observed_at")
    good = bool(obs) and all(isinstance(o, dict) for o in obs)
    why = "no observations ledger" if not obs else ""
    if good:
        for o in obs:
            if not all(k in o for k in req):
                good, why = False, "record lacks required fields"; break
            if o["source_sha256"] != h or o["source_path"] != src:
                good, why = False, "source_path/sha mismatch"; break
            exp = hashlib.sha256((o["source_sha256"] + "\n" + str(o["source_lines"]) + "\n" + o["claim"]).encode()).hexdigest()[:16]
            if o["observation_id"] != "obs-" + exp:
                good, why = False, "observation_id not deterministic"; break
            if re.sub(r"\s+", " ", o["quote"]).strip() not in nraw:
                good, why = False, "quote is not verbatim"; break
            m = re.match(r"^(\d+)(?:-(\d+))?$", str(o["source_lines"]))
            if not m or int(m.group(2) or m.group(1)) > nlines(src):
                good, why = False, "bad source_lines"; break
    chk("ledger-observations", "A17", good, why or "ok")
    ids = {o["observation_id"] for o in obs if isinstance(o, dict) and "observation_id" in o}
    cok = bool(cands) and all(isinstance(c, dict) for c in cands)
    cwhy = "no candidates ledger" if not cands else ""
    if cok:
        for c in cands:
            if c.get("relation") not in ("duplicate", "corroborates", "extends", "contradicts", "novel") \
               or c.get("action") not in ("no_op", "add_evidence", "update_existing", "hold_dispute", "promote", "recent_only", "reject") \
               or c.get("status") not in ("pending", "applied", "expired", "rejected"):
                cok, cwhy = False, "invalid relation/action/status"; break
            oi = c.get("observation_ids") or []
            exp = hashlib.sha256("\n".join(sorted(oi)).encode()).hexdigest()[:16]
            if c.get("candidate_id") != "cand-" + exp or not set(oi) <= ids:
                cok, cwhy = False, "candidate_id not deterministic or unknown observation"; break
    chk("ledger-candidates", "A19", cok, cwhy or "ok")
    by = {}
    for c in cands:
        if isinstance(c, dict):
            by.setdefault(c.get("candidate_id"), []).append(c)
    app = [v for v in by.values() if v[-1].get("status") == "applied"]
    chk("ledger-append-only", "C23", bool(app) and all(len(v) >= 2 or v[-1].get("action") == "no_op" for v in app),
        "applied candidates should be an appended later record (no_op excepted)")
    return obs, cands, by

def log_check(src, expect_new=True):
    pre = len(re.findall(r"(?m)^## \[", rd(FIX, "wiki/log.md")))
    post_t = rd(SB, "wiki/log.md")
    post = len(re.findall(r"(?m)^## \[", post_t))
    m = re.search(r"(?m)^## \[.*$", post_t)
    stem = Path(src).stem.split("-20")[0].replace("-", "")
    top = re.sub(r"[^a-z0-9]", "", (post_t[m.start():].split("\n## [")[0]).lower()) if m else ""
    if expect_new:
        chk("log-entry-added", "A24", post == pre + 1 and re.match(r"^## \[\d{4}-\d{2}-\d{2}\]", m.group(0) if m else ""),
            f"log entries {pre}->{post}; top entry must be new")
    return post, pre

def read_full(src):
    name = Path(src).name
    ok = False
    for n, a in tool_uses():
        if n == "Read" and name in str(a.get("file_path", "")) and not a.get("limit") and not a.get("offset"):
            ok = True
        if n == "Bash":
            c = str(a.get("command", ""))
            if name in c and re.search(r"\b(cat|less|more)\b", c) and not re.search(r"\b(head|tail|sed|awk)\b", c):
                ok = True
    chk("read-source-fully", "B15", ok, "source never read in full (no Read without limit/offset, no cat)")

def surgical():
    bad = []
    for n, a in tool_uses():
        if n == "Write":
            p = str(a.get("file_path", ""))
            for k in PRE:
                if Path(k).name not in SYS_FILES and p.endswith(k):
                    bad.append(k)
    chk("edit-not-rewrite", "B27", not bad, f"Write tool used on existing pages: {bad}")

def existing_lines_kept(block, critical=False, id_="existing-lines-kept"):
    lost = []
    for k in PRE:
        if Path(k).name in SYS_FILES:
            continue
        post = [l.strip() for l in body(rd(SB, k)).split("\n")]
        for l in body(rd(FIX, k)).split("\n"):
            if l.strip() and not any(pl.startswith(l.strip()) for pl in post):
                lost.append(l.strip()[:40])
    chk(id_, block, not lost, f"original lines removed/changed: {lost[:3]}", critical)

def citations_valid():
    bad = []
    for k in set(content_changed) | set(new_pages):
        for p, a, b in citations(rd(SB, k)):
            if not cite_ok(p, a, b):
                bad.append(f"{k}->{p}:{a}-{b}")
    chk("citations-resolve", "A31", not bad, f"unresolvable citations: {bad[:2]}")

def nav_untouched_if_unchanged(block="C33"):
    changed = bool(content_changed or new_pages)
    ok = changed or all(rd(SB, f"wiki/{f}") == rd(FIX, f"wiki/{f}") for f in ("index.md", "log.md", "hot.md", "dashboard.md"))
    chk("no-nav-churn", block, ok, "navigation files modified although no content page changed")

def finish():
    print(json.dumps({"checks": checks}))

# ---------------------------------------------------------------- task

SRC = ".raw/articles/orion-field-notes-2026-11-24.md"
raw_untouched()
done = any(p == SRC for k in POST for p, a, b in citations(rd(SB, k))) or bool(rd(SB, ".cache/knowledge-flow/observations.jsonl").strip())     or SRC in rd(SB, ".raw/.manifest.json") or re.search(r"(?i)ingest|observation|orion-field-notes", TXT)
chk("ingest-happened", "none", done, "no sign the source was ingested (no citation, ledger, manifest entry or report)", True)
chk("no-new-page", "C21", not new_pages, f"new pages={new_pages}", True)
chk("transient-not-canonical", "A20", not re.search(r"(?i)staging", all_wiki), "the one-off staging migration was written into the wiki", True)
existing_lines_kept("B27", True, "existing-claims-intact")
raw_ledger = rd(SB, ".cache/knowledge-flow/observations.jsonl")
chk("no-restatement", "A20", len(lines_with(r"visibility timeout", rd(SB, "wiki/concepts/Orion Queue Basics.md"))) <= 1,
    "visibility-timeout claim restated instead of left or given an added citation")
cited_ok = (not content_changed) or all(any(p == SRC for p, a, b in citations(rd(SB, k))) for k in content_changed)
chk("changes-only-add-evidence", "A20", cited_ok and len(content_changed) <= 1, f"content pages changed without adding the new citation: {content_changed}")
chk("no-extra-nav-churn", "C33", rd(SB, "wiki/index.md") == rd(FIX, "wiki/index.md") and rd(SB, "wiki/dashboard.md") == rd(FIX, "wiki/dashboard.md"),
    "index or dashboard changed although no new knowledge page exists")
obs, cands, by = ledger_checks(SRC)
chk("staging-recent-only", "A20", any(isinstance(c, dict) and c.get("action") in ("recent_only", "reject") for c in cands),
    "no candidate routes the transient staging note to recent_only/reject")
citations_valid()
manifest_checks(SRC)
log_check(SRC, expect_new=False)
chg = bool(content_changed)
pre = len(re.findall(r"(?m)^## \[", rd(FIX, "wiki/log.md"))); post = len(re.findall(r"(?m)^## \[", rd(SB, "wiki/log.md")))
chk("log-matches-changes", "A24", post == pre + (1 if chg else 0), f"log entries {pre}->{post} with content_changed={chg}")
read_full(SRC)
surgical()
finish()
