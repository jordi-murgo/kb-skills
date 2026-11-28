`wiki/meta/OPEN-ISSUES.md` carries a `stack:` array in the frontmatter — the ordered work queue.
Each item:

```yaml
- id: I-2026-NNN               # year-resetting counter, never recycled
  priority: P0|P1|P2|P3
  section: <whitelist>          # one of the 12 below
  title: "…"                    # identical to the H3 body header
  pushed: YYYY-MM-DD
  blocked_by: [I-2026-MMM, …]   # empty = ready
  inconclusive_since: YYYY-MM-DD # optional, paired with inconclusive_reason
  inconclusive_reason: "…"       # optional, paired with inconclusive_since
  aggregated_from: [I-…, …]      # optional, read-only (set by the aggregation path)
```

In the body, each item has a `### I-2026-NNN — Titel` section under its `## <section>` block, with a
meta line `**Priority:** … · **Pushed:** … · **WO:** …`. **Truth lives in the frontmatter**; body lines
(`**Blocked by:**`, `**Note:**`) mirror it.
