# Audit details and autoresearch gate

## Audit workflow (steps 3-6)

3. Produce a section-by-section report:
   - Section | Convention | Status (pass / warn / **fail**) | Suggested edit.
4. If any hard gate fails, mark the brief as `brief_version: 0` (or leave absent) — explicitly **not** version 1 — and offer to apply the suggested edits in-place.
5. If only warnings exist, offer to either fix the warnings or accept them with a one-line rationale appended to the brief's `warnings:` frontmatter list.
6. After successful audit + edits, set `brief_version: 1`, write `conventions_applied:` and `warnings:` frontmatter, update `research-queue.md` `Updated:` column.

## Hard-gate integration with `autoresearch`

The `autoresearch` skill's no-argument flow (see the `autoresearch` skill) refuses any task whose brief lacks `brief_version: 1`. The error surface is:

> `Refusing to start R-YYYY-NNN: brief does not carry brief_version: 1.
> Run the research-brief skill in audit mode first.`

The `autoresearch` skill change is a one-line frontmatter check, not a rewrite. See `references/conventions.md` § *Autoresearch integration* for the exact patch.
