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
- S11 (L9) The `--markdown` draft is a complete page: frontmatter with an existing vault type (`meta`, else `overview`, else the most common), today's UTC `created`/`updated`, tags `onboarding` + role, `maturity: developing`, `verification: unreviewed`. The agent copies it verbatim; `layout.type_folders` may override the type. And the kb-onboarding checkers self-test gains case (d): the real script draft must pass `check.py` for every task ($0 bridge between script tests and checker grammar).

## Tasks
- T1 feature doc + contract (inline) - done
- T2 skill: SKILL.md, scripts/onboarding-path.py, tests, example config, schema row, README (delegated writer A; reason: parallel unit, disjoint surface, several files)
- T3 eval tasks for kb-onboarding (delegated writer B; parallel unit, disjoint surface)
- T4 commit T2, run eval 0/F x5 on sonnet, analyze (inline)
- T5 commits, report; init-project.py does not know `onboarding` (drift decision still pending, not handled here)
- T6 (inline) fix S3 cycle rule: break cycles by sink SCC, never hoist a waiter; RED test first, differential against HEAD - done (tests 25/25)
- T7 (inline) re-measure kb-onboarding on the opencode backend (small model) - done: 40/40 valid, 0 = 14/20, F = 20/20
- T8 (inline, commits 56fdfe4 + 3ec40cd) S11: frontmatter draft + selftest case (d) - done (27/27 skill tests, 61/61 repo, 18/18 selftest scenarios)

## Log
- L1 (2026-12-02): "y si creamos un skill kb-onboarding para crear caminos para onboarding de nuevos miembros de un equipo. como lo ves?"
- L2 (2026-12-02): "lo hacemos?" Defaults chosen by the assistant (user did not pick a role): roles are configuration; first measured case is a developer role; output is a reading order plus gaps; no people.
- L3 (2026-12-02): "si, vamos a corregirlo y modificamos los tests para que ejecuten opencode en lugar de claude, y usar el modelo pequeño ollama-cloud/deepseek-v4.1-flash:1017 y el grande ollama-cluud/glm-5.3"
- L4 evidence (pm-tags, fixture links): old `order_steps` broke the cycle with `min(len(prereqs[p]-done), p)`, which picked `decisions/Adopt Usage-Based Pricing.md` (it waits on `product/Pricing Model.md`, the cycle member) and placed it at position 2, before its own prerequisite. New rule picks a member of a sink strongly connected component, so the waiter is placed after it. Differential: HEAD p2=`decisions/Adopt Usage-Based Pricing.md` (cycle:true) vs fixed p2=`product/Pricing Model.md`, decision at p3 with `after: [product/Pricing Model.md]`. Regression test: `test_cycle_break_never_places_a_step_before_its_prerequisite`.
- L5 evidence (final measurement, opencode backend, small model, 40 runs, $0.38, 0 invalid): arm 0 = 14/20 pass (0.70), arm F = 20/20 (1.00), verdict "essential", F-0 = +0.30 CI [+0.08, +0.52]. Heldout `onb-pm-tags` 2/5 vs 5/5 (+0.60 CI [+0.03, +0.88]); `onb-dev-path` 3/5 vs 5/5; `onb-gaps` 4/5 vs 5/5; `onb-refresh-stale` 5/5 vs 5/5. Report: `eval/skill-ablation/REPORT-onboarding-opencode.md`; the pre-fix sonnet report stays as `REPORT-onboarding.md`.
- L6 evidence (containment): 0 of 40 transcripts used the `skill` tool, 0 hit a jail denial. `onb-pm-tags/F` writes `2. [[Pricing Model]] — read together with [[Settlement Fees]]` then `3. [[Adopt Usage-Based Pricing]] — after [[Pricing Model]]`.
- L7 (2026-12-02, user relays external review): "No lo lances tal como está. El plan tiene cinco defectos verificables... su propia regla de decisión es imposible de cumplir". Verified point by point; all five hold:
  (1) `page-type` and `in-scope-only` are `critical=False` (`_lib.py`); arm 0's 6 failed runs fail only `no-person` (5), `others-unmodified` (4), `no-provisional` (1) — the pass rate of arm 0 cannot move from script-output improvements, so the "arm 0 ~19/20" branch was unreachable by construction. Root cause of my bad plan: an earlier failure table in conversation aggregated by rep, not by arm.
  (2) No in-scope -> existing out-of-scope links exist in the 4 fixtures (`Release Calendar` is linked only from `index.md`/`log.md`), and `GAP_HEAD_RE` matches the literal `out of scope`, so a `## Out of role scope` section would make `extract()` count those pages as steps and fail `in-scope-only` in every arm that copies the draft.
  (3) Arm 0 executed `path --json` in only 4/15 creation runs (0/5 in `onb-gaps`); `--markdown` is the format that reaches 100% of runs.
  (4) `SKILL.md` is 3.508 B (~850 tokens vs an 18.000 B budget); arm F is already 42% cheaper and 3.5 turns faster than arm 0 with 20/20 — slimming risks the load-bearing critical rules (.raw/ never cited, only index/log/hot touched) for ~250 tokens.
  (5) `analyze.py` `verdict()` returns "incomplete" without arms F and 0, and arm F reads `HEAD:skills/kb-onboarding/SKILL.md`, which still has the old cycle rule until commit — so "delete baseline, run 0 N" was un-analyzable and destroyed the comparison.
- L8 decision: adopt the reviewed alternative — commit the sink-SCC fix and the opencode backend now; no SKILL.md slimming and no re-measure now (the data already answers: essential, cheaper, 20/20). If the script is touched later, emit the full frontmatter from `path --markdown` (reaches 100% of runs; kills `type: onboarding` at the root) and add to `_selftest.py` one case per task piping the real `--markdown` output through `check.py` (closes the level-2/3 bridge; $0). Any future N re-measure: after the fix commit, separate `--out`, `--arms 0 F N`, `analyze.py --challenger N`, baseline kept.
- L9 (2026-12-02): "dale, commit, y arranca la implementación" — commits 56fdfe4 (cycle fix) and 3ec40cd (opencode backend) landed on feat/kb-onboarding; implementation started: S11 frontmatter draft + selftest bridge, per the reviewed plan (L8).
- Engram mirror: pending (memory tools unavailable this session).
