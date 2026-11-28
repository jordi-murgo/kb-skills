```bash
python3 .agents/skills/vampirize/scripts/license-gate.py inspect /tmp/candidate --json
python3 .agents/skills/vampirize/scripts/license-gate.py compat /tmp/candidate /path/to/target --json
```

The licence gate is conservative engineering policy, not legal advice. A non-zero result means **do not copy code**. For `kb-skills`, direct-code reuse is closed until the target repository declares a licence.

## Required subagent split

For every non-trivial candidate, use independent subagents before recommending adoption:

Give the source analyst this hard constraint: **never return source code, pseudocode, code blocks, line-by-line descriptions, distinctive identifiers, or patches.** Detail behaviour in neutral engineering terms only. The coordinator passes that behavioural specification — not source excerpts — to any implementation agent.

2. **Collect primary evidence.** Repos: licence, README, changelog, security policy, relevant tests/implementation. News/posts: original source plus independent official corroboration for material claims. X URLs use `fetch-x-post`; rendered/session-bound pages use `../ego-browser-research/SKILL.md`.
4. **Extract one unit at a time:** `idea`, `interface/contract`, `algorithm`, `code`, `test/fixture`, or `asset/text`. State boundary, dependencies, operational risk, and maintenance owner.
5. **Choose one outcome.**

| Outcome | When |
|---|---|
| `adopt dependency` | Public interface and licence fit; dependency cost is justified. |
| `integrate boundary` | Valuable capability can remain an external process/API. |
| `reimplement algorithm` | Inputs, outputs, invariants, complexity and failure modes add value. Implement anew from the sealed behavioural specification; do not transfer source code. |
| `copy with notices` | Gate passes; retain licence/NOTICE/copyright, upstream URL and commit. |
| `reject` | Duplicate, weak evidence, bad fit, unmaintained, or rights unclear. |

## Rights gate

- **Algorithms and ideas are reusable analysis targets.** Describe their public behaviour and independently implement it; do not reproduce source code, tests, identifiers, diagrams, or prose. Flag known patents, unusual terms, or absent rights evidence for review.
- **Permissive** (MIT/Apache/BSD/ISC): copy only after `compat` passes; carry obligations and provenance.
- **GPL/AGPL, unknown, proprietary, or no licence**: no code/assets/tests/text copying. Facts, short attributed quotes, and independent behavioural specifications are separate — obey source terms and applicable policy.
- News and posts are evidence, not a licence grant. Quote minimally, link the original, do not reproduce media/text, and never execute source-provided install commands without review.

## Required result

| Candidate | Evidence | Reusable unit / neutral behavioural spec | Target / value | Outcome | Rights | Verification |
|---|---|---|---|---|---|---|

End with one recommended next action. Mark unverified conclusions as inference; never claim legal clearance or include source code in the report.
