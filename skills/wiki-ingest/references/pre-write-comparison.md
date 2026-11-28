# Pre-write comparison

Every candidate is compared before any canonical write:

1. Refresh the canonical index only when explicit index maintenance is warranted; ordinary ingest does not hide a stale/missing index by silently rebuilding it.
2. Search the atomic claim with `--scope all`; drop the observation itself when comparing recent hits.
3. Read matched canonical text and recent provenance. Classify `duplicate`, `corroborates`, `extends`, `contradicts`, or `novel`.
4. Use `wiki-vetting` to reject sensitive/ungrounded input and distinguish durable from ephemeral input. Read probabilities and undecided axes; a model label is not evidence.
5. Record the candidate before applying `no_op`, `add_evidence`, `update_existing`, `hold_dispute`, `promote`, `recent_only`, or `reject`.
6. After a write, verify the exact changed page carries the source citation and represents the candidate action. Do not run a second semantic round over prose the ingest just generated.

This ordering makes duplicate creation a prevented write, not a post-creation cleanup task.
