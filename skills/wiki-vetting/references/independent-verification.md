# Independent verification protocol

Use this for every `promote`, `hold_dispute`, and `risk: high` canonical
application. The producer and verifier must not share a reasoning context.

## Sequence

1. Record the canonical `pending` transition with `wiki-consolidate` **before**
   editing. It captures `target_snapshot`.
2. Make the final canonical edit.
3. Build the packet:

   ```bash
   python3 .agents/skills/wiki-vetting/scripts/verify_candidate.py \
     packet --candidate-id cand-ID
   ```

   The default output is `.cache/knowledge-flow/packets/vp-<hash>.json`.
   The packet contains only the action, exact source excerpts/hashes, target
   pages/hashes, and the pending snapshot. It does not contain the producer's
   reason, vetting probabilities, or conversation.

4. Start a **fresh read-only subagent**. Give it the packet path and this
   instruction:

   > Read only the packet and the cited source/target files. Try to refute the
   > claim and the proposed canonical effect. Do not write wiki pages or
   > candidate ledgers. Return a result JSON with verdict `confirmed`,
   > `refuted`, or `needs_human`, exact evidence paths/lines, and a concise
   > reason. Use `confirmed` only when the exact source supports the claim and
   > the target change is justified. Use `needs_human` for a real product or
   > scope decision.

   If the runtime cannot create a fresh subagent, stop and leave the candidate
   pending. Do not substitute the producer or the original vetting score.

5. Save the result under `.cache/knowledge-flow/` and record it:

   ```bash
   python3 .agents/skills/wiki-vetting/scripts/verify_candidate.py record \
     --packet .cache/knowledge-flow/packets/vp-<hash>.json \
     --result .cache/knowledge-flow/result.json
   ```

   Recording rejects a tampered packet, changed sources/targets, invalid
   verdicts, missing verifier identity, and confirmed/refuted results without
   evidence.

6. Apply through `wiki-consolidate`. Its gate checks the same candidate/source/
   target state. `refuted` blocks; `needs_human` requires an explicit user
   decision and:

   ```bash
   python3 .agents/skills/wiki-consolidate/scripts/consolidate.py decide cand-ID \
     --status applied --human-approval --reason "User approved: <exact decision>"
   ```

## Result schema

```json
{
  "schema": "kb-skills/verification-result/v1",
  "packet_id": "vp-<16 hex>",
  "packet_sha256": "<64 hex>",
  "verdict": "confirmed",
  "verifier": {"kind": "fresh-agent", "identity": "<agent/session id>"},
  "evidence": [
    {"path": ".raw/source.md", "lines": "42-47", "note": "supports claim"}
  ],
  "reason": "The exact source range supports the claim and the target change."
}
```

`verifier.kind` is `fresh-agent` or `human`. `confirmed` and `refuted` require
non-empty evidence. `needs_human` may carry an empty evidence list, but still
requires a reason. Evidence paths must be vault-relative and cannot escape it.

## Limits

- The ledger proves packet integrity and that the recorded verdict matches the
  candidate/source/target state at record time. It does not prove the verdict is
  true or that the verifier was genuinely fresh; `verifier` is an attestation.
- The verifier is read-only. Only consolidation may write canonical pages, and
  only after its deterministic postconditions and verification gate pass.
- A changed source or target makes the packet/result stale. Rebuild the packet
  and verify again; never edit the ledger to force a pass.
