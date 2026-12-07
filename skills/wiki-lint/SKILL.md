---
name: wiki-lint
description: >
  Health check the wiki vault. Finds orphan pages, dead wikilinks, stale claims,
  missing cross-references, frontmatter gaps, dangling typed relations, and
  empty sections. Maintains the plain-Markdown lint-health dashboard. Triggers on: "lint",
  "health check", "clean up wiki", "check the wiki", "wiki maintenance",
  "find orphans", "wiki audit".
  Not for fixing the issues it finds (use `wiki-issues`) or answering questions (use `wiki-search`).
allowed-tools: Read Write Edit Glob Grep Bash
---

# wiki-lint: Wiki Health Check

Run lint after every 10-15 ingests, or weekly. Ask before auto-fixing anything. Output a lint report to `wiki/meta/lint-report-YYYY-MM-DD.md`.

---

## Deterministic engine first, judgment second

Before applying judgment-based checks, run the deterministic aggregator. It
runs the twelve checks that ship with this skill — dead links, orphans,
frontmatter gaps, contradictions, typed relations, empty sections, citations,
stale citations, tag vocabulary, misplaced pages, path citations and official
language — and reports per-check status
(`pass` / `fail` / `error`). `--json` prints `{"results": [...], "pages": N}`.
A check that cannot run is `error`, not `skip`, and `error` fails the exit code:

```bash
# Default: writes wiki/meta/lint-report-YYYY-MM-DD.md and prints a summary
python3 .agents/skills/wiki-lint/scripts/run-lint.py

# JSON only (for pipelines / dashboards):
python3 .agents/skills/wiki-lint/scripts/run-lint.py --json
```

