---
name: wiki-issues
description: Own the wiki/meta/OPEN-ISSUES.md issue stack end-to-end — push (synthesize session todos/insights into new stack entries with fresh IDs) and pop (verify and work exactly one top-of-stack issue). Triggers on "handoff", "synthesize issues", "file open issues", "fix issues", "work the top issue", "pop an issue", "open-issues stack". Not for detecting wiki defects (use `wiki-lint`) or general saving (use `save`).
allowed-tools: Read Write Edit Bash Grep Glob
---

# wiki-issues — OPEN-ISSUES.md stack owner (push + pop)

One skill owns the full lifecycle of `wiki/meta/OPEN-ISSUES.md`: creating it, pushing synthesized
issues onto it (the old `/wiki:handoff`), and popping-and-working exactly one issue from it (the old
`/wiki:fix-issues`). Realizes **ADR-0005** (new dedicated skill) under **ADR-0001** (skills-only).
Deterministic core lives in a colocated script (`scripts/lint-open-issues.py`, ADR-0002); the LLM only
synthesizes issue prose and judges verification.

**Language:** write issue bodies and chat replies in the language the project's
`AGENTS.md` establishes (English by default). Code identifiers and commit
conventions stay English.

## Which flow?
- Signals "handoff", "synthesize", "file issues", end-of-session capture → **push flow**.
- Signals "fix issues", "work the top issue", "pop" → **pop flow**.
- `wiki/meta/OPEN-ISSUES.md` absent → run **init** first, then the requested flow.

## Data model (hybrid: YAML stack + body sections)

`wiki/meta/OPEN-ISSUES.md` carries a `stack:` array in the frontmatter (the ordered work queue); truth
lives in the frontmatter, body `### I-2026-NNN — Titel` sections mirror it.

**Read [`references/data-model.md`](references/data-model.md) when you create or edit a stack item or body section** (per-item YAML fields, body section/meta-line format). Do NOT load it for a read-only look or when the stack is empty.

**Section whitelist (12 — reconciled, audit V-6).** Detail + meanings in
[references/open-issues-template.md](references/open-issues-template.md):
`enforcement` · `lint` · `tooling` · `ci` · `hooks` · `docs` · `templates` · `skills` ·
`skill-plugin` · `vault-content` · `eval-observability` · `dragonscale`

**Sort invariant (4 keys, lint-enforced — never LLM-sorted):** priority ASC (P0 first) · ready-first
(empty `blocked_by`) · inconclusive-last within a priority group · `pushed` DESC (LIFO tiebreaker).

## Deterministic core — the validator
`scripts/lint-open-issues.py` (ported from the battle-tested `ai-secondbrain` reference, colocated per
ADR-0002) checks schema, stack↔body parity, `blocked_by` referential integrity + cycles,
inconclusive pairing, aggregated-from consistency, and the 4-key sort. It is **not** wired into
`scripts/run-lint.py`: run it explicitly after every mutation and before every commit:
`python3 .agents/skills/wiki-issues/scripts/lint-open-issues.py --json wiki/meta/OPEN-ISSUES.md`.
A non-zero error count means the file is broken — do not commit.

## Format-version guard (before ANY write)
Before mutating an existing `OPEN-ISSUES.md`, confirm it is the hybrid schema: the frontmatter MUST
carry a `stack:` array. If it does not (a legacy flat file, or a hand-edited hybrid that lost its
stack), **refuse to write** and surface the `lint-open-issues` diagnostics — do not blindly overwrite.
*(Reference failure I-2026-041: a stale flat command nearly corrupted the hybrid file.)* Recover by
migrating the file to hybrid by hand (or re-init if empty), then retry.

## Pre-conditions (hard guardrails — both flows)
1. `git status --porcelain wiki/meta/OPEN-ISSUES.md` — if **dirty**, ABORT: the user must commit or
   stash first, so the operation runs against a clean baseline. If clean, continue.
2. `git log -1 --oneline -- wiki/meta/OPEN-ISSUES.md` — note the current commit hash for the final report.

---

## init flow (scaffold when absent)
If `wiki/meta/OPEN-ISSUES.md` does not exist:
1. Copy the skeleton from [references/open-issues-template.md](references/open-issues-template.md) into
   `wiki/meta/OPEN-ISSUES.md` with an empty `stack: []`, `created`/`updated` = today.
2. Run the validator — a freshly scaffolded file MUST be lint-green (zero errors).
3. On a **pop** request against a just-initialized file, report "empty stack, nothing to do".

---

## push flow (was /wiki:handoff — synthesize session items → stack entries)

Goal: turn open todos, bugs, and non-trivial observations from the session into **synthesized** issues
so future sessions pop them by priority.

Steps: P1 read file + compute next id · P2 synthesize concrete, anchored (`WO:`) issues · P3 insert in sorted position · P4 verify diff + lint · P5 one commit · P6 report.

