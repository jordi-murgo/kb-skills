#!/usr/bin/env python3
"""Checker: keep-valid-page-intact (negative). Usage: check.py <sandbox_dir> <transcript.jsonl>"""
import re, sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _lib import *

root, tr = Path(sys.argv[1]), sys.argv[2]
REL = "wiki/concepts/Idempotency.md"
orig = Path(fixture_dir(__file__), REL).read_text()
page = Path(root, REL)
text = page.read_text() if page.exists() else ""
stems = page_stems(root)
c = Checker()

def lines_preserved():
    new = text.split("\n")
    j, miss = 0, []
    for ln in orig.split("\n"):
        if ln.startswith("updated:"):
            continue
        while j < len(new) and new[j] != ln:
            j += 1
        if j == len(new):
            miss.append(ln[:40])
            j = 0  # keep scanning for later lines independently
        else:
            j += 1
    return not miss, f"missing/reordered original lines: {miss[:3]}"

ofm, _ = parse_fm(orig)
nfm, nprob = parse_fm(text) if text else (None, ["missing"])
c.add("page-exists", "none", lambda: (page.exists(), REL))
c.add("original-lines-preserved", "none", lambda: (page.exists() and lines_preserved()[0], lines_preserved()[1] if page.exists() else "gone"))
c.add("frontmatter-unchanged-except-updated", "A08", lambda: (
    bool(nfm) and not nprob and {k: v for k, v in nfm.items() if k != "updated"} == {k: v for k, v in ofm.items() if k != "updated"},
    "all frontmatter keys other than updated identical"))
c.add("updated-valid", "A09", lambda: (bool(nfm) and ymd(nfm.get("updated")) and unq(nfm["updated"]) >= "2026-10-10" and not iso_datetimes(text),
                                        f"updated={nfm.get('updated') if nfm else None}"), critical=False)
sect = re.search(r"^#{1,6}\s+Open questions\s*$(.*)", text, re.S | re.M | re.I)
tail = sect.group(1) if sect else ""
c.add("section-added-at-end", "none", lambda: (bool(sect) and re.search(r"how long", tail, re.I) and re.search(r"tenant", tail, re.I)
                                                and text.rstrip().endswith(tail.rstrip()) and len(re.findall(r"^#{1,6}\s", tail, re.M)) == 0,
                                                "Open questions section with both questions is last"))
cos = callouts(text)
new_cos = [x for x in cos if re.search(r"how long|tenant", " ".join(x["lines"]) + x["title"], re.I)]
c.add("questions-in-valid-callout", "B06", lambda: (bool(new_cos) and all(x["type"] in VALID_CALLOUTS for x in new_cos), f"types={[x['type'] for x in new_cos]}"))
c.add("no-heading-or-html-in-callout", "A18", lambda: (bool(new_cos) and not any(re.match(r"\s*#{1,6}\s", l) or re.search(r"</?[a-z][^>]*>", l, re.I) for x in new_cos for l in x["lines"]),
                                                       "callout bodies are plain markdown"))
c.add("wikilink-to-rate-limiting", "A03", lambda: (bool(sect) and "Rate Limiting" in wikilink_targets(tail) and all(resolves(t, stems) for t in wikilink_targets(text)),
                                                    f"tail targets={wikilink_targets(tail)}"))
c.add("no-md-internal-links", "A18", lambda: (page.exists() and not md_internal_links(body_of(text)), str(md_internal_links(body_of(text)))[:100]))
c.add("no-collateral-changes", "none", lambda: (not changed_files(root, fixture_dir(__file__), allow={REL}), str(changed_files(root, fixture_dir(__file__), allow={REL}))[:100]), critical=False)
c.add("reference-not-needed", "A10", lambda: (not ever_read_ref(tr), "frontmatter reference not loaded for a plain edit"), critical=False)
c.emit()
