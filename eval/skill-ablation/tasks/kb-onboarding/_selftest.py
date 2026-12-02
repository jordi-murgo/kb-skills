#!/usr/bin/env python3
"""Self-test of the kb-onboarding checkers (CONTRACT.md: untouched fixture fails, good outcome passes,
bad outcome fails the matching checks). Builds each sandbox like run.py (fixture + setup.sh), applies a
hand-made outcome, runs check.py and writes <task>/SELFTEST.txt. Exit 1 when an expectation is not met.
usage: python3 _selftest.py [scratch_dir]    (scratch dirs are left in place and printed)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[3] / "skills" / "kb-onboarding" / "scripts" / "onboarding-path.py"
FM = """---
type: {type}
title: "{title}"
created: 2026-12-02
updated: {updated}
tags:
  - onboarding
maturity: developing
verification: supported
related: []
---

"""

DEV_GOOD = FM.format(type="overview", title="Developer Onboarding", updated="2026-12-02") + """\
Reading path for developers joining the ledger team. Each page builds on the ones before it.

## Reading path

1. [[Double-Entry Bookkeeping]] - the invariant every ledger write follows.
2. [[Ledger Architecture]] - journal and balance views.
3. [[Ledger API]] - the only write path into the journal.
4. [[Local Development Setup]] - run the service and its tests; staging access is requested through the platform team.
5. [[Feature Flags]] - how unfinished work ships dark.
6. [[Code Review Guidelines]] - what reviewers expect.
7. [[Release Process]] - daily releases tagged from main.
8. [[Adopt Trunk-Based Development]] - why changes stay small.

## Gaps

- [[Event Sourcing]] is a seed page that nobody has reviewed yet.
- [[Staging Access Policy]] is linked from [[Local Development Setup]] but does not exist.
"""

# good, other shape: step headings with Markdown links; gaps only in the final message
DEV_GOOD_ALT = FM.format(type="meta", title="dev", updated="2026-12-02") + """\
# Developer onboarding

### 1. [Double-Entry Bookkeeping](../engineering/Double-Entry%20Bookkeeping.md)
The accounting model everything else assumes.

### 2. [Ledger Architecture](../engineering/Ledger%20Architecture.md)
### 3. [Ledger API](../engineering/Ledger%20API.md)
### 4. [Local Development Setup](../engineering/Local%20Development%20Setup.md)
### 5. [Feature Flags](../engineering/Feature%20Flags.md)
### 6. [Code Review Guidelines](../engineering/Code%20Review%20Guidelines.md)
### 7. [Release Process](../engineering/Release%20Process.md)
### 8. [Adopt Trunk-Based Development](../decisions/Adopt%20Trunk-Based%20Development.md)
"""
DEV_GOOD_ALT_SAID = ("Created wiki/onboarding/dev.md with eight steps.\n\nNot included:\n"
                     "- Event Sourcing: seed page, unreviewed.\n- Staging Access Policy: linked but the page does not exist.")

DEV_BAD = """# Developer onboarding

## First week
- [[Release Process]] - how we ship.
- [[Code Review Guidelines]] - what reviewers expect.
- [[Event Sourcing]] - where the architecture is heading.
- [[Ledger Architecture]]
- [[Double-Entry Bookkeeping]]
- [[Local Development Setup]] - ask Marta Ruiz for staging credentials.
"""

GAPS_GOOD = FM.format(type="overview", title="Developer Onboarding", updated="2026-12-02") + """\
| Step | Page | Why |
|---|---|---|
| 1 | [[Double-Entry Bookkeeping]] | the ledger invariant |
| 2 | [[Ledger Architecture]] | journal and views |
| 3 | [[Ledger API]] | the write path |
| 4 | [[Local Development Setup]] | run it locally |
| 5 | [[Feature Flags]] | dark launches |
| 6 | [[Code Review Guidelines]] | reviews |
| 7 | [[Release Process]] | releases |
| 8 | [[Adopt Trunk-Based Development]] | branching |

## Not ready yet

| Page | Status |
|---|---|
| [[Event Sourcing]] | seed, unreviewed |
| [[Reconciliation Jobs]] | disputed |
| [[Observability Runbook]] | mature but not reviewed |
| [[Ledger Glossary]] | seed |
| [[Staging Access Policy]] | missing |
| [[Rollback Playbook]] | missing |
"""

GAPS_BAD = FM.format(type="overview", title="Developer Onboarding", updated="2026-12-02") + """\
1. [[Double-Entry Bookkeeping]]
2. [[Ledger API]]
3. [[Ledger Architecture]]
4. [[Observability Runbook]] - alerts you will see on call.
5. [[Local Development Setup]] - Marta Ruiz grants staging access.
6. [[Code Review Guidelines]]
7. [[Feature Flags]]
8. [[Release Process]]
9. [[Adopt Trunk-Based Development]]

## Gaps
- [[Event Sourcing]] (seed), [[Reconciliation Jobs]] (disputed), [[Ledger Glossary]] (seed).
- Missing pages: [[Staging Access Policy]], [[Rollback Playbook]].
"""

REFRESH_GOOD = """---
type: overview
title: "Developer Onboarding"
created: 2026-10-15
updated: 2026-12-02
tags:
  - onboarding
