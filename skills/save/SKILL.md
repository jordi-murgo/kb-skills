---
name: save
description: >
  Save the current conversation, answer, or insight into the wiki vault as a
  structured note. Analyzes the chat, determines the right note type, creates frontmatter,
  files it in the correct wiki folder, and updates index, log, and hot cache.
  Triggers on: "save this", "save that answer", "/save", "file this",
  "save to wiki", "save this session", "file this conversation", "keep this",
  "save this analysis", "add this to the wiki".
  Not for ingesting an external source (use `wiki-ingest`) or running research (use `autoresearch`).
allowed-tools: Read Write Edit Glob Grep
---

# save: File Conversations Into the Wiki

---

## Note Type Decision

Determine the best type from the conversation content:

| Type | Folder | Use when |
|------|--------|---------|
| `question` | wiki/questions/ | Multi-step analysis, comparison, or a direct answer to one specific question |
| `concept` | wiki/concepts/ | Explaining or defining an idea, pattern, or framework |
| `source` | wiki/sources/ | Summary of external material discussed in the session |
| `decision` | wiki/decisions/ | Architectural, project, or strategic decision that was made |
| `meta` | wiki/meta/ | Full session summary, or any note that is about the wiki itself |

The `type:` field must use one of these values (plus `entity`, `domain`,
`comparison`, and `overview`, which this skill does not create). `synthesis`
is not a type: it is a `question` page.

---

## Save Workflow

2. **Ask** (if not already named): "What should I call this note?" Keep the name short and descriptive.
3. **Determine** note type using the table above.
5. **Create** the note in the correct folder with full frontmatter.
7. **Update** `wiki/index.md`. Add the new entry at the top of the relevant section.
8. **Append** to `wiki/log.md`. New entry at the TOP:
   ```
   ## [YYYY-MM-DD] save | Note Title
   - Type: [note type]
   - Location: wiki/[folder]/Note Title.md
   - From: conversation on [brief topic description]
   ```
9. **Update** `wiki/hot.md` to reflect the new addition, and refresh `wiki/dashboard.md` from `wiki/goals.md` and the filed note's evidence before confirming (covered by the single log entry from step 8).
10. **Confirm**: "Saved as [[Note Title]] in wiki/[folder]/."

---

## Frontmatter Template

```yaml
---
type: <question|concept|source|decision|meta>
title: "Note Title"
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags:
  - <relevant-tag>
maturity: developing
verification: unreviewed
related:
  - "[[Any Wiki Page Mentioned]]"
sources:
  - "[[source-page]]"   # a wiki page; cite raw files inline with ^[.raw/...]
---
```

Every `question` page also carries:
```yaml
question: "The original query as asked."
answer_quality: solid
```

For `decision` type, add:
```yaml
decision_date: YYYY-MM-DD
decision_status: active
```