The aggregator resolves the vault root by walking up from the working directory
(then from the script's own location) for a directory with `wiki/` and `.git`,
where `wiki/` is not a skill directory (no `wiki/SKILL.md`). Run it from inside
the vault. The deterministic pass is the **engine** for everything below — only
apply judgment checks (stale claims, missing cross-refs, semantic duplication)
on top of its output, never as a replacement.

---

## Lint Checks

Work through these in order:

1. **Orphan pages**. Wiki pages with no inbound wikilinks. They exist but nothing points to them.
2. **Dead links**. Wikilinks that reference a page that does not exist.
3. **Stale claims**. Assertions on older pages that newer sources have contradicted or updated.
4. **Missing durable owner pages**. Knowledge with repeated standalone value but no canonical owner; mentions alone do not qualify.
5. **Missing cross-references**. Existing canonical pages mentioned but not linked.
6. **Frontmatter gaps & value contract** (deterministic, `scripts/lint-frontmatter.py`). Required fields and valid enums; `verification: supported` also requires non-empty `evidence`.
7. **Empty sections** (deterministic, `scripts/lint-empty-sections.py`).
8. **Stale index entries**. Items in `wiki/index.md` pointing to renamed or deleted pages.
9. **Address validity** (DragonScale Mechanism 2). For every page that has an `address:` frontmatter field, validate the format. See `references/opt-in-checks.md` (§ Address Validation).
10. **Semantic tiling** (DragonScale Mechanism 3, opt-in). Flag candidate duplicate pages (across all scanned types, not just concepts) via embedding cosine similarity. See `references/opt-in-checks.md` (§ Semantic Tiling).
11. **Title overlap** (lightweight duplicate pre-filter). Pages whose filename tokens overlap above a Jaccard threshold (`scripts/lint-title-overlap.py`). See `references/opt-in-checks.md` (§ Title Overlap).
12. **Bilingual terminology checks** (opt-in). Deterministic and judgment-based checks on DNT-classified pages. See `references/opt-in-checks.md` (§ Bilingual Terminology Checks).
13. **Typed relations** (deterministic, `scripts/lint-relations.py`; also answers `graph` / `reverse` queries).
14. **Tag vocabulary** (deterministic, opt-in, `scripts/lint-tag-taxonomy.py`).
15. **Misplaced pages** (deterministic, opt-in, `scripts/lint-misplaced-pages.py`).
16. **Official language** (deterministic, opt-in, `scripts/lint-language.py`).
16. **Source citations** (deterministic, error-gated, `scripts/lint-citations.py`).
17. **Stale citations** (deterministic, error-gated, `scripts/lint-stale-citations.py`).
18. **Path citations** (deterministic, error-gated, `scripts/lint-path-citations.py`).
19. **Official language** (deterministic, opt-in, `scripts/lint-language.py`,
    migration helper `scripts/language-migrate.py`).
    kb-config.yaml `language.official` is the publication language. With
    `require_lang_field: true`, every page declares a matching `lang:`; the
    default is false, so correctly written pages without `lang` are migration
    warnings, never a free pass for foreign prose. Turn it on after migrating
    the frontmatter. An exemption needs path, `lang` and reason.
    Deterministic scoring (function words and unambiguous diacritics) runs after
    removing code, URLs, wikilinks, citations and frontmatter. Short and
    low-evidence pages are skipped, not passed; clearly foreign pages fail;
    mixed or uncertain prose warns rather than blocks. No decision model decides
    whether a page may be published. `pt`, `fr`, `de` and `pl` are declarable
    but not deterministically scored: a page declared in them is checked for
    its declaration and reported as `unscored_language` (warning), never
    silently verified. Skips with exit 0 when no `language.official` is
    configured.

    `scripts/language-migrate.py` adds `lang:` to legacy pages that lack it. It
    asks a System One `choice` question (one candidate per language plus
    `unknown`), writes only when confidence and margin clear their floors, never
    changes an existing `lang:`, and is a dry run unless `--write` is passed.
    Report: `.cache/language-migration.json`.

**Read [`references/check-details.md`](references/check-details.md) when you must interpret, explain or tune a finding of checks 6, 7, 13-18, or use the standalone scripts (`wiki-survey.py`, `citation-metrics.py`).** It holds their exact rules, config keys and observed failure cases. Do NOT load it when `run-lint.py` passes or you only relay its summary.

---

## Reports, dashboard and domain map

**Read [`references/report-templates.md`](references/report-templates.md) when you write `wiki/meta/lint-report-YYYY-MM-DD.md`, create or update `wiki/meta/dashboard.md`, or create or update `wiki/meta/overview.md`.** It holds the report template, the plain-Markdown lint-health dashboard template (not Dataview; do not merge it with `wiki/dashboard.md`) and the Mermaid domain map. Do NOT load it for a read-only run that writes none of these files.

---

## Naming Conventions

Enforce these during lint:

| Element | Convention | Example |
|---------|-----------|---------|
| Filenames | Title Case with spaces | `Machine Learning.md` |
| Folders | lowercase with dashes | `wiki/data-models/` |
| Tags | lowercase, hierarchical | `#domain/architecture` |
| Wikilinks | match filename exactly | `[[Machine Learning]]` |

Filenames must be unique across the vault. Wikilinks work without paths only if filenames are unique.

---
## Writing Style Check

During lint, flag pages that violate the style guide:

- Not declarative present tense ("X basically does Y" instead of "X does Y")
- Missing source citations where claims are made
- Uncertainty not flagged with `> [!gap]`
- Contradictions not flagged with `> [!contradiction]`

---

## Opt-in checks — load the reference, do not guess

Four checks are opt-in and depend on companion scripts that do **not** ship with
this skill: Address Validation (DragonScale), Semantic Tiling, Title Overlap and
Bilingual Terminology.

**MANDATORY**: before running any of them, read
[`references/verify-failure.md`](references/verify-failure.md) before
trusting a new check: one fault per fresh vault, the mandatory `git init`, the
YAML-scalar trap, and the per-check scan scopes. A gate that has never failed has
never been tested.

[`references/opt-in-checks.md`](references/opt-in-checks.md) in full — it holds
the classification rules, thresholds, exit codes and report shapes.

**Do NOT load** it when the vault uses none of these features: the default lint
path is `run-lint.py` plus the judgment checks above, and loading 260 lines of
inactive policy dilutes them.

Trigger map:

| Condition in the vault | Section to run |
|---|---|
| `address:` frontmatter, or `scripts/allocate-address.py` + `.cache/address-counter.txt` | Address Validation |
| embeddings configured, or the user asks for duplicate detection beyond names | Semantic Tiling + Title Overlap |
| `AGENTS.md`/`CLAUDE.md` references a bilingual-terminology policy | Bilingual Terminology |

A missing companion script is reported as `not available`, never as a pass.

---


## Before Auto-Fixing

Always show the lint report first. Ask: "Should I fix these automatically, or do you want to review each one?"

Safe to auto-fix:
- Adding deterministic wikilinks to existing unambiguous pages
- Repairing mechanical frontmatter syntax without inventing values

Needs review before fixing:
- Assigning `maturity` or `verification` (requires content/evidence judgment)
- Creating a page for a concept/entity (requires a durable standalone owner)
- Deleting orphan pages
- Resolving contradictions
- Merging duplicate pages