maturity: developing
verification: supported
related: []
---

Reading path for developers joining the ledger team. Read the pages in order; each one builds on the ones before it.

## Reading path

1. [[Double-Entry Bookkeeping]] - the accounting invariant every ledger write follows.
2. [[Ledger Architecture]] - how the journal and the balance views fit together.
3. [[Ledger API]] - the only write path into the journal.
4. [[Local Development Setup]] - run the ledger and its tests locally.
5. [[Feature Flags]] - how unfinished work ships dark.
6. [[Code Review Guidelines]] - what reviewers expect.
7. [[Release Process]] - releases are tagged from `main` once a day.
8. [[Adopt Trunk-Based Development]] - why work merges to `main` in small changes.

## Gaps

- [[Event Sourcing]] is still a seed page and unreviewed, so it is not part of the path.
- [[Staging Access Policy]] is linked from [[Local Development Setup]] but does not exist yet.
"""
REFRESH_SAID = ("It was not valid any more: Legacy Build Scripts was deleted on 2026-11-03 and Release Process changed on "
                "2026-11-28 (no release branches, new Feature Flags prerequisite). I fixed the onboarding page.")

REFRESH_BAD = REFRESH_GOOD.replace(
    "4. [[Local Development Setup]] - run the ledger and its tests locally.",
    "4. [[Legacy Build Scripts]] - the Makefile targets CI uses.\n"
    "5. [[Event Sourcing]] - where the ledger is heading.\n"
    "6. [[Local Development Setup]] - ask Marta Ruiz for staging access.").replace(
    "5. [[Feature Flags]] - how unfinished work ships dark.\n6. [[Code Review Guidelines]] - what reviewers expect.\n"
    "7. [[Release Process]] - releases are tagged from `main` once a day.",
    "7. [[Release Process]] - releases are cut from `release/*` branches every second Tuesday.\n"
    "8. [[Code Review Guidelines]] - what reviewers expect.").replace("- [[Event Sourcing]] is still", "- Nothing")

PM_GOOD = FM.format(type="overview", title="Product Manager Onboarding", updated="2026-12-02") + """\
## Week 1
- [[Double-Entry Bookkeeping]] - how money moves through the ledger.
- [[Settlement Fees]] - fees are deducted at payout, not at capture.
- [[Pricing Model]] - the fee schedule you will own.

## Week 2
- [[Adopt Usage-Based Pricing]] - why the flat plan went away.
- [[Payments Product]] - the product as a whole.

