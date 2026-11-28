# Raw issue header table

Read state from the deterministic header table at the top of each `.raw/jira/<KEY>.md`:

```markdown
# PROJ-45: Summary title

| Field | Value |
|---|---|
| Type | Story |
| Status | In Progress |
| Priority | High |
| Assignee | Ada Lovelace |
| Reporter | Alan Turing |
| Created | 2026-01-05T09:00:00.000+0100 |
| Updated | 2026-07-28T14:22:00.000+0200 |
| Due Date |  |
| Project | PROJ — Project Name |
| Parent | PROJ-12 |
| URL | https://org.atlassian.net/browse/PROJ-45 |
```

So `rg '^\| Status \|' .raw/jira/` answers the status question for the whole
project in one call.
