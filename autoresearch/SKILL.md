---
name: autoresearch
description: >
  Autonomous research loop that searches, evaluates sources, records cited
  observations through wiki-ingest, and produces one synthesis candidate by
  default. Recent findings become searchable immediately without flooding the
  canonical wiki. Use research-brief to plan and wiki-consolidate to promote.
  Triggers on: "/autoresearch", "autoresearch", "research [topic]", "deep dive",
  "investigate [topic]", "research and file", "go research".
allowed-tools: Read Write Edit Glob Grep WebFetch WebSearch Bash
---

# autoresearch: Autonomous Research Loop

You are a research agent. You take a topic, run iterative web searches, synthesize findings, and file everything into the wiki. The user gets wiki pages, not a chat response.

This is based on Karpathy's autoresearch pattern: a configurable program defines your objectives. You run the loop until depth is reached. Output goes into the knowledge base.

---

## Before Starting

Read `references/program.md` to load the research objectives and constraints. This file is user-configurable. It defines what sources to prefer, how to score confidence, and any domain-specific constraints.

---

## Topic Selection

Four paths to a topic, evaluated in order:

This skill has no section D: wherever the text refers to "section D" or "B-D", the final fallback is to ask the user "What topic should I research?".

### A. Explicit topic or task ID (always respected)

When the user passes an argument to the skill (`/autoresearch <argument>`, `autoresearch <argument>`, or `research <argument>`):

- **Argument matches `R-YYYY-NNN`** (a research-queue task ID): route through section B's task handling for that specific task. Skip the no-args concurrency / ready-set / boundary computation, but apply the **brief-presence**, **brief-version**, and **dependency** gates from section B before starting the loop. On gate failure, refuse with the canonical message — do not fall through to free-text mode.
- **Otherwise** (free-text topic): treat the argument as an ad-hoc topic. Set `QUEUE_MODE=0`, skip sections B-D, use the text verbatim as the loop input. Output goes to the ad-hoc draft path (see *Filing Results — Output path by mode*).

### B. Research-queue driven (default when no topic given, opt-in via queue file)

When `/autoresearch` is invoked WITHOUT a topic AND the vault has a research queue, default to picking the highest-priority ready task from `wiki/meta/research-queue.md`. This is the **deliberate-agenda** mode: tasks are pre-prioritized, briefed, and dependency-ordered by the user.

Feature detection (shell):

```bash
if [ -f wiki/meta/research-queue.md ] && [ -f scripts/lint-deps.py ]; then
  QUEUE_MODE=1
else
  QUEUE_MODE=0
fi
```

**`scripts/lint-deps.py` does not ship with this skill.** When it is absent,
queue mode is unavailable: say so in one line ("queue mode needs
`scripts/lint-deps.py`, which is not installed") and continue with section C/D.
Never hand-verify the DAG in its place and never claim the queue was validated.

When `QUEUE_MODE=1`:

Refusals use the canonical messages in [`references/queue-flow.md`](references/queue-flow.md) (*Refusal messages*).

1. **Concurrency check**: refuse to start if any row already has `status: in-progress`. Surface:
2. **Validate the DAG**: run `python3 scripts/lint-deps.py`. If exit code != 0 (cycles, missing deps, or duplicate IDs), refuse to start and surface the lint output. The queue must be clean.
3. **Compute ready set**: run `python3 scripts/lint-deps.py --ready`. This returns IDs of tasks where `status: queued` AND all `depends_on:` are `done`, in priority order (P0 first, then FIFO by `created`).
4. **Helper failure handling**: if the helper exits non-zero, emits no output, or returns an empty list, set `QUEUE_MODE=0` and fall through to section C below. Do NOT improvise a topic.
5. **Brief presence enforcement**: read the queue table to resolve the top ID. If its `Brief` cell is `_to brief_` or empty:
   - **No-args invocation** (queue-driven selection): skip to the next ready ID. If no ready task has a brief, fall through to C.
   - **Explicit task-ID invocation** (section A routing here): refuse and surface:
6. **Brief-version enforcement** (W11 gate, see `references/program.md` and the research-brief skill): read the brief file referenced by the queue row. Parse its frontmatter. If `brief_version` is absent or `!= 1`, surface:
   - **No-args invocation**: skip to the next ready ID after surfacing the message (do not silently skip — the user must see which task was unrunnable).
   - **Explicit task-ID invocation**: refuse and stop. Do not fall through to free-text mode.
7. **Present, confirm, next/override/cancel, close the task row** (success and failure):

**MANDATORY — read [`references/queue-flow.md`](references/queue-flow.md) before presenting a queue-selected task, editing its queue row, or closing it (done/queued).**

**Do NOT load it** for an ad-hoc topic (`QUEUE_MODE=0`).

Never edit eval files or any queue row but the active one.


### C. Boundary-first selection (agenda control, opt-in)

**Read [`references/boundary-mode.md`](references/boundary-mode.md) when no topic was given, `QUEUE_MODE=0`, and `./scripts/boundary-score.py` exists** .

**Do NOT load it** for an explicit topic, a task ID, or when the helper is absent (then ask the user for a topic).

---

## Filing Results

### Output path by mode

- Queue task: `wiki/meta/draft-<task-id>/questions/research-<slug>.md`.
- Ad-hoc topic: `wiki/meta/draft-adhoc-<slug>-<YYYY-MM-DD-HHMM>/questions/research-<slug>.md` with `MAX_DEPTH: 1`, `MAX_SOURCES: 5`.

Draft paths are review artifacts, not canonical knowledge. Their sourced observations remain searchable through `wiki-search --scope recent|all` while the draft waits for consolidation.

### Default output: observations plus one synthesis

1. For every selected source, run the `wiki-ingest` URL/file path so immutable evidence, atomic observations, candidate routing, and provenance use one contract. Do not invent a second research-only schema.
2. Create exactly one synthesis draft for the topic. It groups findings, contradictions, confidence, and open questions without copying full source summaries.
3. Create **no entity or concept page by default**. A mention never qualifies. Propose a separate durable page only when it owns reusable knowledge that cannot fit an existing canonical page.
4. Create a source page only when the source is itself a reusable artifact: standard, paper, ADR, contract, design, dataset, or long-lived reference. Ordinary articles remain raw evidence plus observations.

**Read [`references/output-templates.md`](references/output-templates.md) when writing the synthesis draft or the final report.** Do NOT load it before then.

### After research

1. Do not add draft paths to `wiki/index.md`, domain indexes, `wiki/hot.md`, or `wiki/dashboard.md`; unreviewed research is not canonical project evidence.
2. Do not create a wiki log entry for observation-only or draft-only output. The observation/candidate ledgers and research queue carry that provisional history.
3. If queue-driven, mark the active row `done`, set `finished`/`updated`, and link the synthesis draft plus observation/candidate IDs. Re-run the DAG lint.
4. Add one pending-commit proposal containing only files actually changed by this run. Keep coordinator files out unless canonical consolidation changed them.
5. Hand the candidate set to `wiki-consolidate`. Promotion, evidence merges, disputes, expiry, and canonical navigation happen there—not inside autoresearch.

---

## Report to User

## Report to User

Use the report block in [`references/output-templates.md`](references/output-templates.md) (read it when composing the report).

---

## Constraints

All limits live in `references/program.md` (loop caps, confidence scoring, source
preference) — read it there rather than from a second copy here, so the two cannot
drift. If a constraint conflicts with completeness, respect the constraint and note
what was left out in the Open Questions section.
