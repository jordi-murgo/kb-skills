### F7 — aggregation path (only when the user chose (2) in F3)
1. Remove all N affected stack items + their N `### I-…` body sections.
2. Create **one** new stack item with the next free id describing the bundled fix, plus its body section
   under the right `## <section>`. Set `aggregated_from: [<id-1>, …, <id-N>]`. `priority` = highest of the N.
3. `updated:` = today. Check stack/body sync.
4. Do **not** perform the fix — the point is consolidation, not immediate resolution.
5. One commit `chore(meta): aggregate <N> issues into "<id> <aggregation title>"` (lists the replaced ids + one-sentence rationale).
6. Final report as F6, Outcome = `aggregated`.

### pop edge cases
- `stack` empty → "No open issues." Abort, no commit.
- All items blocked → list blocked ids, abort, no commit.
- `blocked_by` points to a non-existent id → hard abort, `lint-open-issues` hint, no edit.
- Stack/body out of sync → hard abort, no edit, lint hint.
- Verification fails for technical reasons (sandbox, missing tool) → that is F4d (inconclusive), not an abort.
- A fix touches more files than expected → show the diff and get user confirmation before committing.
