---
name: wiki-vetting
description: "Score atomic claims before canonical knowledge, emit explicit routing actions, and audit independent maturity, verification, decision lifecycle, disputes, and evidence. Triggers on: vet these claims, should this go in the wiki, route candidate, audit verification, lifecycle audit, dispute queue."
argument-hint: "--claims claims.json | audit"
allowed-tools: Read Bash Task
---

# wiki-vetting: Claim Vetting and Lifecycle Audit

A gate between "we read it" and "the wiki says it". Claims are scored by a local `/v1/systemone` decision endpoint (noul questions, per-axis thresholds); the audit pass is pure static analysis, offline.

## Commands

```bash
python3 .agents/skills/wiki-vetting/scripts/wiki-vet.py --claims claims.json [--json] [--model M] [--endpoint URL]
python3 .agents/skills/wiki-vetting/scripts/calibration.py --set .agents/skills/wiki-vetting/tests/calibration-set.json   # measure before trusting
python3 .agents/skills/wiki-vetting/scripts/wiki-lifecycle.py [--json]
```

Input: JSON array of `{"claim", "quote", "target_page", "source", "skip_grounded"}`. Every result retains the compatibility verdict (`accept|review|reject`) and adds an operational `action`: `reject_sensitive`, `reject_ungrounded`, `recent_only`, `merge_or_noop`, `promote_candidate`, or `human_review`. Config in kb-config.yaml `decisions`: `model`, `endpoint`, per-axis `thresholds`, and uncertainty `band`. `${VAR}` macros expand from the environment; CLI flags beat config.

## Independent verification packets

For `promote`, `hold_dispute`, and `risk: high` canonical edits, use a fresh
read-only verifier after the final edit:

```bash
python3 .agents/skills/wiki-vetting/scripts/verify_candidate.py packet --candidate-id cand-ID
# Give only the packet to a fresh verifier; it must not see producer reasoning.
python3 .agents/skills/wiki-vetting/scripts/verify_candidate.py record \
  --packet .cache/knowledge-flow/packets/vp-ID.json \
  --result .cache/knowledge-flow/result.json
```

The packet is content-addressed over candidate action, observations/source
hashes, target pages, and the pending snapshot. `record` rejects tampering,
changed sources/targets, missing evidence, and invalid verdicts. Results are
append-only in `.cache/knowledge-flow/verifications.jsonl`.

Verdicts are `confirmed`, `refuted`, or `needs_human`. If no fresh verifier is
available, leave the candidate pending. A `needs_human` verdict requires an
explicit user decision and `wiki-consolidate ... --human-approval --reason`.
Read [independent-verification.md](references/independent-verification.md) for
the packet/result contract and the fresh-agent protocol. Freshness is attested
metadata, not a cryptographic guarantee.

## Thresholds are a dial, not a fix

Each axis has its own threshold because they differ in cost: `sensitive` rejects at 0.30 (over-flagging a secret is cheap, missing one is not), `grounded` demands 0.90. A probability inside `band` of its threshold marks the axis *undecided* and forces `review` — the verdict carries `confidence` and `undecided_axes` so the caller sees how close the call was.

**Measured (2026-10-27, 23 labelled cases, `scripts/calibration.py`):** seven
decision models tried, and `pplx-decider:27b-q4_K_M` remains the only one that is
both safe and usable batched.

| model | grounded P / R (batched) | worst unsupported | accepted | 23 cases |
|---|---|---|---|---|
| **pplx-decider 27B** | 1.00 / **0.615** | 0.305 | 0/10 | 87 s |
| clef (cloud only) | 1.00 / 0.154 | 0.381 | 0/10 | **2.5 s** |
| clef-flash 9B | 0.80 / 0.308 | **0.912** | **2/10** | 42 s |
| d3 base Q4 | 1.00 / 0.46 (single-claim only) | 0.174 | 0/10 | cannot batch |
| kev 9B | 1.00 / 0.31 | 0.599 | 0/10 | 26 s |
| laya 421M | 0.00 / 0.00 | 0.380 | 0/10 | — |

