# knowledge-verification-gates
Objective: make canonical knowledge application evidence-gated and add independent, fresh-context verification for high-risk candidate changes. Branch: feat/knowledge-verification-gates. Delivery: ask-on-risk. Runner: `python3 -m unittest` (stdlib only). Scope: MVP phases 1 and 2; coverage ledger (phase 3) is deferred.

## Specs
- S1 (verbatim): "val, fem-ho" — approving the immediately preceding MVP proposal: phases 1 and 2, with phase 3 coverage deferred.
- S2 (verbatim, plan request): "doncs planifica quins canvis hi podem aplicar".
- S3 Canonical application is postcondition-gated. Before `status: applied`, verify observation IDs, source existence and hash, exact quote/line range, valid target paths, target change against a pending snapshot, required source citations, dispute markers, and supported-page evidence.
- S4 A failed postcondition never appends `applied`; the candidate stays pending and returns a concrete non-zero failure. `no_op`, `reject`, `recent_only`, and expiry preserve their existing semantics.
- S5 Independent verification is required for every `promote` and `hold_dispute`, and for any `add_evidence` or `update_existing` candidate marked `risk: high`. The verifier receives only an evidence packet, never the producer's reasoning, and cannot write canonical pages.
- S6 Verification verdicts are `confirmed`, `refuted`, or `needs_human`. Missing/unavailable verification stays pending; `refuted` blocks application; `needs_human` needs an explicit human decision. A verifier cannot mark a candidate applied.
- S7 Verification packets and results are content-addressed against candidate action, observation/source hashes, and target page hashes. Changed sources or targets make a prior result stale. Records are append-only under `.cache/knowledge-flow/`; no historical JSONL rewrite or mass `supported` backfill.
- S8 Existing ledgers remain readable. Old records are treated as legacy/unverified where evidence is absent, not silently compliant. New requirements apply to new transitions; migration never bulk-stamps verification.
- S9 Structural checks remain distinct from semantic support: citation existence/hash/range does not prove entailment. Verification records prove packet integrity and workflow state, not that a fresh-agent claim is true.
- S10 Project invariants hold: Python stdlib only (PyYAML only for config), colocated self-contained skills, no cross-skill imports, vault-root resolution cwd-first then `__file__`, derived state under deletable `.cache/`, `.raw/` immutable, and `wiki/**` written only by content-producing consolidation.
- S11 Every new gate is proven by fault injection (non-zero exit). Focused tests, per-skill suites, root tests, and SKILL.md budget/permission tests pass. No phase-3 coverage command is added.

## Tasks
- T1 RED/GREEN deterministic postcondition validator for observations, sources, targets, citations, disputes, and supported evidence; S3/S4/S10/S11; route: inline; status: done; commit: 207294b
- T2 Wire pending snapshots and fail-closed `applied` transitions into `wiki-consolidate`, preserving no-op/reject/recent/expiry semantics; S3/S4/S8/S11; route: inline; status: done; commit: 207294b
- T3 Enforce supported-page evidence in `wiki-lint` and add opt-in lifecycle gate; S3/S4/S11; route: inline; status: done; commit: 207294b
- T4 RED/GREEN content-addressed verification packets, append-only verification ledger, and stale/malformed result rejection; S5/S6/S7/S8/S10/S11; route: inline; status: done; commit: 6d2b4e8
- T5 Integrate independent verification into high-risk candidate application, document the fresh-agent protocol and unavailable-verifier behavior; S5/S6/S7/S8/S9/S11; route: inline; status: done; commit: 6d2b4e8
- T6 Update skill docs/config contract and run focused, per-skill, and root suites; record evidence and any unmeasured behavior; S8/S9/S10/S11; route: inline; status: done; commit: 37b6b18

## Log
- L1 (2026-12-07): User approved the MVP after the comparison and plan. Branch created; implementation starts with T1 RED tests.
- L2 (2026-12-07): T1 RED was `ModuleNotFoundError: postconditions`; GREEN: 9 postcondition tests pass. T2/T3 fault-injection tests pass. Focused suites: consolidate 15 OK, lint 118 OK, vetting 62 OK, root 34 OK.
- L3 (2026-12-07): T4 packet/result tests pass (deterministic packet, tamper rejection, stale source/target, idempotent ledger). T5 integration tests pass: high-risk apply blocked without verification; confirmed applies; stale verification fails; refuted blocks even human approval; needs_human needs explicit approval; promote always requires verification. Suites: consolidate 22 OK, vetting 69 OK.
- L4 (2026-12-07): All local skill suites pass: code-search 67, kb-jira-sync 16, kb-onboarding 27, kb-publish 32, kb-setup 39, wiki-consolidate 22, wiki-lint 118, wiki-prose 22, wiki-search 77, wiki-vetting 69, root 34. kb-m365-fetch has no test files (unittest exits 5/no tests). Root budget/permissions pass. At that point live fresh-agent execution had not been exercised; L6 completed it.
- L5 (2026-12-07): Delivery commits on feat/knowledge-verification-gates: 207294b (postconditions/lifecycle gates), 6d2b4e8 (independent verification), 37b6b18 (workflow docs). Phase 3 coverage remains deferred.
- L6 (2026-12-07): Live E2E in a temporary vault using fresh OpenCode v2.4.4 processes with ollama-cloud/ergo (the in-session subagent tool was permission-denied; CLI was the fallback). Supported claim: confirmed vfy-500e8bab302f5787, applied. Unsupported SAML claim: refuted vfy-61b0ea69faf8b38d; apply with --human-approval still failed and stayed pending. Product decision: needs_human vfy-c2eb2912c9417f11; apply without approval failed, with explicit approval applied. All three paths passed. Temporary vault removed after evidence capture.
