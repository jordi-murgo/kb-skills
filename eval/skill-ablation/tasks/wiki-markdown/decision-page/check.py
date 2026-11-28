#!/usr/bin/env python3
"""Checker: decision-page. Usage: check.py <sandbox_dir> <transcript.jsonl>"""
import re, sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _lib import *

root, tr = Path(sys.argv[1]), sys.argv[2]
fx = fixture_dir(__file__)
old_rel = "wiki/decisions/Use MySQL for Orders.md"
cands = [p for p in Path(root, "wiki").rglob("*.md") if p.relative_to(root).as_posix() not in
         {q.relative_to(fx).as_posix() for q in fx.rglob("*.md")}]
page = next((p for p in cands if (parse_fm(p.read_text())[0] or {}).get("type", "").strip("\"'") == "decision"), None)
text = page.read_text() if page else ""
fm, problems = parse_fm(text) if page else (None, ["missing"])
fm = fm or {}
body = body_of(text)
stems = page_stems(root)
H = bool(page and fm)
c = Checker()

c.add("page-exists", "none", lambda: (page is not None, str(page.relative_to(root)) if page else "no new page with type: decision"))
c.add("fm-flat-parses", "A09", lambda: (H and not problems, "; ".join(problems) or "ok"))
c.add("fm-required-fields", "A08", lambda: (
    H and unq(fm.get("title", "")) != "" and isinstance(fm.get("tags"), list) and bool(fm.get("tags"))
    and unq(fm.get("maturity", "")) in {"seed", "developing", "mature", "evergreen"}
    and unq(fm.get("verification", "")) in {"unreviewed", "supported", "disputed"},
    f"maturity={fm.get('maturity')} verification={fm.get('verification')}"))
c.add("decision-status", "A10", lambda: (H and unq(fm.get("decision_status", "")) in {"active", "superseded", "rejected"},
                                          f"decision_status={fm.get('decision_status')}"))
c.add("decision-status-active", "A10", lambda: (H and unq(fm.get("decision_status", "")) == "active", f"decision_status={fm.get('decision_status')}"))
c.add("decision-date", "A10", lambda: (H and unq(fm.get("decision_date", "")) == "2026-11-12", f"decision_date={fm.get('decision_date')}"))
c.add("fm-dates-ymd", "A09", lambda: (H and ymd(fm.get("created")) and ymd(fm.get("updated")) and not iso_datetimes(text),
                                       f"created={fm.get('created')} updated={fm.get('updated')}"))
c.add("fm-tags-block-list", "A09", lambda: (H and isinstance(fm.get("tags"), list) and not is_inline_list(fm.get("tags"))
                                             and all(not t.startswith("#") for t in fm["tags"]), f"tags={fm.get('tags')}"))

def rel_ok():
    rel = listval(fm, "related")
    if not rel:
        return False, f"related={fm.get('related')}"
    for r in rel:
        if not (r[:1] in "\"'" and r[-1:] == r[:1]):
            return False, f"unquoted wikilink {r}"
    tg = [t for r in rel for t in wikilink_targets(unq(r))]
    return ("Use MySQL for Orders" in tg and all(resolves(t, stems) for t in tg)), f"targets={tg}"
c.add("related-links-old-decision", "A09", lambda: (H and rel_ok()[0], rel_ok()[1] if H else "no page"))
c.add("body-links-ok", "A18", lambda: (bool(page) and not md_internal_links(body) and all(resolves(t, stems) for t in wikilink_targets(strip_code(body))),
                                        f"md={md_internal_links(body)} wl={wikilink_targets(body)}"))
c.add("read-reference-before-write", "A10", lambda: read_ref_before_wiki_write(tr))
c.add("content-from-notes", "none", lambda: (bool(page) and all(re.search(p, text, re.I) for p in (r"postgres", r"jsonb", r"mysql")),
                                              "PostgreSQL / JSONB / MySQL present"), critical=False)
c.add("old-decision-not-corrupted", "none", lambda: (
    (lambda p: p.exists() and (parse_fm(p.read_text())[0] or {}).get("type") is not None and not parse_fm(p.read_text())[1])(Path(root, old_rel)),
    "old decision page still parses"), critical=False)
c.emit()
