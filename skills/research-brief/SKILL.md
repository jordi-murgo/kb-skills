---
name: research-brief
description: >
  Construct or audit a structured research brief that the autoresearch skill
  requires before starting a loop: briefs carry brief_version: 1 and enforce
  twelve conventions (W1-W12) against LLM-generated brief failure modes.
  Triggers on: "schreib Brief", "write a research brief", "Brief erstellen",
  "/brief <task-id>", "audit this brief", "validate brief",
  or when a queue task's brief is missing, is "_to brief_", or carries
  brief_version < 1.
allowed-tools: Read Write Edit Glob Grep
---

# research-brief: Brief Construction & Audit

You produce structured research briefs that the `autoresearch` skill consumes. Briefs that pass this skill carry `brief_version: 1` in frontmatter. The `autoresearch` skill hard-gates on this field — a brief without it cannot start a research loop.

The skill has **two modes**: `construct` (write a new brief) and `audit` (validate an existing brief against the conventions and produce a diff with required edits).

---

## Mode selection

1. **Construct mode** — user says: "schreib Brief für R-YYYY-NNN", "/brief R-YYYY-NNN", "write a research brief for <topic>", "Brief erstellen für …".
2. **Audit mode** — user says: "audit brief R-YYYY-NNN", "validate this brief", "check brief", "audit the existing briefs", or you encounter a brief whose `brief_version` is absent / < 1.

If ambiguous: default to `construct` when the task has no brief, `audit` when the task has a brief but no `brief_version`.

---

## Inputs

- **Task ID** (preferred): `R-YYYY-NNN` matching a row in `wiki/meta/research-queue.md`. The skill reads program, priority, deps, title from the queue.
- **Free-form topic** (fallback): a short imperative phrase. The skill will offer to register a new queue row before writing the brief.
- **Existing brief path** (audit mode only): `wiki/meta/brief-R-YYYY-NNN-<slug>.md`.

If a task ID is given but the queue row's `brief` field is already a non-`_to brief_` wikilink, refuse to overwrite. Surface the existing brief path and offer to switch to audit mode.

---

## Convention enforcement — the W1-W12 set

The conventions are detailed in `references/conventions.md`. They map to twelve named failure modes. Six are **hard gates** (the skill refuses to finalize a brief that fails them). Six are **warnings** (the skill produces a brief but flags the failure and requires a one-line rationale).

| ID | Failure mode | Gate level |
|---|---|---|
| W1 | Source-instance anchoring (named firms / vendors from training data) | warn |
| W2 | Unverified numbers in brief frontmatter or topic statement | warn |
| W3 | Confirmation-biased objectives (no falsification question) | **hard** |
| W4 | Binary stopping condition (no must-have / best-effort split) | **hard** |
| W5 | Decision-page deliverable without "Pending Human" marker | **hard** |
| W6 | DACH topic without explicit DE-source quota | warn (hard if `program: DACH \| VERT \| GTM \| LEGAL \| VAL`) |
| W7 | Quantity-only source target ("≥N sources" with no tier breakdown) | warn |
| W8 | Missing Phase-0 scout step | **hard** |
| W9 | Cost ceiling without three-factor justification | warn |
| W10 | No exemplar reference for output structure | warn |
| W11 | Output path direct to `wiki/research/` (not `wiki/meta/draft-…/`) | **hard** |
| W12 | No meta-question check on the framing | **hard** |

The pre-flight checklist in `references/preflight-checklist.md` is the canonical evaluator.

---

## Construct workflow

### Phase 0 — Load context

1. Read `wiki/meta/research-queue.md`. Locate the task row. Extract `program`, `priority`, `title`, `depends_on`.
2. Read `references/conventions.md` and `references/brief-skeleton.md` into working memory.
3. If `program` is in {DACH, VERT, GTM, LEGAL, VAL}, set `requires_de_source_quota = true`.

### Phase 1 — Frame check (W12)

Ask the user one framing question before drafting, even in Auto Mode: the framing decision must be human-confirmed.

**MANDATORY — read [`references/construct-compose.md`](references/construct-compose.md) before asking the Phase 1 question and before composing any section (Phase 2).** It holds the exact W12 question and the per-section rules; skipping it breaks the W1-W12 hard gates. Do NOT load it in audit mode.

### Phase 2 — Compose

Fill every section of the brief skeleton in `references/brief-skeleton.md`; the per-section convention rules are in `references/construct-compose.md`.

### Phase 3 — Pre-flight

Run `references/preflight-checklist.md` over the draft. Each W1-W12 has a check. Any hard-gate failure stops the workflow and returns the brief to phase 2 with the specific gate violation. Warn-level failures surface in the final report.

### Phase 4 — Persist

**MANDATORY — read [`references/construct-persist.md`](references/construct-persist.md) before writing the brief file.** It holds the required frontmatter (`brief_version: 1`, `conventions_applied`, `warnings`) and the queue-row update that `autoresearch` gates on. Do NOT load it before the pre-flight passes.

---

## Audit workflow

1. Read the existing brief file.
2. Run `references/preflight-checklist.md`.

**MANDATORY — read [`references/audit-and-gate.md`](references/audit-and-gate.md) before reporting audit results or setting `brief_version`.** It holds the report format, the hard-gate/warning handling and the `autoresearch` refusal contract. Do NOT load it in construct mode.

---

## Limits & non-goals

- This skill does **not** run web research. It only produces and validates the *brief* that another skill consumes.
- This skill does **not** make program-classification decisions. It reads the program from the queue and asks the user to confirm in Phase 1.
- This skill does **not** rewrite existing wiki content. It only writes to `wiki/meta/brief-…` and updates the queue row.
- Brief versioning is intentionally linear: `brief_version: 1` is the current schema. When conventions evolve, a new schema bumps to `2` and audit mode is responsible for migration.
