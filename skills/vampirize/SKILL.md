---
name: vampirize
description: "Evaluate repositories, news, X/Twitter posts, product pages, and research sources for reusable value in the current project. Trigger on: vampirize, assess reuse, evaluate repo, can we adopt this, licence review."
allowed-tools: Read Bash WebSearch
---

# Vampirize: clean-room reuse

Turn an external source into a **bounded adoption decision**, not a feature list or a code-copying exercise. Reuse is decided by what the licence allows: code from a source whose licence cannot be incorporated is never copied. Its behaviour can be reimplemented, and only through the clean-room process below.

```bash
python3 .agents/skills/vampirize/scripts/license-gate.py inspect /tmp/candidate --json
python3 .agents/skills/vampirize/scripts/license-gate.py compat /tmp/candidate /path/to/target --json
```

The gate is conservative engineering policy, not legal advice. A non-zero result means **do not copy code**.

## Rights

- **Permissive** (MIT/Apache/BSD/ISC): copy only after `compat` passes; keep licence, NOTICE, copyright, upstream URL and commit.
- **MPL/LGPL**: isolate, and get owner/legal review before reusing source.
- **GPL/AGPL, unknown, proprietary, or no licence**: no code, tests, assets or text are copied, ever. Only the clean-room route is open.
- News and posts are evidence, not a licence grant. Quote minimally, link the original, and never run an install command taken from a source without review.

## Clean-room process

Use it whenever the unit to reuse is code or an algorithm and the licence is not freely incorporable. Two separate agents, and the second never sees the original:

1. **Describer agent.** Reads the source (code, licence, docs, tests). Returns a behavioural specification only: inputs, outputs, state, invariants, edge cases, complexity, failure modes, dependencies. It never returns source code, pseudocode, code blocks, line-by-line descriptions, distinctive identifiers (function, variable or file names) or patches.
2. **Coordinator.** Checks the specification for leaked code or identifiers, then hands over the specification and nothing else from the source.
3. **Implementer agent.** Receives the specification and the target project's files. It never reads the source repository. It writes tests from the specification, not from the source's tests, and implements anew.

For a candidate that is not code (news, posts, a product page), evidence plus project fit is enough; no implementer is needed.

## Decision

Name the exact target first (an existing skill, script, config contract, test or document). No target means `reject`. Collect primary evidence: licence, README, changelog, relevant tests and implementation. Then choose one outcome:

| Outcome | When |
|---|---|
| `adopt dependency` | The interface and licence fit; the dependency cost is justified. |
| `integrate boundary` | The capability can stay an external process or API. |
| `reimplement algorithm` | The behaviour adds value and the licence blocks copying; use the clean-room process. |
| `copy with notices` | The gate passes; keep licence, NOTICE, copyright, upstream URL and commit. |
| `reject` | Duplicate, weak evidence, bad fit, unmaintained, or rights unclear. |

## Result

| Candidate | Evidence | Reusable unit / neutral behavioural spec | Target / value | Outcome | Rights | Verification |
|---|---|---|---|---|---|---|

End with one recommended next action. Mark unverified conclusions as inference. Never claim legal clearance and never put source code in the report.
