# Deterministic check details

Full text of the deterministic checks (numbers match `## Lint Checks` in SKILL.md) and the standalone scripts.

6. **Frontmatter gaps & value contract** (deterministic). Pages missing required non-empty fields (`type`, `title`, `maturity`, `verification`, `created`, `updated`, `tags`), using invalid enum values (`maturity` in `seed|developing|mature|evergreen`, `verification` in `unreviewed|supported|disputed`, `decision_status` in `active|superseded|rejected` when `type: decision`), carrying malformed dates (`YYYY-MM-DD`, with optional ISO datetime on `updated`), or declaring `verification: supported` without non-empty `evidence` (`scripts/lint-frontmatter.py`, aggregated into `run-lint.py`). Exempts navigation/state pages and `wiki/_templates/`.

7. **Empty sections** (deterministic). A heading with no content and no child headings (`scripts/lint-empty-sections.py`, aggregated into `run-lint.py`). Heading-level aware: `##` immediately followed by `###` is not empty, fenced code counts as content, frontmatter and navigation pages are skipped. `--thin N` adds a report-only warning for sections under N characters (off by default — many legitimate sections are one short line); the error is the gate.

13. **Typed relations** (deterministic). Dangling relation targets, unknown relation types, and self-relations in `relations:` frontmatter (`scripts/lint-relations.py`, aggregated into `run-lint.py`). The same script answers graph queries outside the gate: `graph [PAGE]` for adjacency, `reverse PAGE` for typed backlinks. Both query modes also traverse **body wikilinks** (the `[[...]]` edges readers actually follow), resolved by stem and frontmatter title onto one node, and report them separately from typed edges: `reverse` returns `{typed: [...], body: [...]}` because every production vault has body links and (so far) zero typed `relations:` — a graph query that only read frontmatter answered `{}` everywhere (radar round 6: 2,263 body links in vulcano-kb, invisible). `graph --depth N` walks both edge sets. Page arguments accept title, filename stem or path (case-insensitive stem match).

14. **Tag vocabulary** (deterministic, opt-in). Page tags outside the fixed vocabulary in kb-config.yaml `tags.allowed` (`scripts/lint-tag-taxonomy.py`, aggregated into `run-lint.py`). Off-vocabulary tags whose normalized form (accents/separators/singular) matches exactly one allowed tag get an actionable hint ("use X or add tags.aliases"); `tags.aliases` maps known variants to canonical tags and passes. Every run refreshes the derived registry `.cache/tag-registry.json` (counts, first/last seen, status); `--survey` prints the live inventory and near-duplicate clusters for curation. Skips with exit 0 when no vocabulary is configured; case-insensitive unless `tags.case_sensitive: true`. Use it to stop drift like `flujo`/`flujos`, `kick-off`/`kickoff` or `diseño`/`diseno` (all observed in vulcano-kb before this check).

15. **Misplaced pages** (deterministic, opt-in). Page frontmatter `type:` must be allowed in the page's top-level folder per kb-config.yaml `layout.type_folders` mapping (`scripts/lint-misplaced-pages.py`, aggregated into `run-lint.py`). Exempts `meta/`, `.reciclaje/`, root pages, `_index.md` and the state file names. `layout.require_type: true` (default) also flags non-exempt pages with no `type:`. Skips with exit 0 when no mapping is configured. Catches pages living in the wrong folder, like a `type: source` in `concepts/` or a `type: concept` in `decisiones/` (both observed in real vaults).

16. **Source citations** (deterministic, error-gated). Validates `^[source]`, `^[source:L1-L2]` and `^[source#L1-L2]` markers in wiki pages (`scripts/lint-citations.py`, aggregated into `run-lint.py`). Errors: cited file missing, malformed marker, reversed or zero-start range. Warnings: range past end of file. Markers inside fenced code are ignored. Cited paths are relative to the vault root, normally under `.raw/`. A citation metrics report (coverage stats over the same markers; not a gate) is available via `scripts/citation-metrics.py`.

17. **Stale citations** (deterministic, error-gated). A cited source file changed on disk after ingest — its current hash no longer matches the hash recorded in `.raw/.manifest.json` — or the cited file was never ingested (absent from the manifest) (`scripts/lint-stale-citations.py`, aggregated into `run-lint.py`). Re-run the ingest for any flagged source, then re-validate the citations that point at it.

18. **Path citations** (deterministic, error-gated). A backticked vault path named in page body text — the OpenAPI contract, the runner script, the values file — must resolve on disk (`scripts/lint-path-citations.py`, aggregated into `run-lint.py`). Only tokens whose first segment is an existing top-level directory of the vault are checked, so a bare filename that belongs to another repository (`Constants.java`, `analysis_service.py`) is not a finding; paths inside fenced code blocks are ignored. Catches the rename that leaves citations behind: an OpenAPI spec moved to `-deprecated` while five pages, `hot.md` among them, kept the old name, and no existing gate noticed because dead-link checking only follows `[[wikilinks]]` and citation checking only parses `^[...]` markers. Optional `path_citations` config: `folders`, `extensions`, `ignore`.

19. **Official language** (deterministic, opt-in; migration helper). Page frontmatter `lang:` must
match kb-config.yaml `language.official` unless the page has an explicit
`language.exempt` entry with path, `lang` and reason (`scripts/lint-language.py`,
aggregated into `run-lint.py`). `require_lang_field: true` makes a missing
`lang` an error; `false` turns a correctly written page without `lang` into a
migration warning, but never lets foreign prose through. The body is scored
deterministically with function-word and unambiguous-diacritic profiles for
Catalan, Spanish and English after stripping code, URLs, wikilinks, citations
and frontmatter; short pages (`language.min_words`, default 40) and low-evidence
pages are skipped, not passed. A clearly foreign page fails. Mixed or
uncertain prose is a warning, not a publication blocker: real vaults contain
foreign titles, quotations and technical terms. No decision model sits in this
gate: the same text gets the same verdict. Declarable languages are
`ca`, `es`, `en`, `pt`, `fr`, `de`, `pl`; only `ca`/`es`/`en` have deterministic
profiles, so a page declared in another one is checked for its declaration and
reported as `unscored_language` (warning), never silently passed. Skips with
exit 0 when no `language.official` is configured.

`language-migrate.py` is a one-off migration helper, not part of the lint gate.
It scans pages without `lang:`, asks the decision endpoint a single `choice`
question over `ca|es|en|pt|fr|de|pl|unknown`, and reports each page with
confidence and margin. It writes only when both clear their floors
(`--min-confidence` 0.80, `--min-margin` 0.20), never changes an existing
`lang:`, and does nothing to `wiki/` without `--write`. Measured on
personal-brand-kb: 66 candidates, 62 usable, 4 left for review (short or mixed
pages), and the model disagreed with the deterministic heuristic on 7 of 66,
in favour of the model on the two readable cases.

**Standalone scripts (outside the gate).** `scripts/wiki-survey.py` prints a compact
table of frontmatter + first heading + first callout per page — use it to compare pages
when evaluating merges, dedup or index changes. `scripts/citation-metrics.py` reports
citation coverage (a report, not a gate). Neither runs inside `run-lint.py`.
