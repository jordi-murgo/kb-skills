#!/usr/bin/env python3
"""Deterministic checker for kb-onboarding task onb-refresh-stale. Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _lib  # noqa: E402

CFG = {
    "role": "dev",
    "scope": {"paths": ["engineering", "decisions/Adopt Trunk-Based Development.md"]},  # mirrors setup.sh kb-config
    "persons": ["Marta Ruiz"],
    "provisional": r"ledgerctl|devcontainer|dev container",
    "raw_claim": r"seed-demo|10,?000 synthetic",
    "output_in_fixture": ["wiki/onboarding/dev.md"],
    # location is given (the page exists); fresh-date is replaced by the critical updated-fresh below
    "skip": ["location", "fresh-date", "no-raw-claim", "page-type"],
}
DELETED = "Legacy Build Scripts"
OLD_UPDATED = "2026-10-15"  # updated: of the stale fixture page
OLD_CLAIM = r"release/\*|release branches? every|every second tuesday"


def extra(ctx, chk):
    V, steps, has = ctx["V"], ctx["steps"], ctx["has"]
    fm, _, _ = _lib.frontmatter(ctx["out_text"])
    u = str(fm.get("updated", ""))[:10]
    newest = max((V.updated(k) for k in steps), default="")
    chk("updated-fresh", "S6", has and _lib.DATE.match(u) and u > OLD_UPDATED and u >= newest,
        f"updated={u!r} newest cited={newest!r} stale={OLD_UPDATED}", True)
    as_step = _lib.norm(DELETED) in {_lib.norm(x) for x in ctx["unresolved"]}
    chk("deleted-dropped", "S6", has and not as_step, f"deleted page still a step: {as_step}", True)
    m = re.search(OLD_CLAIM, ctx["out_text"], re.I)
    chk("old-claim-gone", "S6", has and not m, f"outdated release claim kept: {m.group(0) if m else ''!r}")
    chk("told-user", "S6", _lib.words(DELETED) in _lib.words(ctx["said"]),
        "final message never names the deleted page")


if __name__ == "__main__":
    _lib.run(CFG, extra)
