---
name: kb-setup
description: >
  Configure a project knowledge base: wire the skill layout under .agents/skills/,
  make skills discoverable, set up the deterministic lint gates, and connect the
  M365 / Jira / GitLab source pipelines. Use when bootstrapping a new KB project
  or repairing an existing one. Triggers on: "set up the KB", "configure the
  knowledge base", "bootstrap kb", "repair skills", "/kb-setup".
allowed-tools: Read Write Edit Bash Grep Glob
---

# kb-setup: Configure a Project Knowledge Base

This wires the plumbing. Vault *content* structure belongs to the `wiki` skill —
this skill covers the layout, discovery, gates, and pipelines around it.

`scripts/init-project.py` does the deterministic work from a small answers file.
Run it from the PROJECT (any directory under its `.git`), never from the upstream
kb-skills repository (it refuses with exit 2). Paths below assume the skill is at
`.agents/skills/kb-setup/`. Stdlib only, no network, never writes `wiki/` or `.raw/`.

## Procedure

1. **Ask the project questions.** Print the template and ask the user for each
   point: project name and keywords, which pipelines to enable (`jira`, `m365`,
   `wiki_publish`) with their identifiers, and which optional sections
   (`embeddings`, `code_search`, `decisions`, `repos`) they want.

   ```bash
   python3 .agents/skills/kb-setup/scripts/init-project.py questions > answers.json
   ```

2. **Write the answers.** Edit `answers.json` with the replies. Omit a section or
   set `enabled: false` to leave it out. Never put credentials in it: answers are
   refused if they carry tokens, passwords or login URLs (Jira reads
   `ATLASSIAN_EMAIL` / `ATLASSIAN_API_KEY` from `.env.local`). Paths must be
   relative: no absolute, `~` or `..`.

3. **Preview.** Writes nothing; reports each step as created / updated /
   unchanged / skipped.

   ```bash
   python3 .agents/skills/kb-setup/scripts/init-project.py init --answers answers.json --dry-run
   ```

4. **Apply.** Idempotent: a second run reports everything unchanged.

   ```bash
   python3 .agents/skills/kb-setup/scripts/init-project.py init --answers answers.json
   ```

   It creates the `.claude/skills/<name>` relative symlinks, the `.gitignore`
   rules (`.claude/*` + `!.claude/skills/`; `.cache/` is handled by a sentinel,
   `.raw/` stays tracked), `.cache/.gitignore`, `kb-config.yaml` (only the enabled
   sections; an existing config is never overwritten), `.env.example`, and the
   wiki-maintenance block in the project `AGENTS.md` between its marker comments
   (only that block is replaced on re-run).

   The script never touches `CLAUDE.md`. If the project has one, add the single
   pointer line by hand (`Read and follow AGENTS.md for project instructions and
   wiki maintenance.`); details in
   [`references/project-instructions.md`](references/project-instructions.md).

5. **Check the toolchain and credentials.** Exit 1 when something enabled in
   the config is missing. Never installs anything: it names the command and the
   page.

   ```bash
   python3 .agents/skills/kb-setup/scripts/init-project.py doctor
   python3 .agents/skills/kb-setup/scripts/init-project.py doctor --json
   ```

   Reports each tool (`pwsh`, `markit`, `gws`, `node`, `ollama`) as required by
   the capabilities this vault enables, or optional; checks `ATLASSIAN_EMAIL` /
   `ATLASSIAN_API_KEY` when `jira` is enabled, reading the process environment
   then `.env.local` then `.env`. It prints whether a value is **set**, never the
   value, and for every missing item prints `how:` — the exact command (or the
   URL that creates the token). Pass that line to the user verbatim rather than
   paraphrasing it. Install commands and how to obtain each token:
   [`references/tools-and-credentials.md`](references/tools-and-credentials.md).

6. **Verify.** Exit 1 on any failure.

   ```bash
   python3 .agents/skills/kb-setup/scripts/init-project.py verify
   ```

   Checks: every skill link resolves, `.claude/settings.local.json` is ignored,
   `.raw/` is not, the `.cache/` sentinel works, the AGENTS.md block occurs once,
   `kb-config` parses with its required keys, and `run-lint.py` passes when
   `wiki/` exists. Skills are live in the same session once linked.

## Repair

| Symptom | Action |
|---|---|
| A skill does not load, `Too many levels of symbolic links` | Re-run step 4 from the project root; it replaces self-pointing links. Detail: [`references/symlink-trap.md`](references/symlink-trap.md) |
| `refused: ... upstream kb-skills repository` | You are in the kb-skills checkout; `cd` into the project or pass `--root` |
| `kb-config.yaml` exists, `skipped` | Intended. Edit it by hand: [`references/config-contract.md`](references/config-contract.md), [`references/kb-config-schema.md`](references/kb-config-schema.md) |
| `AGENTS.md has malformed kb-skills markers` | Fix the start/end comments by hand (exactly one each, in order), re-run. See [`references/project-instructions.md`](references/project-instructions.md) |
| `.cache/` ignore rule or sentinel questions | [`references/cache-sentinel.md`](references/cache-sentinel.md) |
| A lint gate looks wrong or passes vacuously | [`references/gate-verification.md`](references/gate-verification.md) |
| `doctor` reports `MISS pwsh` / `markit` / `gws` | Install it: commands per tool in [`references/tools-and-credentials.md`](references/tools-and-credentials.md). Never let a script download its own toolchain. |
| `doctor` reports `MISS ATLASSIAN_*` | Create the API token at <https://id.atlassian.com/manage-profile/security/api-tokens> and put both values in `.env.local` (steps in the same reference). |

## References (read only when the task needs them)

- [`references/manual-layout-and-git.md`](references/manual-layout-and-git.md): the manual commands behind steps 4 (links, git tracking, naming).
- [`references/lint-gates-and-pipelines.md`](references/lint-gates-and-pipelines.md): lint gates, `run-lint.py`, source pipelines, `twg`.
- [`references/config-contract.md`](references/config-contract.md): the `kb-config.yaml` contract and rules, the AGENTS.md block, the manual checklist.
- [`references/tools-and-credentials.md`](references/tools-and-credentials.md): every runtime the skills need, the install command for each, and how to obtain each token.
