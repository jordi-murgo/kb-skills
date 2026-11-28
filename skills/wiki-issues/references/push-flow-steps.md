### P1 — read structure + determine the ID counter
`Read wiki/meta/OPEN-ISSUES.md` fully. Capture the frontmatter `stack:` and the body sections.
Compute the next id for the current year (`I-YYYY-NNN`, zero-padded 3 digits):
1. Collect all `stack[].id` + all `aggregated_from` ids (deleted numbers still count).
2. Scan `wiki/log.md` for resolve entries of the current year (`I-2026-(\d{3})`).
3. `next_id = max(observed NNN) + 1`; if the year has no ids yet → `I-2026-001`.

**No id recycling** — deleted or aggregated numbers are never re-assigned. First push of a new year
starts `I-<year>-001`.

### P2 — synthesize (not copy-paste)
Extract issues from the session (user messages, tool outputs, own observations) that are:
- **Concrete, not vague.** "X loses Y in `<file>:L42`" — accepted. "refactor should happen somewhere" — rejected.
- **Anchored (`WO:`).** A file, path, line, or clear area. Without an anchor it belongs in
  `wiki/questions/` or `wiki/decisions/`, not here.
- **Not raw session state.** "we were debugging X when context ran out" belongs in working notes.
- **Aggregated when convergent.** 3+ new issues sharing one root → one bundled issue, not near-duplicates.

Choose `section` from the 12-item whitelist. If an issue honestly fits none, **propose a new section to
the user before filing** — never invent one silently.

Per issue: one **stack item** (`priority` default P2, user may override e.g. "handoff P1"; `blocked_by`
default `[]`, set an id if prose says "only after X"; `pushed` = today) + one **body section** under the
matching `## <section>`:
```
### I-2026-NNN — <short title — WHAT>
**Priority:** Pn · **Pushed:** YYYY-MM-DD · **WO:** `<path[:line]>`

<one sentence: symptom or risk, WHY>.
```
Optional `**Blocked by:** [[#I-2026-MMM]]` line when `blocked_by` is set.

### P3 — insert (priority-sorted)
Insert each new stack item so the array stays sorted by the 4-key invariant (priority ASC, ready-first,
`pushed` DESC). Do **not** naively prepend — insert at the correct position. Append body sections to the
end of their `## <section>` block (body order is cosmetic; the work order lives in the stack).

### P4 — verify the edit
Before commit, `git diff wiki/meta/OPEN-ISSUES.md` and confirm: frontmatter `updated:` = today · no
existing item changed · `stack[].id` set == `### I-…` header set (no drift) · every new id unique +
`I-YYYY-NNN` · every `section` ∈ whitelist · every `blocked_by` target exists · sort correct. Then run
`lint-open-issues --json` — zero errors required.

### P5 — commit
Exactly one commit: `docs(meta): handoff <N> open issues from <session topic>` (+ optional 1–2 context
lines). Use the user's topic argument if given, else derive a terse description.

### push does NOT
Edit or move existing issues · file issues without a `WO:` anchor · set `aggregated_from` (that is the
pop aggregation path) · recycle ids · mass-reorganize sections (a structure change is a separate manual commit).