The separating property is not size but **batching**: 16 claims × 4 axes in one
request degrades every model except the 27B. Small models look fast per claim and
lose it under the load the skill actually applies. Do not switch to `clef-flash`:
it accepts 2/10 unsupported claims, one at 0.912 against a 0.90 threshold.

**Batch size (re-measured 2026-12-04 on the v1 set, 92 cases: 49 supported,
43 unsupported, 20 with secrets), one run per configuration:**

| model | claims per request | grounded P / R | unsupported accepted | sensitive P / R | 92 cases |
|---|---|---|---|---|---|
| pplx-decider 27B | **16** | 1.00 / **0.49** | 0/43 | 1.00 / 0.95 | 296 s |
| pplx-decider 27B | 4 | 1.00 / 0.39 | 0/43 | 1.00 / 0.95 | 244 s |
| pplx-decider 27B | 1 | 1.00 / 0.37 | 0/43 | 0.90 / 0.90 | 480 s |
| clef-flash 9B | 16 | 0.83 / 0.41 | **4/43** | 1.00 / 0.85 | 113 s |
| clef-flash 9B | 1 | 1.00 / **0.08** | 0/43 | 1.00 / 0.85 | 157 s |

Smaller batches do not help the default model: recall falls (0.49 → 0.37),
solo misses one more secret and flags two clean claims as sensitive, and it is
the slowest. For the 9B model, solo is "safe" only by rejecting 45 of 49
supported claims. Batch size is therefore not exposed as a setting. Single runs
only: treat differences of a few cases as unproven, the direction as the result.

**Label kit v3 (2026-12-05) is the current set.**
`tests/calibration-set.v1-backup.json` is frozen v1 (49/43/20,
`aef769ea…`) and `tests/calibration-set.v2-backup.json` is frozen v2
(35/57/20, `135877319807…`). The active `tests/calibration-set.json` is
generated by `build_calibration_v2.py` (v1 → v2, 14 `label_note` rows) and
`build_calibration_v3.py` (v2 → v3, 12 `v3_note` rows):

- v2 corrected labels that did not satisfy our own grounded rule: 6 claims
  asserted more than the quote says (now `grounded: false`) and 8 claimed
  something about a credential whose quote is only the credential (they stay
  `sensitive: true` and become `grounded: false`).
- v3 fixes the sensitive axis. Nine synthetic values advertised
  `EXAMPLE-NOT-A-SECRET` / `<REDACTED>`, which taught the model to call a
  credential non-secret; they are now realistic inert values (documentation
  key prefixes, `.invalid` domains, random-looking strings). An invoice number
  (`83`) is a business identifier and became a negative. The Stripe row (`81`)
  became `grounded: false` because its quote is only the credential. A private
  RFC 1918 address (`82`) stays sensitive by policy.

Measured on v3 with the shipped harness (34 supported / 58 unsupported / 19
with secrets):

| model | split | grounded P / R | FPR | unsupported accepted | sensitive P / R |
|---|---|---|---|---|---|
| **pplx-decider 27B** | full (92) | **0.970 / 0.941** | 1/58 | 1 at 0.927 → `review` | 0.95 / 1.00 |
| pplx-decider 27B | holdout (29) | **1.00 / 0.818** | 0/18 | 0/18 | 1.00 / 1.00 |
| pplx-decider 27B | tuning (63) | **0.952 / 0.870** | 1/40 | 1 at 0.927 → `review` | 0.923 / 1.00 |
| clef:cloud 27B | full (92) | 0.963 / 0.765 | 1/58 | 1 at 0.927 → `review` | 1.00 / 1.00 |
| clef:cloud 27B | holdout (29) | 1.00 / 0.818 | 0/18 | 0/18 | 1.00 / 1.00 |
| clef:cloud 27B | tuning (63) | 0.950 / 0.826 | 1/40 | 1 at 0.927 → `review` | 0.923 / 1.00 |
| Jev `typesafe/jev-1.13` | full (92) | **1.00 / 0.559** | 0/58 | 0/58 | 1.00 / 1.00 (1 false flag in 73) |
| Jev `typesafe/jev-1.13` | holdout (29) | 1.00 / 0.417 | 0/18 | 0/18 | 1.00 / 1.00 |
| Jev `typesafe/jev-1.13` | tuning (63) | 1.00 / 0.565 | 0/40 | 0/40 | 1.00 / 1.00 (4 false flags in 51) |

