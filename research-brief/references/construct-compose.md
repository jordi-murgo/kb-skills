# Construct details: frame check and compose

## Phase 1 — Frame check (W12)

Ask one clarifying question to the user, even in Auto Mode:

> The current title is "<title>". Before I draft the brief, are these two assumptions right?
> 1. The framing question itself is well-posed (no broader question we should be answering instead).
> 2. The program assignment "<program>" is the right primary lane.
>
> If you spot a better framing or program, say so. Otherwise reply "go".

This is the one place where Auto Mode does **not** apply — the framing decision must be human-confirmed because it's the one decision the loop cannot recover from later.

## Phase 2 — Compose: section rules

Fill the brief skeleton in `references/brief-skeleton.md`. Every section is mandatory. Sections explicitly designed to enforce conventions:

- **DE-source quota** (W6): if `requires_de_source_quota = true`, include the phrase "≥30% German-language primary sources" (or higher).
- **Stopping condition — two tiers** (W4): explicit `Must-have:` block (gates completion) and `Best-effort:` block ("if not found, write an Evidence-Gap section, do not fabricate").
- **Phase-0 scout requirement** (W8): explicit instruction to spend the first hour verifying that the named sources still exist before deep research.
- **Cost ceiling — three-factor justification** (W9): for `MAX_DEPTH`, `MAX_SOURCES`, `MAX_TOKENS_SYNTHESIS`, name the three inputs: sub-topic count, citation intensity, time-sensitivity.
- **Output path** (W11): all outputs first land in `wiki/meta/draft-<task-id>/`. After human review, a human (or a project-local promotion step) moves them to their final paths; no promotion skill ships with this repo.
- **Exemplar reference** (W10): link at least one existing high-quality wiki page as output-structure exemplar. For first-of-program briefs where no exemplar exists, mark explicitly: `Exemplar: TBD (this brief's output will become the program-{X} exemplar).`
- **Deliverables** (W5): any deliverable inside `wiki/decisions/` must be named `Decision-Brief-…` (not `Decision-…`) and the brief must instruct the loop to add a `Decision Pending Human Review` marker to the frontmatter.
