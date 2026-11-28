# Construct details: persist

## Phase 4 — Persist

1. Write the brief to `wiki/meta/brief-<task-id>-<slug>.md` with frontmatter:
   ```yaml
   ---
   type: meta
   title: "Brief — <task-id>: <Title>"
   created: <today>
   updated: <today>
   tags: [meta, autoresearch, brief, …]
   status: ready
   program: <program>
   brief_version: 1
   conventions_applied: W1,W2,W3,W4,W5,W6,W7,W8,W9,W10,W11,W12
   warnings: [<list of warn-level findings>]
   related:
     - "[[research-queue]]"
   ---
   ```
2. Update `wiki/meta/research-queue.md`:
   - Replace `_to brief_` (or stale brief link) with `[[brief-<task-id>-<slug>]]`.
   - Bump the row's `Updated` column to today.
