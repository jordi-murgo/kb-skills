# config-contract-drift
Objective: one config contract. What the scripts read, what kb-config.example.yaml documents and what kb-setup/scripts/init-project.py accepts must agree, enforced by a test that fails on divergence. Branch: on top of feat/kb-onboarding (it adds `onboarding`). Status: PLANNED, not started (waiting for the user's go).

## Specs
- S1 (verbatim): "hagamos también un plan de como afrontar la deriva de init-project.py e incluir todo lo qu ese quedó atras"
- S2 Source of truth is what the code reads. The example documents every section/key the scripts read; init-project accepts what the example documents, with typed validation (relative paths, ints, bools).
- S3 A gate fails when the three diverge: section level by scanning `load_config*(..., "x")` in Python and `$Cfg.x` in PowerShell; key level for the sections init-project owns. Proven by fault injection.
- S4 Additive only: no key that works today stops being accepted.

## Evidence (2026-12-02)
| section | read by scripts | in example | accepted by init-project |
|---|---|---|---|
| project, wiki_publish, code_search, decisions, repos | yes | yes | yes |
| jira | yes | yes | partial (no cache_dir, output_dir) |
| m365 | yes (graph-fetch.ps1) | yes | partial (no output, window, sharepoint.max_file_size_mb) |
| embeddings | yes | yes | partial (no db) |
| gmail | to verify | yes | no |
| wiki_search, knowledge_flow, trust, layout, path_citations, tags | yes | NO | no |
| onboarding | yes (kb-onboarding) | yes | no |
AGENTS.md documents `wiki_search`; the example has no such section.

## Tasks
- D1 inventory of sections and keys each script reads (Python + PowerShell, incl. gmail), verified against code
- D2 RED tests: section-level and key-level drift gates
- D3 complete kb-config.example.yaml and kb-config-schema.md with documented defaults
- D4 init-project: single schema table, typed validation, template and `questions` updated; existing tests stay green
- D5 fault injection: a fake key in the example breaks the gate (non-zero exit)
- D6 rerun the kb-setup eval tasks (~4 USD), no regression from 20/20

## Left behind (backlog, by priority)
- P0 vaults: vulcano-kb, sbd-kb, telxius-kb hold the uncommitted skills resync mixed with the user's own work; commit the `.agents/skills` + `skills-lock.json` part separately (user's decision). No backup wanted (user, 2026-12-02).
- P1 workshop (9 Dec): deck repo has uncommitted changes; 1:15 timing gap after removing slide 8; conclusion idea 3 lost its evidence; slide 4 says "24 skills, 38 scripts" (25 once kb-onboarding merges); SharePoint fix awaits a real-run confirmation.
- P2 kb-onboarding (feat/kb-onboarding): skill committed c987e9f; eval tasks in progress; measure 0 vs F, then merge on the user's OK.
- P3 this drift plan.
- P4 behaviour unmeasured after progressive disclosure: wiki-lint, wiki-issues, kb-jira-sync, doc-pipeline (~10 USD).
- P5 gates phase: replace ~9.5 KB of guardrail prose already enforced by scripts (wiki-issues, wiki-fold, wiki-consolidate, kb-publish).
- P6 housekeeping: merged branches fix/m365-sharepoint-download and chore/skill-optimization-split can go; chore/skill-optimization and backup/skill-optimization-presplit only with the user's OK; vulcano-kb keeps the obsolete flat `m365.output_dir`; Engram mirror pending; `run.py --verify-arms` now needs `--f-ref 241dc78`.

## Log
- L1 (2026-12-02): S1 request. Plan written; not started.
- L2 (2026-12-02): "no necesitamos backup" -> sbd-kb backup item dropped.
