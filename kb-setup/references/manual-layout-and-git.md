# Manual skill layout, git tracking and naming

**Read when the init script cannot be used or a link, ignore rule or naming question needs the manual commands.**

Links below are relative to the skill root (`kb-setup/`), not to this file.

## 1. Skill layout

Skills live as **real content** in `.agents/skills/<name>/SKILL.md`, tracked in
the repo so they travel with it.

**Claude Code only discovers `.claude/skills/`.** `.agents/skills/` is never
scanned. Bridge them with intra-repo relative symlinks:

```bash
for s in .agents/skills/*/; do
  n=$(basename "$s")
  ln -sfn "../../.agents/skills/$n" ".claude/skills/$n"
done
```

Relative, and both ends inside the repo — so the link survives a clone. Verify
before trusting it:

```bash
for l in .claude/skills/*; do
  [ -f "$l/SKILL.md" ] || echo "BROKEN: $l"
done
```

### The self-referential symlink trap

Running the `ln -s` loop from inside `.agents/skills/` instead of the repo root creates self-pointing links and the skill silently never loads; always verify resolution after creating links.

**Read [`references/symlink-trap.md`](references/symlink-trap.md) when a skill does not load or `ls` reports "Too many levels of symbolic links".** **Do NOT load** it when the verification loop above prints nothing.

## 2. Git tracking

`.agents/` is project content in full — skills and their colocated scripts
travel with the repo, so it is not ignored at all.

`.claude/` is the opposite: local config, except the skills bridge. That one
needs the `dir/*` + negation form, because ignoring `.claude/` outright stops
git descending into it and a later `!.claude/skills/` never matches:

```gitignore
.claude/*
!.claude/skills/
```

Confirm local settings stay out of the repo:

```bash
git check-ignore -v .claude/settings.local.json
```

### `.raw/` in, `.cache/` out

`.raw/` is committed. It is generated, never hand-edited, but `lint-contradictions.py`
globs `.raw/**/*` to decide whether an entity is sourced — ignore it and the gate
still exits 0 while testing nothing, with every entity reading as unsourced.

`.cache/` is the opposite: verbatim API payloads that the source pipelines keep
so a renderer fix does not mean re-fetching everything. It is disposable, it is
large, and it holds fields the renderers deliberately drop — `accountId`s, avatar
URLs, every custom field. Keep it out of the repo:

```gitignore
.cache/
```

### `.cache/`: derived state, tracked policy

Create `.cache/` before any skill builds an index, mirror, scan state, or report, with a `.cache/.gitignore` sentinel (`*` / `!.gitignore`) so its ignore policy travels with the vault. Never ignore `.cache/` outright in the root `.gitignore` (use `.cache/*` + `!.cache/.gitignore` if an old vault has it), and prove both halves before committing.

**Read [`references/cache-sentinel.md`](references/cache-sentinel.md) when creating `.cache/` or repairing its ignore rules** (it has the exact sentinel commands and the proof commands). **Do NOT load** it when `.cache/.gitignore` already exists and `git check-ignore` proofs pass.

## 3. Naming

| Prefix | Origin |
|---|---|
| `wiki-*` | upstream pack — vendored here, so local edits survive, but they are lost if the skill is re-copied from `~/.agents/skills/` |
| `kb-*` | project-local, owned by this repo |
