# Report, dashboard and domain-map templates

## Lint Report Format

Create at `wiki/meta/lint-report-YYYY-MM-DD.md`:

```markdown
---
type: meta
title: "Lint Report YYYY-MM-DD"
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags: [meta, lint]
maturity: developing
verification: unreviewed
---

# Lint Report: YYYY-MM-DD

## Summary
- Pages scanned: N
- Issues found: N
- Auto-fixed: N
- Needs review: N

## Orphan Pages
- [[Page Name]]: no inbound links. Suggest: link from [[Related Page]] or delete.

## Dead Links
- [[Missing Page]]: referenced in [[Source Page]] but does not exist. Suggest: create stub or remove link.

## Missing Pages
- "concept name": mentioned in [[Page A]], [[Page B]], [[Page C]]. Suggest: create a concept page.

## Frontmatter Gaps
- [[Page Name]]: missing fields: maturity, verification

## Stale Claims
- [[Page Name]]: claim "X" may conflict with newer source [[Newer Source]].

## Cross-Reference Gaps
- [[Entity Name]] mentioned in [[Page A]] without a wikilink.
```

## Lint-health dashboard

Create or update `wiki/meta/dashboard.md` as **plain Markdown** — this vault is
read by agents and by GitHub/GitLab wikis, not by Obsidian plugins, so a
Dataview query block renders as inert text. Regenerate the tables from the
current lint output each run; they are a snapshot, not a live view.

```markdown
---
type: meta
title: "Lint health dashboard"
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags:
  - meta
  - lint
maturity: developing
verification: unreviewed
---

# Wiki lint health

Counts come from `run-lint.py --json` for this run.

| Check | Status | Findings |
|---|---|---|
| Dead links | pass/fail/error | N |
| Orphans | pass/fail/error | N |
| Frontmatter gaps | pass/fail/error | N |
| Typed relations | pass/fail/error | N |
| Citations | pass/fail/error | N |
| Stale citations | pass/fail/error | N |
| Tag vocabulary | pass/fail/skipped | N |
| Misplaced pages | pass/fail/skipped | N |

## Pages needing development

| Page | Status | Updated |
|---|---|---|
| [[…]] | seed | YYYY-MM-DD |

## Open questions

| Page | Answer quality | Created |
|---|---|---|
| [[…]] | draft | YYYY-MM-DD |
```

`wiki/dashboard.md` (project progress against `wiki/goals.md`) is a different
file with a different owner — see `kb-setup/assets/project-agents-block.md`.
Do not merge the two.

## Domain Map

Create or update `wiki/meta/overview.md` with a visual domain map using Mermaid:

```mermaid
graph TD
    A[Domain A] --> B[Domain B]
    A --> C[Domain C]
```

Add one node per domain page. Connect domains that have significant cross-references.