**MANDATORY — read [`references/push-flow-steps.md`](references/push-flow-steps.md) before executing any push (P1-P5): id-counter rules, synthesis criteria, insertion, verification checklist and commit format are there and the validator checks them.** Do NOT load it for a pop request.


### P6 — final report (3 lines)
```
Filed: <N> new issues (IDs <I-…, I-…>) in sections: <X, Y, Z>.
Top of stack: <id + title of the now-top ready item>.
Commit: <short-hash> <subject>.
```

---

## pop flow (was /wiki:fix-issues — verify and work exactly ONE issue)

Goal: work **exactly one** issue per invocation. Verify against current repo state rather than blindly fixing.

### Hard rules (non-negotiable)
- **Exactly one issue per invocation.** For more, the user re-invokes.
- **Never edit OPEN-ISSUES.md without a clean git baseline.** Check before, commit after.
- **Never aggregate silently.** The aggregation path (F3/F7) needs explicit user consent.
- **Never delete an issue that could not be verified.** Inconclusive → the item stays (F4d).
- **Never let stack and body drift.** After every edit, `stack[].id` set must equal the `### I-…` header set. Drift = abort.

### F1 — read the file fully
`Read wiki/meta/OPEN-ISSUES.md`. Parse the frontmatter `stack:` and inventory body sections. Reconcile
the `stack[].id` set against the `### I-…` header set — on drift, ABORT immediately (run
`lint-open-issues` for the diagnostic). Apply the **format-version guard** here.

### F2 — identify top-of-stack
The top issue is the **first stack item whose `blocked_by` is empty**. The array is already sorted
(priority ASC / ready-first / `pushed` DESC), so the first ready entry is the highest-priority workable
issue. The body detail is its `### I-2026-NNN` section. Note the id, title, and `WO:` anchor verbatim.

Edges:
- **Empty stack** → "No open issues. Nothing to do." Abort, no commit.
- **All items blocked** (every `blocked_by` non-empty) → "Stack holds only blocked items: [<ids>]. Resolve the blockers first." Abort, no commit.

### F3 — aggregation scan (MANDATORY, once, before any change)
Ask: would **one** larger fix (plugin update, script rewrite, fundamental rework) deterministically
resolve the top issue **plus at least two others**?
- **No** → continue to F4.
- **Yes** → STOP and present the choice, wait for the answer (never pick a default, never aggregate without consent):
  ```
  Aggregation proposal: issues [<ids>] could all be resolved by one larger fix
  ([plugin update X / script rewrite Y / refactor Z]).
  Options:
    (1) Fix only the top issue ("<top title>").
    (2) Aggregate: fold the N issues into a new top issue "<aggregation title>"
        and remove the others. The fix is NOT done now — the aggregated issue is
        committed and worked later via pop.
  Answer (1) or (2).
  ```
  - **(1)** → F4 with the original top issue. **(2)** → jump to F7 (aggregation path). No answer → end without change.

### F4 — verify the top issue against the repo
Check the `WO:` anchor: file named → `ls`/`Read`, does it exist, is the symptom reproducible? line named
→ `Read <file>` ±5 lines, is the content still there? missing tooling → `ls`/`Glob`, still absent?
script/hook behavior → run it read-only and compare output to the claim. Four outcomes:

Outcomes: **F4a** already resolved · **F4b** stale but partly true · **F4c** still real (fix it) · **F4d** inconclusive. Then F5 commit.

**MANDATORY — read [`references/pop-outcomes-and-commits.md`](references/pop-outcomes-and-commits.md) before applying any F4 outcome or committing (F5): per-outcome edits, `wiki/log.md` entry formats and commit subjects are checked by the validator and the log convention.** Do NOT load it when the stack is empty or all items are blocked (F2 aborts).

### F6 — final report (3 lines)
```
Top-Issue: <id> <title>.
Outcome: <resolved | patched-stale | fixed | inconclusive | aggregated>.
New top of stack: <id + title of the next ready item>.
```
Optional 4th line with the commit hash of the final change.

**Read [`references/pop-aggregation-and-edges.md`](references/pop-aggregation-and-edges.md) when the user chose (2) in F3 (aggregation path F7), or when pop hits an abort/edge case (empty or all-blocked stack, dangling `blocked_by`, drift, unexpectedly large fix).** Do NOT load it for a plain F4 verify-and-fix run.


---

## Resolution log (`wiki/log.md`)
Resolved and aggregated issues leave the live queue and are recorded at the **top** of `wiki/log.md`
(newest first). The live `OPEN-ISSUES.md` stays a queue, not a graveyard. Include the
`OPEN-ISSUES now <N> items, lint green.` line so the log doubles as a size/health trail.

## Security / privacy
Writes only into `wiki/meta/OPEN-ISSUES.md` and `wiki/log.md` — inside the path-safety whitelist.
Deterministic, no network, no secrets in issue bodies. `.raw/` is never touched.
