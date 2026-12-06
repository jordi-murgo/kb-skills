# Lint gates and source pipelines (manual reference)

**Read when running, writing or verifying a lint gate, or wiring a source pipeline (M365, Jira, GitLab, twg).**

Links below are relative to the skill root (`kb-setup/`), not to this file.

## 4. Lint gates

Scripts are **colocated with the skill that owns them**, at
`.agents/skills/<skill>/scripts/`, not in a shared top-level `scripts/`.

A script that lives inside a skill must not derive the repo root by counting
`.parent` levels — its depth depends on where the skill is installed. Walk up
for markers instead: `wiki/` **and** `.git`, and reject a candidate whose
`wiki/SKILL.md` exists. The first two markers alone are ambiguous — a skill
directory is named `wiki`, and this upstream repository is itself a git
checkout containing that directory. Walk from `cwd` first, then from the
script's own location, and fail loudly when no candidate matches.

`.agents/skills/wiki-lint/scripts/run-lint.py` aggregates the deterministic
checks and resolves its sibling `lint-*.py` scripts relative to its own file.

```bash
python3 .agents/skills/wiki-lint/scripts/run-lint.py           # human report
python3 .agents/skills/wiki-lint/scripts/run-lint.py --json    # pipelines
```

Exit `1` if any check fails. Checks: twelve, enumerated in `wiki-lint/SKILL.md` § Lint Checks
(`lint-dead-links.py`, `lint-orphans.py`,
`lint-frontmatter.py`, `lint-contradictions.py`, `lint-relations.py`, `lint-empty-sections.py`,
`lint-citations.py`, `lint-stale-citations.py`, `lint-tag-taxonomy.py`, `lint-misplaced-pages.py`,
`lint-path-citations.py`, `lint-language.py`).

### Verify a gate before trusting it

A gate reporting "pass" may be passing vacuously (missing sibling scripts must count as failures). Prove it fails: copy the vault to a scratch dir **including `.raw/`**, inject one fault, confirm the matching check fires and the exit code is `1`, with a fresh copy per fault.

**Read [`references/gate-verification.md`](references/gate-verification.md) when verifying or changing a gate, or when a gate result looks wrong** (it also lists known gate behaviour: case-sensitive wikilinks, Title Case vs lowercase filenames, absent optional scripts). **Do NOT load** it for a plain `run-lint.py` run that reports expected results.


## 5. Source pipelines

| Source | Skill | Config section |
|---|---|---|
| M365 mail / Teams / SharePoint | `kb-m365-fetch` | `m365` |
| Jira | `kb-jira-sync` | `jira` + `ATLASSIAN_*` env |
| Wiki publish | `kb-publish` | `wiki_publish` |
| Atlassian discovery (optional) | `twg` CLI | — (reads own auth) |

The acquirers write fetched/rendered source into `.raw/` (treated as immutable
afterwards). `wiki-ingest` turns `.raw/` into wiki pages. No analysis tooling
writes `wiki/`; the one exception is `run-lint.py`'s report under `wiki/meta/`
(suppress with `--no-report`).

### 5.1 `twg` CLI — Atlassian discovery (optional)

Optional accelerator for `kb-jira-sync`'s reconcile phase, not a dependency.
Installation, project-local `TWG_CONFIG_DIR` credentials, `.gitignore` entries
and verification steps live in the owning skill:
[`kb-jira-sync` → Stage 0 — TWG Discovery](../kb-jira-sync/SKILL.md).

Skip it when the project has no Atlassian Cloud connection or the flat REST
import is sufficient. TWG is a discovery tool, not a pipeline: it writes
neither `.raw/` nor `wiki/`.
