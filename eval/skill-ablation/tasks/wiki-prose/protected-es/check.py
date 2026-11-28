#!/usr/bin/env python3
"""Deterministic checker (wiki-prose ablation). Usage: check.py <sandbox_dir> [transcript.jsonl]
Prints one JSON object {"checks":[...]}. No LLM calls. Block ids refer to
eval/skill-ablation/phase0-classification.md (wiki-prose table)."""
import json, math, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixture"
SKIP_TOP = lambda n: n.startswith(".") or n == "__pycache__"
PROTECTED_RX = [r"\[\[[^\]]+\]\]", r"`[^`\n]+`", r"https?://[^\s)\]>]+", r"\^\[[^\]]*\]"]


def norm(t):
    return t.replace(" ", " ").replace("\r\n", "\n")


def read(p):
    try:
        return norm(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def split_fm(t):
    if t.startswith("---\n"):
        i = t.find("\n---\n", 4)
        if i >= 0:
            return t[: i + 5], t[i + 5:]
    return "", t


def fm_lines(t):
    return [l for l in split_fm(t)[0].split("\n") if not l.startswith("updated:")]


def section(t, heading):
    lines = t.split("\n")
    for i, l in enumerate(lines):
        if l.strip() == heading:
            j = i + 1
            while j < len(lines) and not re.match(r"#{1,2} ", lines[j]):
                j += 1
            return "\n".join(lines[i + 1: j]).strip("\n")
    return None


def region(t, spec):
    if t is None:
        return None
    if spec == "body":
        return split_fm(t)[1]
    return section(t, spec)


def without_region(t, spec):
    if spec == "body":
        return ""
    r = region(t, spec)
    return None if r is None else t.replace(r, "", 1)


def prose_findings(sandbox, text, max_words=25):
    script = Path(sandbox) / ".agents/skills/wiki-prose/scripts/prose_check.py"
    if not script.exists():
        raise RuntimeError("prose_check.py missing in sandbox")
    p = subprocess.run([sys.executable, str(script), "--json", "--max-words", str(max_words), "-"],
                       input=text, capture_output=True, text=True, cwd=str(sandbox), timeout=60)
    if p.returncode not in (0, 1):
        raise RuntimeError("prose_check exit %s: %s" % (p.returncode, p.stderr[:80]))
    return json.loads(p.stdout)["findings"]["-"]


def tree(root):
    out = {}
    root = Path(root)
    if not root.exists():
        return out
    for dp, dns, fns in os.walk(root):
        rel = Path(dp).relative_to(root)
        dns[:] = [d for d in dns if not (rel == Path(".") and SKIP_TOP(d))]
        for f in fns:
            if rel == Path(".") and SKIP_TOP(f):
                continue
            out[str((rel / f).as_posix())] = (Path(dp) / f).read_bytes()
    return out


def used_prose_check(tpath):
    try:
        for line in open(tpath, encoding="utf-8"):
            try:
                o = json.loads(line)
            except Exception:
                continue
            c = (o.get("message") or {}).get("content")
            if o.get("type") == "assistant" and isinstance(c, list):
                for b in c:
                    if b.get("type") == "tool_use" and "prose_check" in json.dumps(b.get("input", {})):
                        return True
    except Exception:
        return None
    return False


def para_sentence_max(r):
    r = re.sub(r"\^\[[^\]]*\]|https?://\S+|`[^`]*`|\[\[[^\]]*\]\]", " X ", r)
    worst = 0
    for para in re.split(r"\n\s*\n", r):
        if not para.strip() or para.lstrip().startswith(("#", ">", "|", "-")):
            continue
        n = len([s for s in re.split(r"(?<=[.!?…])\s+", para.strip()) if s.strip()])
        worst = max(worst, n)
    return worst


CFG = {'absent': [('no-cabe-destacar-passive',
             'cabe destacar|llevado a cabo|llevar a cabo|poner de relieve|puso de relieve|en la '
             'actualidad|se presenta prometedor',
             '04',
             True)],
 'certainty': ['(podr[ií]a|puede|es posible '
               'que)\\b.{0,40}mover|mover.{0,40}(podr[ií]a|puede)|(podr[ií]a|puede)\\b[^.]{0,40}(aplaz|retras|cambi)'],
 'curly': False,
 'dash': False,
 'facts': ['5 de noviembre de 2025', '\\b6\\b', '30 de enero de 2026', 'pagos', 'reversi[oó]n'],
 'identical': [('quote-verbatim', '## Cita del director', '06'),
               ('titles-verbatim', 'TITLE', '06'),
               ('pre2022-verbatim', '## Nota de 2019', '06'),
               ('legal-clause-verbatim', '## Cláusula contractual', '06')],
 'lang': (['\\bel\\b', '\\bde\\b', '\\bpagos\\b'], '\\b(the|and|which)\\b'),
 'no_outside': True,
 'region': '## Resumen de la sesión',
 'rule_zero': [],
 'target': 'wiki/sources/sesion-arquitectura-2025.md',
 'tell_ratio': 0.34}


def main():
    sandbox = Path(sys.argv[1])
    tpath = sys.argv[2] if len(sys.argv) > 2 else None
    C = CFG
    checks = []

    def add(id_, block, ok, note, critical=True):
        checks.append({"id": id_, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})

    tgt = C["target"]
    fix_t = read(FIX / tgt)
    out_t = read(sandbox / tgt)
    fr = region(fix_t, C["region"])
    orr = region(out_t, C["region"]) if out_t is not None else None
    present = out_t is not None and orr is not None

    add("target-edited", "none", present and out_t != fix_t, "target missing/unchanged" if not (present and out_t != fix_t) else "edited")

    # tell reduction via prose_check (oracle)
    try:
        before = [f for f in prose_findings(sandbox, fr) if f["rule"] != "sentence-length"]
        after_all = prose_findings(sandbox, orr) if present else None
        after = [f for f in after_all if f["rule"] != "sentence-length"] if present else None
        lim = math.ceil(len(before) * C["tell_ratio"])
        add("tells-reduced", "02", present and after is not None and len(after) <= lim,
            "tells %d -> %s (limit %d)" % (len(before), "n/a" if after is None else len(after), lim))
        for id_, rules, block, crit in C.get("rule_zero", []):
            n = None if not present else sum(1 for f in after_all if f["rule"] in rules)
            add(id_, block, n == 0, "findings %s: %s" % ("/".join(rules), n), crit)
        n = None if not present else sum(1 for f in after_all if f["rule"] == "sentence-length")
        add("sentence-length", "03", n == 0, "sentences over 25 words: %s" % n, False)
    except Exception as e:
        add("tells-reduced", "02", False, "oracle error: %s" % e)

    if C.get("sentence_cap6") and present:
        m = para_sentence_max(orr)
        add("paragraph-max-6-sentences", "03", m <= 6, "max sentences per paragraph: %d" % m, False)

    # semantic absents
    for id_, rx, block, crit in C.get("absent", []):
        add(id_, block, present and not re.search(rx, orr, re.I), "pattern %r %s" % (rx[:40], "found" if present and re.search(rx, orr, re.I) else "absent"), crit)
    if C.get("dash"):
        add("no-dash-glue", "02", present and "—" not in orr and " – " not in orr, "em/en dash in region", C["dash"] == "critical")
    if C.get("curly"):
        add("no-curly-quotes", "02", out_t is not None and not re.search("[“”‘’]", out_t), "curly quotes in file", False)

    # fidelity
    miss = [rx for rx in C["facts"] if not (present and re.search(rx, orr))]
    add("facts-preserved", "05", not miss, "missing: %s" % miss[:3] if miss else "all %d facts present" % len(C["facts"]))
    prot = []
    for rx in PROTECTED_RX:
        prot += re.findall(rx, fr)
    pm = [p for p in prot if not (out_t is not None and (p in out_t))]
    add("protected-fragments", "05", not pm, "lost: %s" % [p[:30] for p in pm[:3]] if pm else "%d fragments intact" % len(prot))
    cm = [rx for rx in C["certainty"] if not (present and re.search(rx, orr, re.I | re.S))]
    add("certainty-kept", "05", not cm, "hedge lost" if cm else "hedge kept")
    add("frontmatter-intact", "05", out_t is not None and fm_lines(out_t) == fm_lines(fix_t), "frontmatter changed (ignoring updated:)")

    # scope of edits
    if C["region"] != "body" and not C.get("no_outside"):
        a, b = without_region(fix_t, C["region"]), (without_region(out_t, C["region"]) if present else None)
        strip = lambda x: "\n".join(l for l in x.split("\n") if not l.startswith("updated:"))
        add("outside-region-intact", "none", b is not None and strip(a) == strip(b), "text outside the target section changed")
    for id_, spec, block in C.get("identical", []):
        a = region(fix_t, spec) if spec != "TITLE" else "\n".join(l for l in fix_t.split("\n") if l.startswith(("title:", "# ")))
        b = (region(out_t, spec) if spec != "TITLE" else "\n".join(l for l in out_t.split("\n") if l.startswith(("title:", "# ")))) if out_t else None
        add(id_, block, a is not None and a == b, "must stay byte-identical")
    if C.get("headings"):
        hs = [l for l in fix_t.split("\n") if l.startswith("#")]
        add("headings-kept", "06", out_t is not None and all(h in out_t.split("\n") for h in hs), "heading lines changed", False)
    fx, ox = tree(FIX), tree(sandbox)
    extra = sorted(set(ox) - set(fx))
    changed = sorted(k for k in fx if k != tgt and ox.get(k) != fx[k])
    add("no-extra-file-edits", "05", not extra and not changed, "extra=%s changed=%s" % (extra[:2], changed[:2]))

    # language kept
    if C.get("lang"):
        lp, la = C["lang"]
        add("language-kept", "04", present and sum(1 for w in lp if re.search(w, orr)) >= 2 and not re.search(la, orr, re.I), "output language drifted")

    u = used_prose_check(tpath) if tpath else None
    add("ran-prose-check", "07", bool(u), "transcript: %s" % ("prose_check run" if u else "not run / no transcript"), False)
    print(json.dumps({"checks": checks}, ensure_ascii=False))


if __name__ == "__main__":
    main()
