# kb-onboarding
Objective: a skill that builds onboarding paths for new team members from the vault's consolidated knowledge. Branch: feat/kb-onboarding (from main 00e292f). Delivery: local commits, push only when the user asks. Test runner: `python3 -m pytest -q tests skills/kb-onboarding/tests`; eval: eval/skill-ablation/run.py.

## Specs
- S1 (L1, L2 verbatim): "y si creamos un skill kb-onboarding para crear caminos para onboarding de nuevos miembros de un equipo. como lo ves?" / "lo hacemos?"
- S2 Only consolidated knowledge: a step may cite only canonical pages under `wiki/` whose frontmatter has `verification: supported` and `maturity` in `developing|mature|evergreen`. Never provisional observations (`.cache/knowledge-flow/observations.jsonl`) and never `.raw/`.
- S3 Computed order: a deterministic script orders the steps so that a page comes after the in-scope pages it links to (prerequisites first). Ties and cycles are broken by a documented deterministic rule.
- S4 Gaps: in-scope pages that are not eligible (seed, unreviewed, disputed) and in-scope wikilinks to pages that do not exist are reported as gaps, not as steps. The agent may file them with `wiki-issues`; the script never does.
- S5 Roles come from `kb-config.yaml`: `onboarding.roles.<role>` with `paths` (wiki-relative folders or pages) and/or `tags`; a page is in scope if it is under any listed path or carries any listed tag. No built-in roles; a missing role or section stops with an error naming the key.
- S6 Freshness gate: `check` exits 1 when `wiki/onboarding/<role>.md` cites a page that no longer exists, is no longer eligible, or was updated after the path page's `updated`; proven by fault injection (AGENTS.md rule 3).
- S7 AGENTS.md rule 5: the script never writes `wiki/**` or `.raw/**`; it prints JSON (and an optional Markdown draft to stdout). The agent writes `wiki/onboarding/<role>.md` using an existing page type, as `save` does.
- S8 No personal data: the path names roles and pages, never people.
- S9 Repo conventions: stdlib only (PyYAML only to read kb-config.yaml, with the install hint), cwd-first root walk for `wiki/` + `.git` rejecting `wiki/SKILL.md`, terse SKILL.md (~3 KB) with commands, contract and rules and no generic writing method, valid `allowed-tools`, README row, example config section, schema reference row.
- S10 Measured from day one: eval tasks comparing arm 0 (no skill text) with arm F (skill text); the skill stays only if F beats 0 on the outcomes it claims.

## Tasks
- T1 feature doc + contract (inline) - done
- T2 skill: SKILL.md, scripts/onboarding-path.py, tests, example config, schema row, README (delegated writer A; reason: parallel unit, disjoint surface, several files)
- T3 eval tasks for kb-onboarding (delegated writer B; parallel unit, disjoint surface)
- T4 commit T2, run eval 0/F x5 on sonnet, analyze (inline)
- T5 commits, report; init-project.py does not know `onboarding` (drift decision still pending, not handled here)

## Log
- L1 (2026-12-02): "y si creamos un skill kb-onboarding para crear caminos para onboarding de nuevos miembros de un equipo. como lo ves?"
- L2 (2026-12-02): "lo hacemos?" Defaults chosen by the assistant (user did not pick a role): roles are configuration; first measured case is a developer role; output is a reading order plus gaps; no people.
- Engram mirror: pending (memory tools unavailable this session).
