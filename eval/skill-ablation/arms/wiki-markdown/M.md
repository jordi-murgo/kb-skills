# wiki-markdown: Wiki Markdown Conventions

Reference this skill when writing any wiki page. The wiki extends standard Markdown with wikilinks, embeds, callouts, and YAML frontmatter. Getting syntax wrong causes broken links, invisible callouts, or malformed frontmatter.

This skill owns markdown syntax, not the words. For prose style — removing AI
tells, STE-80 sentence structure, Spanish/Catalan tell lists — use `wiki-prose`
and its `scripts/prose_check.py` checker.

---
Rules:
- Case-sensitive on some systems. Match the exact filename.
- No path needed: the wiki resolves by filename uniqueness.
- If two files have the same name, use `[[Folder/Note Name]]` to disambiguate.

---
| Type | Aliases | Use for |
|------|---------|---------|
| `contradiction` |: | Conflicting information (wiki convention) |
| `gap` |: | Missing information or open questions (wiki convention) |
| `key-insight` |: | Important takeaway (wiki convention) |
| `stale` |: | Outdated content needing review (wiki convention) |

---
## Properties (Frontmatter)

YAML frontmatter defines metadata for each page. The wiki reads these fields for display and search.

```yaml
---
type: concept                    # plain string
title: "Note Title"              # quoted if it contains special chars
created: 2026-04-08              # date as YYYY-MM-DD (not ISO datetime)
updated: 2026-04-08
tags:
  - tag-one                      # list items use - format
  - tag-two
maturity: developing
verification: unreviewed
related:
  - "[[Other Note]]"             # wikilinks must be quoted in YAML
sources:
  - "[[source-page]]"
---
```

Rules:
- Flat YAML only. Never nest objects.
- Dates as `YYYY-MM-DD`, not `2026-04-08T00:00:00`.
- Lists as `- item`, not inline `[a, b, c]`.
- Wikilinks in YAML must be quoted: `"[[Page]]"`.
- `tags` field: the wiki reads this as the tag list, searchable across the knowledge base.

**MANDATORY — read [`references/frontmatter.md`](references/frontmatter.md) in
full before creating a page of type `source`, `entity`, `concept`,
`comparison`, `question`, `decision`, or `domain`, or when the vault uses
bilingual terminology.** It defines universal `maturity` and `verification`,
type-specific fields including `decision_status`, and terminology rules.

**Do NOT load** it for a page whose type and fields you are simply editing —
the rules above are sufficient for that.

---

## Tags
## What NOT to Do

- Do not use `[link text](path/to/note.md)` for internal links: use `[[Note Name]]` instead.
- Do not use HTML inside callouts: stick to Markdown.
- Do not use `##` inside a callout body: headings don't render inside callouts.
- Do not write `tags: [a, b, c]` inline in frontmatter: use the list format.
- Do not write ISO datetimes in frontmatter (`2026-04-08T00:00:00Z`): use `2026-04-08`.