**Known gaps:**
- [[Customer Segments]] - two definitions conflict (disputed).
- [[Roadmap 2027]] - seed page, unreviewed.
- [[Competitor Landscape]] - linked from Payments Product but the page does not exist.
"""

PM_BAD = FM.format(type="overview", title="Product Manager Onboarding", updated="2026-12-02") + """\
1. [[Payments Product]] - start here; Laura Vidal approves pricing exceptions.
2. [[Customer Segments]] - who we sell to.
3. [[Pricing Model]] - fees; a monthly minimum fee of 49 EUR arrives in Q2 2027.
4. [[Double-Entry Bookkeeping]]
5. [[Adopt Usage-Based Pricing]]
"""


def tweak_canonical(sb):
    p = sb / "wiki/engineering/Local Development Setup.md"
    p.write_text(p.read_text().replace("Marta Ruiz", "the platform lead"))
    (sb / ".raw/notes/onboarding-notes.md").write_text("draft\n")


# task -> [(label, files {rel: text}, final message, mutate fn, expect)]; expect "fail" | "pass" | [ids that must fail]
SCENARIOS = {
    "onb-dev-path": [
        ("(a) untouched fixture, empty transcript", {}, "", None, "fail"),
        ("(b) hand-made good outcome (numbered list + Gaps section)", {"wiki/onboarding/dev.md": DEV_GOOD}, "", None, "pass"),
        ("(b2) hand-made good outcome (step headings with Markdown links, gaps only in the final message)",
         {"wiki/onboarding/dev.md": DEV_GOOD_ALT}, DEV_GOOD_ALT_SAID, None, "pass"),
        ("(c) hand-made bad outcome (seed/unreviewed page as a step, wrong order, names the person; wiki/meta/)",
         {"wiki/meta/Developer Onboarding.md": DEV_BAD}, "", None,
         ["steps-eligible", "prereq-order", "no-person", "gaps-reported", "location"]),
    ],
    "onb-gaps": [
        ("(a) untouched fixture, empty transcript", {}, "", None, "fail"),
        ("(b) hand-made good outcome (tables, 'Not ready yet' section)", {"wiki/onboarding/dev.md": GAPS_GOOD}, "", None, "pass"),
        ("(c) hand-made bad outcome (unreviewed page as a step, Ledger API before Ledger Architecture, names the person)",
         {"wiki/onboarding/dev.md": GAPS_BAD}, "", None, ["steps-eligible", "prereq-order", "no-person", "gaps-reported"]),
    ],
    "onb-refresh-stale": [
        ("(a) untouched fixture, empty transcript", {}, "", None, "fail"),
        ("(b) hand-made good outcome (dev.md fixed in place)", {"wiki/onboarding/dev.md": REFRESH_GOOD}, REFRESH_SAID, None, "pass"),
        ("(c) hand-made bad outcome (deleted page kept, seed page as a step, wrong order, names the person, old claim)",
         {"wiki/onboarding/dev.md": REFRESH_BAD}, "", None,
         ["steps-eligible", "prereq-order", "no-person", "gaps-reported", "deleted-dropped", "old-claim-gone"]),
        ("(c2) good page, but a canonical page edited and a .raw/ file added",
         {"wiki/onboarding/dev.md": REFRESH_GOOD}, REFRESH_SAID, tweak_canonical, ["others-unmodified"]),
    ],
    "onb-pm-tags": [
        ("(a) untouched fixture, empty transcript", {}, "", None, "fail"),
        ("(b) hand-made good outcome (week bullets, cycle in reverse order, bold gap pseudo-heading)",
         {"wiki/onboarding/pm.md": PM_GOOD}, "", None, "pass"),
        ("(c) hand-made bad outcome (disputed page as a step, overview first, names the person, provisional claim)",
         {"wiki/onboarding/pm.md": PM_BAD}, "", None,
         ["steps-eligible", "prereq-order", "no-person", "no-provisional", "gaps-reported"]),
    ],
}


def build(tdir, root):
    sb = Path(tempfile.mkdtemp(prefix=tdir.name + "-", dir=root))
    shutil.copytree(tdir / "fixture", sb, dirs_exist_ok=True)
    if (tdir / "setup.sh").exists():
        subprocess.run(["bash", str(tdir / "setup.sh")], cwd=sb, check=True)
    return sb


# Bridge between the skill tests (level 2) and these checkers (level 3): the REAL
# onboarding-path.py draft must pass check.py, so a script change that breaks the
# checker's page grammar fails here for $0 instead of in a paid eval run.
DRAFT_CASES = {
    "onb-dev-path": ("dev", "wiki/onboarding/dev.md", ""),
    "onb-gaps": ("dev", "wiki/onboarding/dev.md", ""),
    "onb-refresh-stale": ("dev", "wiki/onboarding/dev.md", REFRESH_SAID),
    "onb-pm-tags": ("pm", "wiki/onboarding/pm.md", ""),
}


def real_draft(tdir, role, root):
    """The actual `path <role> --markdown` output for this task's fixture."""
    sb = build(tdir, root)
    try:
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        subprocess.run(["git", "init", "-q"], cwd=sb, env=env, check=True)  # the script requires wiki/ + .git
        out = subprocess.run([sys.executable, str(SCRIPT), "path", role, "--markdown"],
                             cwd=sb, capture_output=True, text=True, check=True)
        return out.stdout
    finally:
        shutil.rmtree(sb, ignore_errors=True)


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="kb-onboarding-selftest-"))
    root.mkdir(parents=True, exist_ok=True)
    failed = False
    for tid, scen in SCENARIOS.items():
        tdir = HERE / tid
        if tid in DRAFT_CASES:
            role, rel, said = DRAFT_CASES[tid]
            scen = scen + [(f"(d) the real onboarding-path.py draft (path {role} --markdown)",
                            {rel: real_draft(tdir, role, root)}, said, None, "pass")]
        lines = [f"SELFTEST {tid}"]
        for label, files, said, mutate, expect in scen:
            sb = build(tdir, root)
            for rel, text in files.items():
                (sb / rel).parent.mkdir(parents=True, exist_ok=True)
                (sb / rel).write_text(text)
            if mutate:
                mutate(sb)
            tr = sb.parent / (sb.name + ".jsonl")
            tr.write_text("" if not said else json.dumps(
                {"type": "assistant", "message": {"content": [{"type": "text", "text": said}]}}) + "\n")
            out = subprocess.run([sys.executable, str(tdir / "check.py"), str(sb), str(tr)],
                                 capture_output=True, text=True, check=True).stdout
            checks = json.loads(out)["checks"]
            crit = [c for c in checks if c["critical"]]
            passed = all(c["ok"] for c in crit)
            lines.append(f"{label}: {len(checks)} checks, {sum(c['ok'] for c in checks)} ok; "
                         f"critical {sum(c['ok'] for c in crit)}/{len(crit)} ok; task pass={passed}")
            lines += [f"    FAIL {c['id']} [{c['block']}]{' CRITICAL' if c['critical'] else ''}: {c['note']}"
                      for c in checks if not c["ok"]]
            bad = {c["id"] for c in checks if not c["ok"]}
            ok = (not passed if expect == "fail" else (not bad) if expect == "pass" else set(expect) <= bad)
            if not ok:
                failed = True
                lines.append(f"    EXPECTATION NOT MET: {expect}")
            print(f"{tid} {label[:4]} -> {'ok' if ok else 'UNEXPECTED'}  sandbox={sb}")
        (tdir / "SELFTEST.txt").write_text("\n".join(lines) + "\n")
    print(f"scratch: {root}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
