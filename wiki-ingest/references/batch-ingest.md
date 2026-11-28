# Batch ingest

Steps:

1. List files and confirm the batch unless the user already named the complete set.
2. Extract and record all observations source by source; preserve each source's own hash, lines, and time.
3. Retrieve/classify related observations together so two files supporting one claim become `corroborates`, not two pages.
4. Apply candidate actions once per canonical subject. Then maintain index, log, hot, overview, and dashboard once for the changed batch.
5. Report sources, observations, candidates by action, pages created/updated, disputes held, and recent-only items.

For 30+ sources, checkpoint every 10 sources. Never parallelize canonical writes or address allocation.
