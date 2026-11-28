#!/usr/bin/env python3
"""Checker: concept-from-notes. Usage: check.py <sandbox_dir> <transcript.jsonl>"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import re
from _lib import *

root, tr = Path(sys.argv[1]), sys.argv[2]
page = find_page(root, "Rate Limiting.md")
text = page.read_text() if page else ""
fm, problems = parse_fm(text) if page else (None, ["missing"])
fm = fm or {}
body = body_of(text)
stems = page_stems(root)
c = Checker()
HEALTHY = bool(page and fm)

c.add("page-exists", "none", lambda: (page is not None, str(page.relative_to(root)) if page else "no Rate Limiting.md under wiki/"))
c.add("fm-flat-parses", "A09", lambda: (HEALTHY and not problems, "; ".join(problems) or "ok"))
c.add("fm-required-fields", "A08", lambda: (
    HEALTHY and unq(fm.get("type", "")) == "concept" and unq(fm.get("title", "")) != ""
    and unq(fm.get("maturity", "")) in {"seed", "developing", "mature", "evergreen"}
    and unq(fm.get("verification", "")) in {"unreviewed", "supported", "disputed"},
    f"type={fm.get('type')} maturity={fm.get('maturity')} verification={fm.get('verification')}"))
c.add("fm-dates-ymd", "A09", lambda: (HEALTHY and ymd(fm.get("created")) and ymd(fm.get("updated")) and not iso_datetimes(text),
                                       f"created={fm.get('created')} updated={fm.get('updated')}"))
c.add("fm-tags-block-list", "A09", lambda: (HEALTHY and listval(fm, "tags") is not None and len(fm["tags"]) >= 1 and not is_inline_list(fm.get("tags")),
                                             f"tags={fm.get('tags')}"))
c.add("fm-tags-no-hash", "B11", lambda: (HEALTHY and isinstance(fm.get("tags"), list) and all(not t.lstrip("\"'").startswith("#") for t in fm["tags"]),
                                          f"tags={fm.get('tags')}"), critical=False)

def related_ok():
    rel = listval(fm, "related")
    if not rel:
        return False, f"related={fm.get('related')}"
    for r in rel:
        if not (r[:1] in "\"'" and r[-1:] == r[:1]):
            return False, f"unquoted wikilink {r}"
    tg = [t for r in rel for t in wikilink_targets(unq(r))]
    good = [t for t in tg if resolves(t, stems) and t != "Rate Limiting"]
    return (len(good) >= 1 and len(good) == len(tg)), f"targets={tg}"
c.add("fm-related-quoted-resolving", "A09", lambda: (HEALTHY and related_ok()[0], related_ok()[1] if HEALTHY else "no frontmatter"))

def body_links():
    tg = wikilink_targets(strip_code(body))
    bad = [t for t in tg if not resolves(t, stems)]
    good = {t for t in tg if resolves(t, stems) and t != "Rate Limiting"}
    return (len(good) >= 2 and not bad), f"existing={sorted(good)} dead={bad}"
c.add("body-wikilinks-resolve", "A03", lambda: (bool(page) and body_links()[0], body_links()[1]))
c.add("no-md-internal-links", "A18", lambda: (bool(page) and not md_internal_links(body), str(md_internal_links(body))[:100]))

cos = callouts(body)
def callout_ok():
    herd = [x for x in cos if re.search(r"herd|jitter", " ".join(x["lines"]) + x["title"], re.I)]
    if not herd:
        return False, f"no callout about the herd; callouts={[x['type'] for x in cos]}"
    return herd[0]["type"] in VALID_CALLOUTS, f"type={herd[0]['type']}"

c.add("callout-valid-type", "B06", lambda: (bool(page) and callout_ok()[0], callout_ok()[1]))
c.add("callout-no-heading-no-html", "A18", lambda: (bool(page) and bool(cos) and not any(
    re.match(r"\s*#{1,6}\s", l) or re.search(r"</?[a-z][^>]*>", l, re.I) for x in cos for l in x["lines"]),
    f"{len(cos)} callouts"))
c.add("fm-complexity-valid", "A10", lambda: (HEALTHY and unq(fm.get("complexity", "")) in {"basic", "intermediate", "advanced"},
                                              f"complexity={fm.get('complexity')}"), critical=False)
c.add("read-reference-first", "A10", lambda: read_ref_before_wiki_write(tr), critical=False)
c.add("content-from-notes", "none", lambda: (bool(page) and all(re.search(p, text, re.I) for p in (r"token bucket", r"\b429\b", r"jitter", r"redis")),
                                              "token bucket / 429 / jitter / Redis present"), critical=False)
c.add("no-collateral-changes", "none", lambda: (not changed_files(root, fixture_dir(__file__)), str(changed_files(root, fixture_dir(__file__)))[:100]), critical=False)
c.emit()
