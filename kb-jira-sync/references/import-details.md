# Stage 1 — import details

Everything else comes from the `jira` section of `kb-config.yaml` at the vault
root: `base_url`, `project_key`, `output_dir`, `cache_dir`.

### Two directories, two jobs

| Path | Content | Git |
|---|---|---|
| `cache_dir` (default `.cache/jira`) | `<ISSUE-KEY>.json` — the API payload verbatim | **ignored** |
| `output_dir` (default `.raw/jira`) | `<ISSUE-KEY>.md` — rendered, e.g. `PROJ-45.md` | **committed** |

The markdown is the artefact. The cache exists so the renderer can change
without re-fetching: Atlassian Cloud bills API calls against an hourly point
quota, so re-syncing a whole project to fix a formatting bug is a real cost.

```bash
python3 .../import-jira.py --render-only   # rebuild every .md from cache, no API
python3 .../import-jira.py --full          # ignore the cursor, resync everything
python3 .../import-jira.py --debug         # list unhandled ADF node types
```

Deleting the cache is safe. The next run refills it.

### Content-diff writes by default

Each run fetches the project's issues via JQL pagination (`POST /rest/api/3/search/jql`),
caches the verbatim JSON payload in `cache_dir`, and overwrites `<output_dir>/<KEY>.md`
only when the rendered Markdown actually changed — keeping `git status` clean across
no-op runs.

### Failures are not written

If an issue's comments cannot be read, the issue is **skipped** — no file is
written — it is listed on stderr, and the script exits non-zero. The previous
version returned an empty comment list on any error, so a 401 or a dropped
connection rendered as "No comments", counted as a modification, and overwrote
the good file. Treat a non-zero exit as "the vault is incomplete", not "noise".

### What reaches git

The renderer decides what leaves the machine. The JSON cache holds every custom
field, `accountId` and avatar URL Jira returns; the markdown carries only the
deterministic header table below plus rendered description, labels, subtasks,
issue links and comments. Assignee and reporter **display names do reach git** —
that is a deliberate trade, and it is why the vault repository must stay private.
