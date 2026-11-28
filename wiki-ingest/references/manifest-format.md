# Manifest format and delta check

```bash
# Check if manifest exists
[ -f .raw/.manifest.json ] && echo "exists" || echo "no manifest yet"
```

**Manifest format** (create if missing):
```json
{
  "sources": {
    ".raw/articles/article-slug-2026-04-08.md": {
      "hash": "abc123",
      "ingested_at": "2026-04-08",
      "observation_ids": ["obs-0123456789abcdef"],
      "candidate_ids": ["cand-0123456789abcdef"],
      "pages_created": [],
      "pages_updated": ["wiki/concepts/existing-topic.md"]
    }
  }
}
```

**Before ingesting a file:**
1. Compute a hash: `shasum -a 256 [file] | cut -d' ' -f1` (macOS) or
   `sha256sum [file] | cut -d' ' -f1` (Linux). Any stable digest works, but use
   the same one consistently — mixing md5 and sha256 makes every source look
   changed.
2. Check if the path exists in `.manifest.json` with the same hash.
3. If hash matches, skip. Report: "Already ingested (unchanged). Use `force` to re-ingest."
4. If missing or hash differs, proceed with ingest.

**After ingesting a file:**
1. Record `{hash, ingested_at, observation_ids, candidate_ids, pages_created, pages_updated}` in `.manifest.json`.
2. Write the updated manifest back. Empty page arrays are valid and expected for duplicate or recent-only input.

Skip delta checking if the user says "force ingest" or "re-ingest".
