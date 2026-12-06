# kb-config.yaml contract, agent instructions and verification (manual reference)

**Read when editing kb-config.yaml by hand, adding a supported key, installing the AGENTS.md block manually, or running the checklist by hand.**

Links below are relative to the skill root (`kb-setup/`), not to this file.

## 6. `kb-config.yaml` — current supported contract

One file at the vault root configures every pipeline. **No project-specific
value belongs in skill code**: if you need to change a URL, project key, model,
endpoint, source directory, or output path, it belongs here.

### Creating one

```bash
cp <kb-skills>/kb-config.example.yaml kb-config.yaml
```

The canonical top-level sections are:

| Section | Consumer | Required when |
|---|---|---|
| `project` | M365 fetchers | Running Graph fetch; `name` is required |
| `jira` | `kb-jira-sync` | Importing Jira |
| `wiki_publish` | generic `kb-publish` deployer | Publishing with `deploy-wiki.py` |
| `m365` | `kb-m365-fetch` | Fetching M365 data |
| `embeddings` | `wiki-search` | Optional; defaults are local |
| `code_search` | `code-search` | Optional; independent code index |
| `decisions` | `wiki-vetting` | Optional; defaults are local |
| `repos` | `wiki-git-ingest` | Watching repositories |
| `language` | `wiki-lint` official-language gate | Optional; enabled by `language.official` |

Use this shape; omit optional sections rather than inventing alternative keys:

**MANDATORY — read [`references/kb-config-schema.md`](references/kb-config-schema.md) in full before creating or editing `kb-config.yaml`, adding a supported key, or diagnosing a config error message.** It holds the YAML shape, `source_dirs`/`code_search` semantics, format resolution and the error table.

**Do NOT load** it when only enabling or disabling a section whose keys already exist.

### Rules and defaults

1. **Paths are relative to the vault root.** Absolute paths, `~`, and `..`
   traversal are rejected before network or filesystem writes.
2. **No credentials, ever.** Jira reads `ATLASSIAN_EMAIL` and `ATLASSIAN_API_KEY`
   from the environment, `.env`, or `.env.local` (scripts load both files; the
   process environment wins); macros such as `${WIKI_OLLAMA_URL}` receive values
   from the same sources.
3. **`enabled` only applies to pipeline sections** — `jira`, `wiki_publish`,
   and `m365`. `embeddings`, `code_search`, `decisions`, and `repos` are optional
   sections without an `enabled` switch.
4. **Defaults are consumer-specific.** Omit an optional section to use its
   documented defaults; when an enabled pipeline needs a value, its script
   stops and names the missing key instead of guessing.


## 7. Project agent instructions and state views

Install [the maintenance block](assets/project-agents-block.md) into the PROJECT root `AGENTS.md`, not this upstream repository's instruction file. This makes content maintenance mandatory even when a task bypasses a specific ingest/save skill.


**MANDATORY — read [`references/project-instructions.md`](references/project-instructions.md) in full before installing or updating the maintenance block in the project `AGENTS.md`.** **Do NOT load** it when the task does not touch project instructions.

## 8. Verification checklist

```bash
ls .agents/skills/                                   # real dirs, no symlinks
for l in .claude/skills/*; do [ -f "$l/SKILL.md" ] || echo "BROKEN: $l"; done
git check-ignore -v .claude/settings.local.json      # still ignored
python3 .agents/skills/wiki-lint/scripts/run-lint.py                          # gates run
```

Skill registration is live: a newly linked skill becomes invocable in the same
session that created it. If one does not appear, the link is broken — check its
resolution rather than restarting.