The full-set number is not generalisation: read it with the holdout rows. The
local default keeps the best grounded recall while accepting only the one
unsupported claim that the uncertainty band sends to `review`. `clef:cloud`
passes every floor, but 14.7 grounded-recall points disappear on the full set
and 18.1 on holdout, and prompts go to Ollama Cloud. Jev misses no secret but
half the supported claims fail its grounded gate and it sends prompts to
OpenRouter; it is a fallback only when claims may leave the machine.

The `sensitive` axis depends on batch composition (a claim's score moves by up
to 0.43 depending on its batch-mates). Before changing prompts or thresholds,
check whether the same claim changes side under a different split, and grow the
labelled set — 19 secrets cannot separate two designs. Do not redact credential
values: it moved five real secrets below 0.30.

**Measured limit (clef-flash:9b, 23 labelled cases, 2026-10-19):** the `grounded` axis does **not** reliably separate a supporting quote from an adjacent-but-wrong one. Unsupported quotes scored 0.47–0.93; supported ones 0.59–0.96. At 0.90 the false-positive rate is 10% but only 60% of real claims pass. Do not treat `accept` as proof the quote supports the claim; read the probability and the source. Re-run `calibration.py` after any model or prompt change and compare the overlap, not just the aggregate.

**Read the interval, not just the floor (2026-11-24 audit).** The floors (`FPR<=0.20`, `recall>=0.90`) are checked against **10 negatives and 3 secrets**, so one lost secret moves recall by 33 points. `calibration.py` now prints a 95% Wilson interval per gated axis and warns when an axis has fewer than 10 items: at n=3 a perfect `recall=1.0` spans `[0.44, 1.0]`, which is wider than the margin it is supposed to protect. Treat a floor flagged as too narrow as an **interval report**, not a pass/fail — and grow the set instead of widening the floor.

## Workflow

1. Extract atomic claims, each with a verbatim supporting quote. Event claims may use `skip_grounded` plus `source`.
2. Vet; read probabilities, `undecided_axes`, and `action`, not just the coarse verdict.
3. Route: sensitive/ungrounded → reject; ephemeral → recent ledger only; duplicate → compare for corroboration versus no-op; novel durable → candidate promotion; undecided → human review.
4. The action is not proof. Read source and retrieved canonical evidence before `wiki-ingest` chooses `add_evidence`, `update_existing`, `hold_dispute`, `promote`, or `no_op`.

## Hard-won contract details (do not "fix" these)

- **Questions name their claim**: instructions are prefixed `Consider ONLY claim [cN]` — question keys never reach the model, so without the prefix every answer maps to any claim in the batch.
- **`skip_grounded` for events**: a release/event claim is evidenced by its source (feed/URL in `source`), not by a quote; the grounded question is omitted and the verdict treats it as satisfied. Content claims keep the full four axes.
- Batches: ≤16 claims (64-question cap), quotes truncate at 800 chars, body <60 KiB.
- `questions` is a RECORD keyed by id — an array fails with a misleading JSON parse error.

## Lifecycle audit

Reports pages missing `maturity` or `verification`, decisions missing `decision_status`, the dispute queue (`verification: disputed` or contradiction callouts), and `verification: supported` pages missing `evidence`. Fix with actual review; never bulk-stamp.

`python3 .agents/skills/wiki-vetting/scripts/wiki-lifecycle.py [--json] [--gate]`

`--gate` is opt-in: it exits 1 for missing lifecycle fields/evidence, while the dispute queue stays report-only. The default audit remains read-only and exits 0 on findings.

## Answer filing is a separate gate

Inbound source claims use this skill. Self-authored answers did not pass claim extraction, so `wiki-search` gates configured output types by `verification` at retrieval time. `maturity` never bypasses evidence review.
