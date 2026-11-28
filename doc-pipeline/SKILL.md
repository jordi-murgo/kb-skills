---
name: doc-pipeline
description: "Convert source documents (.doc/.docx/.pdf/.pptx/.pptm/.xlsx/.html/...) into ingest-ready Markdown for the wiki vault: raw conversion, quality-control annotations, human approval gate, then a clean file for wiki-ingest. Pre-ingest conversion only — it never files pages into the wiki. Checkworthy facts are flagged, never auto-verified. Triggers on: convert to markdown, doc pipeline, konvertiere für ingest, QC dieses Dokument, ingest-fertig machen."
allowed-tools: Read Write Edit Glob Bash WebFetch WebSearch Task
---

# doc-pipeline: Documents → Ingest-ready Markdown

Turns raw source documents into **ingest-ready Markdown** for the wiki, with a
human approval gate in the middle. The clean output feeds the `wiki-ingest` skill.

```
<vault>/.raw/**/pre-convert/<file>     Stage 0  source (immutable)
        │  convert-doc.py
        ▼
<vault>/.raw/_staging/<slug>.md        Stage 1  raw markdown  + _ref/<slug>.ref.md
        │  QC pass (this skill) — annotate in place, do NOT edit content
        ▼
<vault>/.raw/_staging/<slug>.md        Stage 2  raw MD + <!-- REVIEW --> comments
        │  human reads annotations → sets status: approved        ← APPROVAL GATE
        ▼
        │  finalize-md.py
        ▼
<vault>/.raw/<slug>.md                 Stage 4  clean, ingest-ready → wiki-ingest
```

**Core rule: QC annotates, it never rewrites.** Every concern becomes a comment;
the author decides what to act on. The Stage-4 file carries the original
information verbatim, minus conversion artifacts.

The two helper scripts live in `scripts/` next to this skill:

```bash
python3 .agents/skills/doc-pipeline/scripts/convert-doc.py   # Stage 1
python3 .agents/skills/doc-pipeline/scripts/finalize-md.py   # Stage 4
```

The scripts operate on the **current vault**: they walk up from the working
directory (then from their own location) for a directory holding `wiki/` and
`.git` whose `wiki/` is not a skill (no `wiki/SKILL.md`). Run them from the
vault root, or from anywhere inside it; outside a vault they refuse to run.
Uses `markit` when installed globally (`npm i -g @shiftlabs/markit`), or falls
back automatically to `npx -y @shiftlabs/markit` (no global install needed;
`markit-ai` is only a compatibility shim for `@shiftlabs/markit`). A `pandoc`
reference and macOS `textutil`/`libreoffice` pre-handling are used when
available. Never run `markit onboard` (it overwrites `AGENTS.md`), and for URLs
download the file with `curl` before converting (markit's built-in HTTP fetcher
resets on some servers).
---

## When to use

- Source documents land in a `pre-convert/` folder under `.raw/` and need ingesting.
- The user names a document and says "convert", "QC", "prüfen", "ingest-fertig".
- A batch: "convert all of these", "process everything in pre-convert".

Single doc → run the stages inline. 2+ docs → dispatch one subagent per document
for Stage 1+2 in parallel (see Batch mode), then review and finalize.

---

## Stage 1 — Convert (deterministic, no judgement)

```bash
python3 .agents/skills/doc-pipeline/scripts/convert-doc.py "<path/to/source>"
# custom staging layout, e.g. a vault that nests under .raw/training/:
python3 .agents/skills/doc-pipeline/scripts/convert-doc.py "<src>" --out-dir .raw/training/_staging
```

- Writes `.raw/_staging/<slug>.md` (markit) and `.raw/_staging/_ref/<slug>.ref.md` (pandoc, for docx/doc/html/epub).
- Pre-handles `.doc` (textutil/libreoffice→docx), `.pptm` (→.pptx), strips dead temp image links.
- PDF/pptx/xlsx have **no pandoc reference** → QC compares the raw MD against the **original** (`Read` opens PDFs and images directly).

Do not hand-edit in this stage. If markit produced garbage, note it and stop.

---

## Stage 2 — Quality Control (annotate in place)

Read three things: the **raw MD**, the **reference** (`_ref/<slug>.ref.md` if present),
and the **original** (`Read` the source for PDFs/decks). Then write annotations
**into the raw MD file** using the schema below. **Never alter the prose itself** —
only insert HTML comments and the header block.

### 2a–2d. Header, annotation schema, example, Mermaid

**MANDATORY — read [`references/qc-annotation-schema.md`](references/qc-annotation-schema.md) before writing any annotation in Stage 2.** It holds the PIPELINE-REVIEW header (`finalize-md.py` checks `status:`), the REVIEW comment syntax, categories, example and Mermaid rule.

**Do NOT load it** for Stage 1, Stage 3, Stage 4 or batch dispatch alone.


---

## Stage 3 — Approval gate (human)

Present a compact summary per document: **fidelity score, flag tally, the
`checkworthy` list, and the top 3 high-severity items.** Then stop. The author:

1. reads the annotated staging file,
2. optionally requests a Mermaid insertion or a **fact-check** (see below),
3. sets `status: approved` in the PIPELINE-REVIEW header.

Never finalize a document the author has not approved.

---

## Stage 4 — Finalize (deterministic)

```bash
python3 .agents/skills/doc-pipeline/scripts/finalize-md.py .raw/_staging/<slug>.md
```

- Refuses unless `status: approved` (override `--force`).
- Strips the PIPELINE-REVIEW header and all `<!-- REVIEW -->` comments.
- Writes clean `.raw/<slug>.md`, ready for `wiki-ingest`. Leaves staging as audit trail.

Then hand off: "Run wiki-ingest on `.raw/<slug>.md`".

---

## Fact-check protocol (on request only)

**Read [`references/fact-check-protocol.md`](references/fact-check-protocol.md) when the author asks to check/verify a claim or fact-check a document.**

**Do NOT load it** during QC (only flag, never web-search) or when no fact-check was requested.

---

## Batch mode (parallel)

For multiple documents, dispatch **one subagent per document** in a single
message. Each runs Stage 1 + Stage 2 and reports a short summary. Brief each with:
the source path, the `convert-doc.py` call, this skill's QC checklist + schema,
"annotate in place, do not rewrite prose; do NOT web-search — only flag", and
"report under 250 words: fidelity, flags, checkworthy". Then present the combined
gate summary and finalize only what the author approves.

---

## Notes

- Annotation language follows the **vault's content language** (e.g. German).
- Do **not** add YAML frontmatter to staging/ingest-ready files — `wiki-ingest`
  owns frontmatter. The PIPELINE-REVIEW header is an HTML comment, not frontmatter.
- `.raw/_staging/` is regenerable; recommend gitignoring it.
- Privacy: if a source contains personal/sensitive data, pseudonymize per the
  vault's CLAUDE.md rules BEFORE conversion — the pipeline does not redact.
