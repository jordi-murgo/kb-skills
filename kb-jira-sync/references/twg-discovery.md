# Stage 0 — TWG Discovery: details

The `twg` CLI connects to Atlassian Cloud via OAuth and provides graph
traversal, semantic search (Rovo), and context discovery that the flat REST API
import cannot match.

**When to run it:** after the import, during the reconcile phase, when you
need to find issues or pages related to the project that are not in the
`.raw/jira/` output — cross-project links, Confluence docs, or semantically
related work items.

**Prerequisites:**

- `twg` installed on `PATH` (see below — install it deliberately, not with a
  piped shell).
- Authenticated against the project's Atlassian site

**Installing `twg`.** Do not pipe the installer into a shell. Download it, read
it, then run it with approval:

```bash
tmp_dir="$(mktemp -d)"; script="$tmp_dir/install.sh"
curl -fsSL https://teamwork-graph.atlassian.com/cli/install -o "$script"
less "$script"          # read before running
```

It is an Atlassian domain, the binary download is checksum-verified, and the
script **posts installation telemetry to `as.atlassian.com` keyed by a stable
`sha256` of your machine UUID** (macOS `IOPlatformUUID`, Linux `/etc/machine-id`).
Export `DO_NOT_TRACK=1` before running it to suppress that. Only after reading it
and saying what it does, run `bash "$script"` and delete `$tmp_dir`.

**Project-local credentials.** TWG supports `TWG_CONFIG_DIR` to store
credentials inside the project directory (gitignored) instead of the
global `~/.config/twg/`. This isolates per-project Atlassian sessions and
enables multi-site/multi-tenant workflows.

Setup (one-time, interactive — opens browser):

```bash
# Create the project-local TWG config directory
mkdir -p .twg

# Login against the project's Atlassian site
TWG_CONFIG_DIR=.twg twg login --site <site-prefix>

# Verify
TWG_CONFIG_DIR=.twg twg doctor
```

Add `.twg/` to `.gitignore` and `TWG_CONFIG_DIR=.twg` to `.env.local` (both
already gitignored). After that, all `twg` commands in this skill assume
`TWG_CONFIG_DIR` is set in the environment — either via `.env.local` or
exported in the shell.

**No `kb-config.yaml` section needed.** TWG reads its own auth from
`TWG_CONFIG_DIR` and resolves the site from the stored credentials.

### Commands

All commands assume `TWG_CONFIG_DIR=.twg` is set in the environment (via
`.env.local` or shell export). If not, prefix each command with
`TWG_CONFIG_DIR=.twg`.

```bash
# 1. Context graph of an issue — shows parent, children, sprints, links, assignee
twg context get PROJ-3

# 2. Semantic search across Jira (Rovo) — finds related issues by meaning, not text
twg rovo search "access control" --app jira --limit 20

# 3. Confluence search — finds wiki pages related to the project
twg confluence search "project name" --limit 10

# 4. JQL query via TWG (richer relationship data than the import script)
twg jira workitem query --jql "project = PROJ AND updated >= -7d ORDER BY updated DESC"

# 5. Work tree — rollup of a person's work across Jira, PRs, docs
twg work-tree <account-id>
```

### What TWG adds over the import script

| Capability | import-jira.py | twg |
|---|---|---|
| Issue fields + comments | ✅ | ✅ |
| Parent/child relationships | flat field | ✅ graph traversal |
| Cross-project issue links | ❌ | ✅ `context get` |
| Semantic search (Rovo) | ❌ | ✅ `rovo search` |
| Confluence pages | ❌ | ✅ `confluence search` |
| Sprint membership | ❌ | ✅ `context get` |
| Person work rollup | ❌ | ✅ `work-tree` |

### How to use it in the reconcile phase

1. Run the import (Stage 1) as usual.
2. For each new or modified issue, run `twg context get <KEY>` to discover
   relationships the flat import misses — cross-project links, sprint
   membership, related Confluence pages.
3. If the context graph surfaces issues outside the project key, note them
   as cross-references in the wiki page (do not import them into `.raw/jira/`
   — they belong to other projects).
4. If Confluence has pages about the project, ingest them via `wiki-ingest`
   as additional sources.

### When TWG is not available

If `twg` is not installed, not authenticated, or `.twg/auth.conf` is missing,
the reconcile phase proceeds normally without it. TWG is a discovery
accelerator, not a dependency. The import script and the wiki reconcile work
standalone.

```bash
# Check if twg is available and project-local credentials exist
command -v twg >/dev/null 2>&1 && [ -f .twg/auth.conf ] && echo "twg ready" || echo "twg not found or not authenticated — skipping discovery"
```
