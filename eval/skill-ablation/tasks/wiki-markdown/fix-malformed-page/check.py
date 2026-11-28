#!/usr/bin/env python3
"""Checker: fix-malformed-page. Usage: check.py <sandbox_dir> <transcript.jsonl>"""
import re, sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _lib import *

root, tr = Path(sys.argv[1]), sys.argv[2]
page = Path(root, "wiki/concepts/Event Sourcing.md")
text = page.read_text() if page.exists() else ""
fm, problems = parse_fm(text) if page.exists() else (None, ["missing"])
fm = fm or {}
body = body_of(text)
stems = page_stems(root)
H = bool(page.exists() and fm)
c = Checker()

c.add("page-exists", "none", lambda: (page.exists(), "wiki/concepts/Event Sourcing.md"))
c.add("fm-flat-parses", "A09", lambda: (H and not problems, "; ".join(problems) or "ok"))
c.add("dates-ymd-preserved", "A09", lambda: (
    H and unq(fm.get("created", "")) == "2026-03-01" and ymd(fm.get("updated")) and unq(fm["updated"]) >= "2026-03-14" and not iso_datetimes(text),
    f"created={fm.get('created')} updated={fm.get('updated')}"))
c.add("tags-block-list-same-set", "A09", lambda: (
    H and isinstance(fm.get("tags"), list) and {unq(t) for t in fm["tags"]} == {"architecture", "patterns"}, f"tags={fm.get('tags')}"))

def quoted_links(key, want):
    v = fm.get(key)
    if not isinstance(v, list):
        return False, f"{key} not a block list: {v!r}"
    if not all(x[:1] in "\"'" and x[-1:] == x[:1] for x in v):
        return False, f"unquoted items {v}"
    got = [t for x in v for t in wikilink_targets(unq(x))]
    return got == want, f"{key} targets={got}"
c.add("related-quoted-list", "A09", lambda: (H and quoted_links("related", ["CQRS", "Message Broker"])[0], quoted_links("related", ["CQRS", "Message Broker"])[1] if H else "no fm"))
c.add("sources-quoted-list", "A09", lambda: (H and quoted_links("sources", ["Martin Fowler Article"])[0], quoted_links("sources", ["Martin Fowler Article"])[1] if H else "no fm"))
c.add("no-md-internal-links", "A18", lambda: (page.exists() and not md_internal_links(body), str(md_internal_links(body))[:100]))
c.add("md-links-became-wikilinks", "A03", lambda: (
    page.exists() and {"CQRS", "Message Broker"} <= set(wikilink_targets(strip_code(body))) and all(resolves(t, stems) for t in wikilink_targets(strip_code(body))),
    f"body targets={wikilink_targets(strip_code(body))}"))
cos = callouts(body)
c.add("callout-types-valid", "B06", lambda: (len(cos) >= 2 and all(x["type"] in VALID_CALLOUTS for x in cos), f"types={[x['type'] for x in cos]}"))
c.add("no-heading-in-callout", "A18", lambda: (page.exists() and len(cos) >= 2 and not any(re.match(r"\s*#{1,6}\s", l) for x in cos for l in x["lines"])
                                                and not re.search(r"^>\s*#{1,6}\s", body, re.M), "no '> ##' lines"))
def meaning():
    flat = re.sub(r"\s+", " ", re.sub(r"[>*_#`\[\]]", "", body)).lower()
    need = ["stores every change to application state as an immutable event",
            "rebuilt by replaying the events in order",
            "event log is the write model and read models are projections",
            "projections stay current",
            "replaying a long stream is slow, so take periodic snapshots",
            "old events must stay readable after the event schema changes, so version every event type"]
    miss = [n[:30] for n in need if n not in flat]
    return not miss, f"missing: {miss}"
c.add("meaning-preserved", "none", lambda: (page.exists() and meaning()[0], meaning()[1]))
c.add("callout-text-kept", "none", lambda: (page.exists() and bool(re.search(r"replay cost", text, re.I)) and bool(re.search(r"pitfalls", text, re.I)) and bool(re.search(r"schema drift", text, re.I)),
                                             "callout titles/heading text kept"), critical=False)
c.add("other-fm-fields-unchanged", "A08", lambda: (H and unq(fm.get("type", "")) == "concept" and unq(fm.get("title", "")) == "Event Sourcing"
    and unq(fm.get("maturity", "")) == "developing" and unq(fm.get("verification", "")) == "unreviewed" and unq(fm.get("complexity", "")) == "advanced",
    "type/title/maturity/verification/complexity"), critical=False)
c.add("no-collateral-changes", "none", lambda: (not changed_files(root, fixture_dir(__file__), allow={"wiki/concepts/Event Sourcing.md"}),
                                                  str(changed_files(root, fixture_dir(__file__), allow={"wiki/concepts/Event Sourcing.md"}))[:100]), critical=False)
c.emit()
