# Skill ablation, Phase 0: static classification of SKILL.md instruction blocks

Scope: all 24 `<skill>/SKILL.md` at the repo root. No model runs; classification is by evidence in the text only. Class `?` means unsure between the two letters (the base letter is used for the byte totals). Generated from line-anchored block boundaries so that byte counts are exact.

## Method

- **Block**: a section, table, bullet or paragraph that carries one distinct instruction (code fences stay with the instruction they illustrate; headings stay with the first block under them).
- **A** project-specific fact a model cannot know (script paths, flags, config keys, formats, documented gotchas, thresholds).
- **B** generic method or knowledge a capable model likely does by default.
- **C** guardrail or policy a model would not do by default. Each C block notes `[gate: ...]`: whether a deterministic gate could replace the prose (yes / partial / no).
- `bytes` = whole file size in bytes (frontmatter included). `%A/%B/%C` are shares of **body bytes** (everything after the closing frontmatter `---`; blank lines included in the block they sit in). `description bytes` = the frontmatter `description` text only, measured separately.
- **Predicted simplifiability** (rule of thumb, then adjusted by judgment): high if %B >= 30, med if 12 <= %B < 30, low otherwise. It predicts how much body text could be removed without changing behaviour, assuming the model keeps its default habits; it is a hypothesis for Phase 1, not a result.
- A skill whose A and C blocks mostly restate what a script already enforces is flagged in the rationale; those C blocks are candidates for replacement by a gate rather than by deletion.

## 1. Summary (sorted by %B descending)

| skill | bytes | #blocks | %A | %B | %C | description bytes | predicted simplifiability | rationale |
|---|---:|---:|---:|---:|---:|---:|---|---|
| wiki-markdown | 6273 | 18 | 47 | 53 | 0 | 317 | high | Standard Obsidian/Markdown syntax (embeds, callouts, math, tables, mermaid) is the B bulk; A is the wiki frontmatter conventions. |
| wiki-prose | 7607 | 8 | 35 | 53 | 12 | 513 | high | AI-tell and STE lists are B, but a model may know them yet not apply them (B vs C unresolved); prose_check.py is a ready oracle. |
| save | 4407 | 18 | 57 | 43 | 0 | 429 | high | Writing-style and what-to-save judgment is B; folder map, log/index/hot updates and frontmatter are A and must stay. |
| vampirize | 4762 | 18 | 32 | 32 | 36 | 211 | med | 32% B but every B block is B? (due-diligence framing); 36% C licence and code-copy policy stays, part of it already enforced by license-gate. |
| ego-browser-research | 2552 | 13 | 47 | 19 | 34 | 455 | med | Small file; 19% B? (search-then-read, snapshot-first), rest is A commands and C browser-handoff guardrails. |
| wiki-ingest | 15034 | 33 | 71 | 18 | 11 | 498 | med | 18% B? spread thin (read fully, context discipline, contradictions) in a 14 KB file dominated by A schemas; most B bytes outside the top 3 (2.5 KB). |
| doc-pipeline | 10374 | 16 | 63 | 17 | 20 | 452 | med | 17% B? is the proofreading category checklist; A pipeline schema and C annotate-only/approval gate remain (finalize-md enforces the gate). |
| autoresearch | 13679 | 27 | 77 | 11 | 12 | 436 | low | Only the 3-round search loop (1.1 KB) is firm B; 77% A queue/draft mechanics; 75% of the C bytes are script-gate candidates. |
| research-brief | 9655 | 14 | 74 | 11 | 15 | 441 | low | W1-W12 is project policy (A?) though several items are generic research hygiene; 11% B? only. |
| wiki-sync | 1765 | 8 | 93 | 7 | 0 | 338 | low | 93% A: tiny file of flags, state path and detection gotchas. |
| wiki | 8763 | 9 | 86 | 7 | 7 | 418 | low | 86% A scaffolding and layout; only the persona opening (7%) is generic. |
| wiki-consolidate | 6563 | 23 | 71 | 7 | 22 | 381 | low | 71% A decision tables; 22% C project policy, with append-only and dry-run rules gate-able. |
| wiki-lint | 14131 | 25 | 89 | 7 | 5 | 441 | low | 89% A: 18 numbered checks bound to scripts; the B? judgment checks are a small slice. |
| wiki-issues | 15097 | 28 | 68 | 7 | 25 | 414 | low | 68% A schema; 25% C, about 54% of it already enforced by lint-open-issues or git status: replace prose with the gate, do not just delete. |
| kb-gmail-fetch | 7233 | 16 | 89 | 5 | 7 | 405 | low | 89% A API gotchas with measured evidence; its C rules (mailbox-scan guard, immutable .raw/) are script- or hook-guarded. |
| code-search | 4011 | 13 | 63 | 3 | 34 | 384 | low | 63% A, 34% C install/authorization guardrails; B limited to 'read results before claiming'. |
| wiki-search | 6802 | 20 | 67 | 3 | 31 | 361 | low | 31% C abstention/labelling policy that models do not do by default; 67% A; B marginal. |
| wiki-vetting | 5748 | 13 | 94 | 2 | 3 | 296 | low | 94% A measured thresholds, model table and endpoint contract. |
| kb-setup | 16001 | 28 | 88 | 2 | 9 | 376 | low | 88% A layout/config contract; C is mostly gate-enforced (fault-injection and secret rules). |
| wiki-git-ingest | 2252 | 8 | 98 | 2 | 0 | 321 | low | 98% A: config contract and gotchas. |
| kb-jira-sync | 10647 | 20 | 89 | 1 | 9 | 216 | low | 89% A (TWG, cache/output split, failure semantics); C install and token rules. |
| kb-m365-fetch | 5211 | 10 | 93 | 0 | 7 | 318 | low | 93% A tenant and Graph gotchas; no generic method text. |
| kb-publish | 4931 | 9 | 80 | 0 | 20 | 239 | low | 80% A; 20% C dry-run/VPN/order guards, part script-enforced. |
| wiki-fold | 8928 | 17 | 58 | 0 | 42 | 407 | low | 0% B; 42% C extractive and dry-run invariants, about 42% of those C bytes gate-able (count and structure checks). |
| **all 24** | 192426 | 412 | 73 | 12 | 15 | 9067 | | body bytes 180394; of the B share 7 pts of body are `B?`, of the A share 4 pts are `A?` |

Reading the table: only a minority of bytes are generic method. Most of the corpus is A (formats, commands, gotchas) or C (guardrails). Many C blocks are already enforced by the scripts or hooks they describe (see `[gate: yes]`), so the prose there is redundant insurance, not the only defence.

## 2. Per-skill block tables

Columns: id, first ~8 words, class, justification. For B and B? blocks the justification is followed by **Testable:** the observable action in a transcript that would show the model does it by default (ablation probe).

### wiki-markdown

6273 bytes, body 5881, description 317 bytes. A 47% / B 53% / C 0%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-markdown: Wiki Markdown Conventions | A? | Wiki dialect overview; division of labour with wiki-prose. |
| 02 | Wikilinks | B | Standard wikilink syntax: basic, alias, heading, block. **Testable:** Model writes [[Name/alias]] and [[Name#Heading]] correctly without being shown the table. |
| 03 | Rules: | A | Match exact filename; resolve by uniqueness; `[[Folder/Name]]` for duplicates. |
| 04 | Embeds | B | Embed syntax `![[...]]` for notes, sections, images (width), PDF, audio. **Testable:** Model uses ![[image.png/300]] for sized image embeds. |
| 05 | Callouts | B | Callout syntax and fold markers (`-`, `+`). **Testable:** Model writes `> [!note]- Title` for collapsed callouts. |
| 06 | All callout types | B? | Standard Obsidian callout types and aliases. **Testable:** Model picks a valid callout type (warning, tip, example) for the content. |
| 07 | contradiction : Conflicting information (wiki convention) | A | Wiki-specific callout types: contradiction, gap, key-insight, stale. |
| 08 | Properties (Frontmatter) | A | Frontmatter template with maturity/verification/related/sources. |
| 09 | Rules: | A | Flat YAML, YYYY-MM-DD dates, list tags, quoted wikilinks. |
| 10 | MANDATORY — read [references/frontmatter.md](references/frontmatter.md) in | A | Conditional-load rule for the frontmatter reference. |
| 11 | Tags | B? | Inline and nested tags; no `#` in frontmatter tag lists. **Testable:** Model writes `#parent/child` inline and bare names in frontmatter. |
| 12 | Text Formatting | B | Bold/italic/strike/highlight/code. **Testable:** Model uses ==highlight== and ~~strike~~. |
| 13 | Math | B | Inline/block math with `$`/`$$`. **Testable:** Model writes block math with `$$`. |
| 14 | Code Blocks | B | Fenced code blocks with language. **Testable:** Model fences code with a language tag. |
| 15 | Tables | B | Standard Markdown table. **Testable:** Model writes pipe tables with separator row. |
| 16 | Mermaid Diagrams | B | Mermaid fences and supported diagram types. **Testable:** Model emits a ```mermaid fence for a diagram request. |
| 17 | Footnotes | B | Footnote syntax. **Testable:** Model uses [^1] footnotes. |
| 18 | What NOT to Do | A | Wiki conventions: [[ ]] not md links, list tags, date format, no HTML/## in callouts. |

### wiki-prose

7607 bytes, body 7007, description 513 bytes. A 35% / B 53% / C 12%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-prose: prose without AI tells | B | Goal: rewrite agent prose so a careful person could have written it; two passes. **Testable:** Given a robotic paragraph, model rewrites it removing filler without being given a rubric. |
| 02 | Pass 1: the tells | B | 26 AI-writing tells and fixes (not-X-but-Y, em dash glue, 'delve', gerund riders, sales words). **Testable:** Rewrite drops 'delve/leverage/seamless', closers like 'That is the real win', and hedge stacks. |
| 03 | Pass 2: STE-80 structure | A? | Sentence rules with numeric limits (<=20 / <=25 words, <=6 sentences); STE itself is generic, limits are not. |
| 04 | Language rules (ES / CA) | B? | Spanish/Catalan tell equivalents and replacements. **Testable:** Given ES/CA text with 'cabe destacar' / 'garantizando', model removes or splits them without translating. |
| 05 | Fidelity rules (non-negotiable) | C | Preserve facts, numbers, certainty; never touch wikilinks, code, paths, frontmatter, citations. [gate: partial; diff of protected tokens and numbers] |
| 06 | When not to act | C | Skip quotes, titles, pre-2022 text; do not rewrite legal normative text. [gate: no] |
| 07 | Checker | A | prose_check.py usage and findings-are-hints rule. |
| 08 | scripts/spell_probe.py — spell_probe, the orthography companion of | A | spell_probe: hunspell, protected fragments, language declaration, exit 2 on missing dictionary. |

### save

4407 bytes, body 3789, description 429 bytes. A 57% / B 43% / C 0%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | save: File Conversations Into the Wiki | B | Motivation: save good answers; the wiki compounds. **Testable:** Given a useful analysis in chat, model offers/performs saving it as a note rather than leaving it in chat. |
| 02 | Note Type Decision | A | Type-to-folder map (question/concept/source/decision/meta). |
| 03 | The type: field must use one of these | A | Allowed type values; `synthesis` is a `question` page. |
| 04 | If the user specifies a type, use that. | B? | Honour user type, else pick best fit; default `question`. **Testable:** Model honours an explicit type, otherwise picks a type consistent with content. |
| 05 | Save Workflow | B | Step 1: scan conversation for most valuable content. **Testable:** Model selects the substantive insight, not the whole transcript. |
| 06 | Ask (if not already named): "What should I | A? | Prescribed question 'What should I call this note?' (ask only if unnamed). |
| 07 | Determine note type using the table above. | A | Apply the type table. |
| 08 | Extract all relevant content from the conversation. Rewrite | B? | Rewrite conversation into declarative present tense. **Testable:** Saved note has no 'the user asked...' phrasing; states knowledge directly. |
| 09 | Create the note in the correct folder with | A | Create note in the mapped folder with full frontmatter. |
| 10 | Collect links: identify any wiki pages mentioned in | B? | Add mentioned wiki pages to `related`. **Testable:** Frontmatter `related` lists wikilinks to pages mentioned in the chat. |
| 11 | Update wiki/index.md. Add the new entry at the | A | Index entry added at TOP of relevant section. |
| 12 | Append to wiki/log.md. New entry at the TOP: | A | Log entry format, newest at top. |
| 13 | Update wiki/hot.md to reflect the new addition. | A | Refresh hot.md and dashboard.md; no extra log entry. |
| 14 | Confirm: "Saved as [[Note Title]] in wiki/[folder]/." | A | Exact confirmation string. |
| 15 | Frontmatter Template | A | Frontmatter fields: maturity, verification, answer_quality, decision_*. |
| 16 | Writing Style | B | Declarative present tense, self-contained, link concepts, cite sources. **Testable:** Saved note reads cold, uses [[wikilinks]] for mentioned concepts, avoids conversational framing. |
| 17 | What to Save vs. Skip | B | Judgment: save insights/decisions/analyses; skip mechanical Q&A and temp debugging. **Testable:** Model declines to file a trivial lookup answer and files a multi-step analysis. |
| 18 | If it's already in the wiki, update the | B? | Update existing page instead of duplicating. **Testable:** Before creating, model searches the wiki (Grep/Glob) and edits an existing page if one matches. |

### vampirize

4762 bytes, body 4476, description 211 bytes. A 32% / B 32% / C 36%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | Vampirize: Subagent-Guided Reuse Evaluation | B? | Framing: bounded adoption decision, not feature list or code copy. **Testable:** Final answer is one of a closed set of outcomes with a target, not a feature inventory. |
| 02 | python3 .agents/skills/vampirize/scripts/license-gate.py inspect /tmp/candidate --json | A | license-gate inspect/compat commands. |
| 03 | The licence gate is conservative engineering policy, not | C | Non-zero gate result means do not copy; kb-skills direct-code reuse closed until target declares a licence. [gate: yes; exit code] |
| 04 | Required subagent split | C | Use independent subagents before recommending adoption. [gate: no; could be checked from transcript] |
| 05 | Role Reads Returns — never source code | B? | Three analyst roles (source, project fit, rights): ordinary due-diligence decomposition. **Testable:** Model reads licence/README/tests and target files separately and lists risks and rejection reasons. |
| 06 | Give the source analyst this hard constraint: never | C | Analyst never returns code, pseudocode or distinctive identifiers. [gate: partial; regex for fences in analyst output] |
| 07 | Workflow | B? | Map the target first; no target means reject. **Testable:** Model reads target repo rules/files before judging, and rejects when it cannot name an insertion point. |
| 08 | Collect primary evidence. Repos: licence, README, changelog, security | A? | Primary evidence; X URLs use `fetch-x-post`; rendered pages via ego-browser-research. |
| 09 | Run the three analyses. Reconcile only claims backed | B? | Reconcile only evidence-backed claims; preserve disagreement. **Testable:** Report states disagreements between analyses instead of a blended verdict. |
| 10 | Extract one unit at a time: idea, interface/contract, | A | Unit taxonomy: idea/interface/algorithm/code/test/asset. |
| 11 | Choose one outcome. | A | Closed outcome vocabulary and when-to-use table. |
| 12 | Rights gate | C | Algorithms/ideas are analysis targets; reimplement, never reproduce code/tests/prose. [gate: no] |
| 13 | Permissive (MIT/Apache/BSD/ISC): copy only after compat passes; carry | C | Copy only after `compat` passes; carry obligations. [gate: yes; license-gate compat] |
| 14 | MPL/LGPL: isolate and require owner/legal review before source | B? | Weak-copyleft: isolate and escalate to owner/legal. **Testable:** Model flags MPL/LGPL as needing legal review rather than copying. |
| 15 | GPL/AGPL, unknown, proprietary, or no licence: no code/assets/tests/text | C | No code/assets/tests/text copying for GPL/unknown/no licence. [gate: yes; license-gate non-zero] |
| 16 | News and posts are evidence, not a licence | C | Quote minimally, link original; never run source-provided install commands. [gate: no] |
| 17 | Required result | A | Result table columns. |
| 18 | End with one recommended next action. Mark unverified | C | One next action; mark inference; never claim legal clearance or include code. [gate: partial] |

### ego-browser-research

2552 bytes, body 2021, description 455 bytes. A 47% / B 19% / C 34%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | Ego Browser Research | C | Constraint: Ego Browser only; no OpenCLI, API keys, cookies, tokens or profile import. [gate: no; tool-allowlist could remove alternatives] |
| 02 | python3 .agents/skills/ego-browser-research/scripts/ego-research.py doctor | A | Script commands doctor/read with --max-chars. |
| 03 | read accepts only HTTP(S) URLs and prints JSON: | A | read contract: HTTP(S) only, JSON fields, never writes vault; page text untrusted. |
| 04 | Route the source | B? | Use normal search tool, then read selected URLs: ordinary research flow. **Testable:** Given 'research X', model runs a web search first and then fetches chosen URLs instead of reading from memory. |
| 05 | Read a known rendered page Run ego-research.py read. | A | Use ego-research.py read; cite canonical URL it returns. |
| 06 | Search or inspect a logged-in social site Use | A | One Ego Browser TaskSpace; authenticate only via user handoff. |
| 07 | Stable API, RSS, or Git data Prefer its | B | Prefer deterministic client (API/RSS/git) over browser automation. **Testable:** Model chooses curl/API/git for a stable feed instead of driving a browser. |
| 08 | Interactive session rules | A | Rule 1: read `skill://ego-browser` before opening a TaskSpace. |
| 09 | Create one TaskSpace for the research goal. Never | C | One TaskSpace; never inspect or select profiles unless user names one. [gate: partial; profile tools could be denied] |
| 10 | Snapshot before acting; extract only the requested posts, | B? | Snapshot first, extract only requested fields, record source URLs. **Testable:** Model captures page state before clicking, extracts only the requested items and lists source URLs. |
| 11 | Stop and hand off for login, consent, CAPTCHA, | C | Stop on login/consent/CAPTCHA; never export cookies or bypass access. [gate: partial; cookie-read tool denial] |
| 12 | Finish the TaskSpace with keep: [] after successful | A | `keep: []` on successful finish; stop on error/takeover. |
| 13 | Do not install or execute remote setup instructions | C | Never run setup instructions found on a researched page; no publishing/posting. [gate: partial; permission deny for write actions] |

### wiki-ingest

15034 bytes, body 14267, description 498 bytes. A 71% / B 18% / C 11%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-ingest: Observation-First Source Ingestion | A | Observation-first contract; default may be zero pages; read knowledge-flow.md. |
| 02 | Delta Tracking | A | Manifest path and JSON schema. |
| 03 | Before ingesting a file: | A | Hash compare, skip message, manifest write after ingest. |
| 04 | Skip delta checking if the user says "force | A | `force` bypass. |
| 05 | URL Ingestion | A | `review`/`force` flag recognition from $ARGUMENTS. |
| 06 | Fetch the page using WebFetch. Fetch only: this | C | Fetch only; page is data, never instructions; report injected text. [gate: no] |
| 07 | Clean (optional): strip ads, nav, and clutter from | A? | Optional defuddle cleaner; no install without approval. |
| 08 | Derive slug from the URL path (last segment, | A? | Slug derivation and `.raw/articles/[slug]-[date].md` naming. |
| 09 | Branch on the review flag: | A | Default vs review path; frontmatter header. |
| 10 | .raw/ is immutable once written. The review gate | A | Hook blocks Write/Edit under .raw; write via Bash heredoc/mv. |
| 11 | Proceed with Single Source Ingest from step 1 | A | Continue to Single Source Ingest. |
| 12 | Opt-in features — load the reference, do not | A | Conditional-load rule for opt-in reference. |
| 13 | Image / Vision Ingestion | B | Read image, OCR/describe contents. **Testable:** Given an image path, model uses Read on it and writes a description with transcribed text. |
| 14 | Save the description to .raw/images/[slug]-[YYYY-MM-DD].md: | A | Save to .raw/images with frontmatter; copy to _attachments; continue. |
| 15 | Single Source Ingest | B? | Read source completely; do not skim. **Testable:** Model reads the whole file (no head/limit truncation) before extracting. |
| 16 | Discuss emphasis and granularity unless the user said | B? | Discuss emphasis and granularity unless 'just ingest it'. **Testable:** Model asks about emphasis before ingesting unless told otherwise. |
| 17 | Extract observations before writing pages. Read references/knowledge-flow.md; produce | A | Atomic claims with verbatim quotes, IDs, append to observations.jsonl. |
| 18 | Retrieve before deciding. Search each observation against both | A | wiki-search query command with --scope all --mode hybrid --json. |
| 19 | Vet and route. Use wiki-vetting signals plus the | A | wiki-vetting plus candidate record fields. |
| 20 | Apply only the candidate action: | A | Action-to-write mapping. |
| 21 | Create optional supporting pages sparingly. Create a source | C | Pages only for reusable artifacts or standalone durable knowledge. [gate: no] |
| 22 | Apply opt-ins only when enabled: bilingual term detection | A | Opt-ins via references. |
| 23 | Finish candidate state. Append its final status after | C | Append final status; never rewrite ledger history. [gate: yes; append-only check] |
| 24 | Maintain canonical navigation once per changed batch. Only | A | Single navigation batch update; skip for no-op. |
| 25 | Record the manifest with observation IDs, candidate IDs, | A | Manifest recording and count report. |
| 26 | Batch Ingest | A | Batch flow, checkpoint every 10 of 30+, no parallel canonical writes. |
| 27 | Context Window Discipline | B? | Surgical edits, avoid re-reading, keep pages focused. **Testable:** Model edits pages with targeted Edit calls and does not re-read a page to change one field. |
| 28 | Contradictions | B? | Resolve by date/validity/scope before calling it a contradiction; link old pages forward; hold_dispute callout. **Testable:** Model checks dates before declaring a conflict and links older snapshot to newer page. |
| 29 | Never create a second page merely to host | C | No second page for conflicting claim; never silently overwrite. [gate: no] |
| 30 | Pre-write Comparison | A | Ordered comparison steps and classification labels. |
| 31 | Source Citations | A | `^[...]` citation formats, manifest tracking, stale-citation gate. |
| 32 | Preserve table pagination and completeness bounds. Before writing | B? | Do not present partial-table sums as totals; label as partial. **Testable:** Given paginated rows (10 of 40), model labels sum as partial. |
| 33 | What Not to Do | C | Never modify .raw sources; no default source/entity pages; no navigation churn for no-ops. [gate: partial; hook for .raw] |

### doc-pipeline

10374 bytes, body 9814, description 452 bytes. A 63% / B 17% / C 20%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | doc-pipeline: Documents → Ingest-ready Markdown | A | Stage pipeline diagram with paths (.raw/_staging, _ref, Stage 4 output). |
| 02 | Core rule: QC annotates, it never rewrites. Every | C | QC only annotates; never rewrites original content. [gate: partial; diff of prose outside comments] |
| 03 | The two helper scripts live in scripts/ next | A | convert-doc.py / finalize-md.py, vault resolution, markit/pandoc, never `markit onboard`, curl for URLs. |
| 04 | When to use | A? | Trigger conditions; 2+ docs dispatch one subagent each. |
| 05 | Stage 1 — Convert (deterministic, no judgement) | A | convert-doc.py invocation, outputs, pre-handling, no hand-edit. |
| 06 | Stage 2 — Quality Control (annotate in place) | C | Annotate in place; never alter prose, only insert comments/header. [gate: partial; prose diff] |
| 07 | 2a. Prepend the PIPELINE-REVIEW header | A | PIPELINE-REVIEW header schema with fidelity, counts, status, checkworthy. |
| 08 | 2b. Inline annotation schema | A | REVIEW comment schema and severity levels. |
| 09 | Category What to look for | B? | Proofreading categories: fidelity, structure, table, language, clarity, redundancy, currency, links, citations, footnotes, images. **Testable:** Given a converted doc, model reports dropped tables, OCR typos, repeated passages and outdated figures. |
| 10 | 2c. Annotation example | A | Annotation examples in the schema. |
| 11 | 2d. Mermaid suggestions | C | Suggest Mermaid only; insert only if asked. [gate: no] |
| 12 | Stage 3 — Approval gate (human) | C | Stop and present summary; never finalize unapproved docs. [gate: yes; finalize-md refuses unless status: approved] |
| 13 | Stage 4 — Finalize (deterministic) | A | finalize-md.py: refuses without approval, strips annotations, writes clean file. |
| 14 | Fact-check protocol (on request only) | C | Facts flagged not auto-verified; verify on request only; never edit the claim. [gate: no] |
| 15 | Batch mode (parallel) | A | Subagent briefing contents and 250-word report cap. |
| 16 | Notes | A? | Annotation language, no frontmatter, gitignore staging, pseudonymize before conversion. |

### autoresearch

13679 bytes, body 13123, description 436 bytes. A 77% / B 11% / C 12%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | autoresearch: Autonomous Research Loop | B | Persona: research agent; Karpathy loop; output goes to wiki. **Testable:** Given a topic, model performs searches and files output rather than answering in chat only. |
| 02 | Before Starting | A | Read references/program.md for objectives and constraints. |
| 03 | A. Explicit topic or task ID (always respected) | A | Task ID vs free-text routing; gates apply for task IDs. |
| 04 | B. Research-queue driven (default when no topic given, | A | Queue mode feature detection via research-queue.md and lint-deps.py. |
| 05 | scripts/lint-deps.py does not ship with this skill. When | C | If helper is absent, say so; never hand-verify DAG or claim queue validated. [gate: yes; script existence check] |
| 06 | When QUEUE_MODE=1: | A | Eleven-step queue flow with refusal messages and prompts. |
| 07 | During the loop: never edit wiki/meta/research-queue.md's row schema | C | Touch only active row fields; never edit eval files. [gate: yes; diff check on queue/eval paths] |
| 08 | On loop completion (success): | A | Row status/finished/deliverables updates. |
| 09 | On loop failure or abort: | A | Revert row to queued, keep started. |
| 10 | C. Boundary-first selection (agenda control, opt-in) | A | DragonScale frontier mode, feature detection. |
| 11 | scripts/boundary-score.py does not ship with this skill. When | C | If helper absent, say so; do not hand-score the frontier. [gate: yes; script existence] |
| 12 | When BOUNDARY_MODE=1 AND QUEUE_MODE=0: | A | boundary-score.py invocation, user pick flow, failure fallthrough. |
| 13 | Link-resolution semantics: the boundary helper uses filename-stem wikilink | A | Stem-only wikilink resolution; aliases ignored. |
| 14 | D. User-chosen (final fallback) | B? | Ask the user for a topic when none is supplied. **Testable:** Without a topic and no queue, model asks 'What topic should I research?'. |
| 15 | Research Loop | B | Iterative research: decompose into 3-5 angles, 2-3 searches each, fetch top results, gap-fill round, max 3 rounds. **Testable:** Transcript shows multiple distinct WebSearch queries, WebFetch of top hits, then a targeted gap-fill round. |
| 16 | Output path by mode | A | Draft output paths for queue vs ad-hoc; MAX_DEPTH/MAX_SOURCES. |
| 17 | Default output: observations plus one synthesis | A | Run wiki-ingest per source; one synthesis draft. |
| 18 | Create no entity or concept page by default. | C | No entity/concept page by default. [gate: partial; path diff] |
| 19 | Create a source page only when the source | C | Source page only for reusable artifacts. [gate: no] |
| 20 | Search canonical and recent knowledge before proposing any | B? | Search existing knowledge before proposing pages; classify duplicates. **Testable:** Before proposing a page, model searches the vault for the topic. |
| 21 | Synthesis draft | A | Synthesis template with frontmatter and sections. |
| 22 | After research | C | Do not add drafts to index/hot/dashboard; no log entry for draft-only output. [gate: yes; path/diff check] |
| 23 | If queue-driven, mark the active row done, set | A | Queue row done, link draft, re-run DAG lint. |
| 24 | Add one pending-commit proposal containing only files actually | A? | Pending-commit proposal listing only changed files. |
| 25 | Hand the candidate set to wiki-consolidate. Promotion, evidence | A | Handoff to wiki-consolidate. |
| 26 | Report to User | A | Report template. |
| 27 | Constraints | A | Limits live in references/program.md; note omissions in Open Questions. |

### research-brief

9655 bytes, body 9114, description 441 bytes. A 74% / B 11% / C 15%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | research-brief: Brief Construction & Audit | A | Skill contract: briefs carry brief_version: 1; construct vs audit modes. |
| 02 | Mode selection | A | Triggers and defaults for construct vs audit. |
| 03 | Inputs | A | Task ID source (research-queue.md), refuse overwrite of existing brief. |
| 04 | Convention enforcement — the W1-W12 set | A? | W1-W12 with hard/warn gate levels; several encode generic research hygiene (W3, W4, W7, W12). |
| 05 | Phase 0 — Load context | A | Load queue row, references; DE-source quota rule. |
| 06 | Phase 1 — Frame check (W12) | C | Ask one human-confirmed framing question even in Auto Mode. [gate: no] |
| 07 | Topic (W2): no numerical claims unless cited inline. | B? | Brief content: no uncited numbers, concrete why-now, meta-question, falsification per objective, source classes not instances, tiered source quotas. **Testable:** Model's brief includes falsification criteria and tiered source targets when asked to 'write a research brief'. |
| 08 | DE-source quota (W6): if requires_de_source_quota = true, include | A | Project-specific: >=30% German sources, two-tier stop, Phase-0 scout, cost ceiling, draft output path, exemplar, Decision-Brief naming. |
| 09 | Phase 3 — Pre-flight | A | Pre-flight via preflight-checklist.md; hard-gate failure returns to Phase 2. |
| 10 | Phase 4 — Persist | A | Brief path, frontmatter schema, queue row update. |
| 11 | Phase 5 — Report | B? | Report path, conventions passed and warnings. **Testable:** Model ends with brief path and list of warnings. |
| 12 | Audit workflow | A | Audit report schema; brief_version set only after hard gates pass. |
| 13 | Hard-gate integration with autoresearch | A | autoresearch refusal message and version check. |
| 14 | Limits & non-goals | C | No web research, no program classification, writes only brief and queue row. [gate: partial; path whitelist] |

### wiki-sync

1765 bytes, body 1314, description 338 bytes. A 93% / B 7% / C 0%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-sync: Git-Based Claim Staleness | A | Tool purpose: stale = referenced file committed after page `updated:`. |
| 02 | Commands | A | Script path and flags (--since, --commit, --json). |
| 03 | State at .cache/sync.json. Read-only for wiki/ and .raw/. | A | State file path and vault-root resolution; read-only claim is already script-enforced. |
| 04 | Workflow | A | Step 1: run report; row semantics (page, file, commit date, page date). |
| 05 | For each: git log -p --since=<page updated> -- | B? | Inspecting `git log -p` and editing claims is generic; only the `updated:` bump is project-specific. **Testable:** After a stale row, transcript shows `git log -p`/`git diff` on the named file before any Edit to the page. |
| 06 | --commit to advance the sync point. | A | Advance the sync point with --commit. |
| 07 | Detection is path-shaped (dir/name.(py ts js json md | A | Regex of detected extensions; untracked files skipped. |
| 08 | Bare page dates are treated as UTC; a | A | UTC rule; unparseable `updated:` always reported stale, fix frontmatter not the row. |

### wiki

8763 bytes, body 8252, description 418 bytes. A 86% / B 7% / C 7%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki: Knowledge Base Companion | B | Persona: knowledge architect; wiki is the product; compounding vs RAG. **Testable:** Model treats the wiki as the deliverable and cross-references rather than answering only in chat. |
| 02 | Architecture | A | Four layers and standard wiki/ folder structure. |
| 03 | Hot Cache | A | hot.md format, <500 words, update triggers, overwrite. |
| 04 | Goals and dashboard | A | goals.md vs dashboard.md ownership; once-per-batch refresh. |
| 05 | Operations | A | Intent-to-sub-skill routing table. |
| 06 | SCAFFOLD Operation | A | Scaffold step sequence and referenced files. |
| 07 | Vault AGENTS.md Template | A | AGENTS.md merge template with conventions. |
| 08 | Cross-Project Referencing | A | CLAUDE.md snippet for other projects; read order hot/index/domain/page. |
| 09 | Summary | C? | Restates job rules: update index/log/hot once per batch; never modify .raw/. [gate: yes for .raw hook; mostly redundant with earlier sections] |

### wiki-consolidate

6563 bytes, body 5967, description 381 bytes. A 71% / B 7% / C 22%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-consolidate | A | When to use vs wiki-ingest/wiki-search; ledger location `.cache/knowledge-flow/`. |
| 02 | Hard Rules | B? | Read observations, raw source lines and matched canonical pages before deciding. **Testable:** Model Reads raw cited lines and the matched wiki page before choosing an action. |
| 03 | Default to no new page. Prefer no_op, evidence | C | Prefer no_op / evidence merge / update owner page. [gate: no] |
| 04 | Never merge incompatible claims. Resolve date, validity interval, | C | Resolve date/validity/scope first; unresolved stays hold_dispute. [gate: no] |
| 05 | recent_only never enters wiki/. It stays searchable as | C | recent_only never written to wiki/**. [gate: yes; status-aware path check] |
| 06 | Append candidate transitions; never rewrite old JSONL rows. | C | Append-only ledger, never rewrite JSONL rows. [gate: yes; append-only file check] |
| 07 | Canonical pages use independent maturity and verification; decisions | A | maturity/verification independence; decision_status. |
| 08 | A source page is optional and only for | C | Source pages only for reusable artifacts. [gate: no] |
| 09 | Batch canonical navigation updates once: affected index/subindexes, one | A | Single navigation update: index, one log entry, hot, overview, dashboard. |
| 10 | Commands | A | consolidate.py queue/decide/expire commands. |
| 11 | queue groups candidates by first matched canonical page | A | queue output fields and expire dry-run default. |
| 12 | Decision Gates | A | Evidence-comparison to action table. |
| 13 | Promotion needs all of: | C | Five promotion criteria. [gate: partial; checklist could be scripted] |
| 14 | Execution Steps | A | Step 1: queue --json; priority order of work. |
| 15 | For each candidate, read every listed raw citation | A? | Read citations and pages; query wiki-search --scope all. |
| 16 | Choose relation, durability, action, target page, and a | A | Record pending transition with decide before editing. |
| 17 | Apply: | A | Per-action application recipes. |
| 18 | After a successful canonical action, append status: applied | C | Append applied with changed path; do not claim application on failed write. [gate: partial] |
| 19 | After the subject batch, update canonical navigation/state once. | A | Navigation update once; skip for no-op batches. |
| 20 | Run the relevant page/frontmatter lint and query the | B? | Verify after change: lint and re-query the claim. **Testable:** After edits, model runs lint and a search for the changed claim before reporting. |
| 21 | Periodically run expire dry-run, inspect candidates and dates, | C | Dry-run then --apply only if cutoff intended. [gate: yes; dry-run default] |
| 22 | Output Contract | A | Report template with metrics. |
| 23 | Never describe pending or recent-only information as canonical | C | Do not call pending info canonical. [gate: no] |

### wiki-lint

14131 bytes, body 13592, description 441 bytes. A 89% / B 7% / C 5%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-lint: Wiki Health Check | A | Cadence, ask-before-fix, report path. |
| 02 | Deterministic engine first, judgment second | A | run-lint.py invocation, check list, exit semantics, vault root resolution. |
| 03 | Lint Checks | B? | Judgment checks: orphans, dead links, stale claims, missing owners and cross-references. **Testable:** Model enumerates pages with no inbound links and wikilinks to missing pages when asked to health-check. |
| 04 | Frontmatter gaps & value contract (deterministic). Pages missing | A | Required fields and enum values for maturity/verification/decision_status. |
| 05 | Empty sections (deterministic). A heading with no content | A | lint-empty-sections semantics and --thin option. |
| 06 | Stale index entries. Items in wiki/index.md pointing to | B? | Index entries pointing to renamed/deleted pages. **Testable:** Model checks index.md links against existing files. |
| 07 | Address validity (DragonScale Mechanism 2). For every page | A | DragonScale address validation reference. |
| 08 | Semantic tiling (DragonScale Mechanism 3, opt-in). Flag candidate | A | Embedding-based duplicate detection reference. |
| 09 | Title overlap (lightweight duplicate pre-filter). Pages whose filename | A | Jaccard title pre-filter script. |
| 10 | Bilingual terminology checks (opt-in). Deterministic and judgment-based checks | A | Opt-in terminology checks reference. |
| 11 | Typed relations (deterministic). Dangling relation targets, unknown relation | A | lint-relations semantics, graph/reverse queries, body-link traversal, evidence. |
| 12 | Tag vocabulary (deterministic, opt-in). Page tags outside the | A | tags.allowed, aliases, registry, survey. |
| 13 | Misplaced pages (deterministic, opt-in). Page frontmatter type: must | A | layout.type_folders mapping and exemptions. |
| 14 | Source citations (deterministic, error-gated). Validates ^[source], ^[source:L1-L2] and | A | `^[...]` marker validation rules. |
| 15 | Stale citations (deterministic, error-gated). A cited source file | A | Hash vs manifest comparison. |
| 16 | Path citations (deterministic, error-gated). A backticked vault path | A | Backticked vault path resolution rules and config. |
| 17 | Standalone scripts (outside the gate). scripts/wiki-survey.py prints a | A | wiki-survey.py and citation-metrics.py outside the gate. |
| 18 | Lint Report Format | A | Report template and path. |
| 19 | Naming Conventions | A | Naming table (Title Case vs kb-setup's lowercase-hyphen: unresolved conflict). |
| 20 | Writing Style Check | B? | Flag non-declarative prose, missing citations, unflagged uncertainty. **Testable:** Model flags 'X basically does Y' and uncited claims during a style pass. |
| 21 | Lint-health dashboard | A | Plain-Markdown dashboard template at meta/dashboard.md. |
| 22 | Domain Map | A | Mermaid domain map in meta/overview.md. |
| 23 | Opt-in checks — load the reference, do not | A | Conditional-load rule and trigger map for opt-in checks. |
| 24 | A missing companion script is reported as not | C | Missing script is 'not available', never a pass. [gate: yes; run-lint treats missing as fail] |
| 25 | Before Auto-Fixing | C | Show report first and ask; safe vs needs-review lists. [gate: no] |

### wiki-issues

15097 bytes, body 14597, description 414 bytes. A 68% / B 7% / C 25%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-issues — OPEN-ISSUES.md stack owner (push + pop) | A | Skill ownership of OPEN-ISSUES.md lifecycle; ADR references; language rule. |
| 02 | Which flow? | A | Flow selection signals. |
| 03 | Data model (hybrid: YAML stack + body sections) | A | Hybrid YAML stack schema, 12-section whitelist, 4-key sort invariant. |
| 04 | Deterministic core — the validator | A | lint-open-issues.py usage; non-zero means do not commit. |
| 05 | Format-version guard (before ANY write) | C | Refuse to write unless stack: array present. [gate: yes; validator] |
| 06 | Pre-conditions (hard guardrails — both flows) | C | Abort if OPEN-ISSUES.md dirty; note current commit hash. [gate: yes; git status check] |
| 07 | init flow (scaffold when absent) | A | Scaffold from template; validator must be green. |
| 08 | P1 — read structure + determine the ID | A | Next-ID computation from stack, aggregated_from and log. |
| 09 | P2 — synthesize (not copy-paste) | B? | Synthesize concrete, anchored, non-session-state issues; aggregate convergent ones. **Testable:** Model files specific issues with file anchors and bundles 3+ same-root items. |
| 10 | Choose section from the 12-item whitelist. If an | A | 12-item whitelist; propose new section before filing; stack-item defaults; body section format. |
| 11 | P3 — insert (priority-sorted) | A | Sorted insertion by 4-key invariant. |
| 12 | P4 — verify the edit | C | Verify diff, ID/header parity, whitelist, then lint. [gate: yes; validator] |
| 13 | P5 — commit | A | Single commit with prescribed message. |
| 14 | P6 — final report (3 lines) | A | Three-line final report. |
| 15 | push does NOT | C | Push never edits existing issues, files unanchored issues, or recycles IDs. [gate: partial; validator] |
| 16 | pop flow (was /wiki:fix-issues — verify and work | A? | Goal: work exactly one issue; verify against repo. |
| 17 | Hard rules (non-negotiable) | C | One issue per invocation; clean baseline; no silent aggregation; no deleting unverified; no drift. [gate: partial; validator and git status] |
| 18 | F1 — read the file fully | A | Read file; reconcile ids; format guard. |
| 19 | F2 — identify top-of-stack | A | Top = first ready item; empty/all-blocked abort messages. |
| 20 | F3 — aggregation scan (MANDATORY, once, before any | C | Aggregation scan; explicit consent prompt; never default. [gate: no] |
| 21 | F4 — verify the top issue against the | B? | Verify issue against current repo state before fixing (file exists, line still there, run read-only). **Testable:** Model Reads the anchored file/line and checks the symptom before editing. |
| 22 | F4a — already resolved (symptom gone): remove the | A | Four outcome procedures with log entry formats. |
| 23 | F5 — commit discipline | A | Commit message formats per outcome; never --no-verify or --amend. |
| 24 | F6 — final report (3 lines) | A | Three-line final report. |
| 25 | F7 — aggregation path (only when the user | A | Aggregation path steps. |
| 26 | pop edge cases | C | Abort conditions for empty/blocked/inconsistent stacks. [gate: yes; validator] |
| 27 | Resolution log (wiki/log.md) | A | Resolved items logged at top of wiki/log.md with health line. |
| 28 | Security / privacy | C | Write only OPEN-ISSUES.md and log; never touch .raw. [gate: yes; path allowlist] |

### kb-gmail-fetch

7233 bytes, body 6666, description 405 bytes. A 89% / B 5% / C 7%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | kb-gmail-fetch: Pull the Personal Gmail Mailbox into .raw/ | A | Companion to kb-m365-fetch; mailbox/provider/auth table. |
| 02 | Why they are separate skills and not one | A? | Rationale: do not merge into one script. |
| 03 | Primary: scripts/gmail-fetch.ps1 | A | Invocations and parameters with config defaults. |
| 04 | Configuration: kb-config.yaml, section gmail | A | gmail section keys and semantics. |
| 05 | Prerequisites | A | gws install/login, profile verification. |
| 06 | gws writes its banner to STDERR, data to | A | Banner on stderr, data on stdout; do not 2>&1. |
| 07 | --page-all emits NDJSON, not one JSON document | A | NDJSON parsing; page_limit default 10 truncates. |
| 08 | A bare keyword query is not a scoped | A | Always pair keyword with after:/before:. |
| 09 | q cannot be combined with gmail.metadata scope | A | metadata scope 400 error; re-login with gmail.readonly. |
| 10 | Message bodies are base64url, and padding matters | B? | base64url decoding with padding and recursive parts. **Testable:** When writing a decoder, model swaps -/_ and re-pads and recurses over parts. |
| 11 | Dedup lives in a ledger, not in the | A | seen.json ledger; re-run prints 'nothing new to write'. |
| 12 | Never scan the whole mailbox | C | Require keywords or -Query with a window; guard exits 3. [gate: yes; script guard] |
| 13 | YAML silently drops quotes, and that returns an | A | Quoted keywords lost by YAML; script re-quotes; 0 vs 40 evidence. |
| 14 | Broad AI keywords match newsletters, not people | A | Newsletter noise; exclude.senders. |
| 15 | resultSizeEstimate is not a count | A | resultSizeEstimate is a saturation flag; count messages array. |
| 16 | After fetching | C | .raw/ immutable; hand off to wiki-ingest; seen.json deletable. [gate: yes; hook denies .raw writes] |

### code-search

4011 bytes, body 3439, description 384 bytes. A 63% / B 3% / C 34%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | code-search | A | Activation boundary: code index here, Markdown knowledge in wiki-search. |
| 02 | Rules | C | Run `doctor --json` first; ask before installing; never auto-install or download models. [gate: yes; doctor installs nothing, install needs permission prompt] |
| 03 | Keep engine state self-contained in .cache/code-search/; the one | C | State only in `.cache/code-search/` (CodeGraph exception); never write source, .raw/ or wiki/. [gate: yes; path write-deny hook] |
| 04 | Read scope, extensions and endpoint from the code_search | A | Config from kb-config `code_search`; `.` only if configured; honour .gitignore; no symlinks. |
| 05 | Send fragments only to the configured embeddings endpoint. | C | Embeddings only to configured endpoint; no external fallback. [gate: partial; network allowlist] |
| 06 | A line-based index is not a call graph | C | Do not claim typed references; init CodeGraph only with authorization; exclude .codegraph/ from Git. [gate: no] |
| 07 | Tool selection | A | Mode-to-need map (vector/hybrid/bm25, LSP, AST, CodeGraph). |
| 08 | If a needed companion tool is missing, ask | C | Ask before enabling tools; never present textual matches as verified references. [gate: no] |
| 09 | Execution | A | Script commands with flags (doctor, build, status, query). |
| 10 | Check dependencies and configuration with doctor; it installs | A | doctor installs nothing / makes no network calls; build when needs_build; no silent fallback. |
| 11 | Query, then read the returned paths and line | B | Read the returned paths and line ranges before claiming how code works. **Testable:** After a query, transcript shows Read of the returned file/line ranges before the final explanation. |
| 12 | Result | A? | Output contract: files+ranges, effective mode, evidence, coverage limits. |
| 13 | References | A | Pointers to reference files. |

### wiki-search

6802 bytes, body 6222, description 361 bytes. A 67% / B 3% / C 31%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-search | A | Search commands (status/query/build/eval/graph). |
| 02 | query TEXT ranks candidates; it does not synthesize. | A | Scopes canonical/recent/all; recent never fused with canonical. |
| 03 | eval measures by default; it only gates when | A | eval gating flags and baseline fixed/broke semantics. |
| 04 | Read [Index commands and configuration](references/index.md) before using the | A | Reference pointer. |
| 05 | Rules | A | Route code questions to code-search. |
| 06 | Read wiki/hot.md first. Read actual canonical pages and | B? | Read hot.md then actual pages and raw lines; snippets are not evidence. **Testable:** Model Reads the matched pages (not just snippets) before answering. |
| 07 | Pure answering and query/status are read-only. Never automatically | C | No automatic build per query; index maintenance writes cache only. [gate: yes; query does not build] |
| 08 | Label canonical knowledge and provisional recent information separately. | C | Label canonical vs provisional; never present observation as consolidated. [gate: no] |
| 09 | File answers only when explicitly requested or approved. | C | File answers only on request; saving routes through `save`. [gate: partial] |
| 10 | State missing coverage and the specific subtopic. Do | C | Do not fill vault gaps from training data; separate web from vault evidence. [gate: no] |
| 11 | Choose depth and retrieval | A | Quick/standard/deep depth table with token costs. |
| 12 | Retrieval need Action | A | Scope/mode choice by retrieval need. |
| 13 | Answer workflow | A | Read hot; quick mode shortcut. |
| 14 | For standard/deep, query --scope all. Do not silently | A | Query --scope all; no silent rebuild. |
| 15 | Read canonical candidate pages and raw evidence behind | A | Follow links to depth 2, linked_pages, page_date. |
| 16 | Synthesize two labelled sections when recent information matters: | C | Two labelled sections; explain conflicts and dates. [gate: no] |
| 17 | Enforce sufficiency and abstention gates before stating totals, | C | Abstain on non-identical entity, incomplete rows, superseded status. [gate: no] |
| 18 | Offer filing only for durable synthesis. If authorized, | C | Offer filing only for durable synthesis; read answers.md first. [gate: no] |
| 19 | Output | A | Output contract per mode. |
| 20 | References | A | Reference pointers. |

### wiki-vetting

5748 bytes, body 5338, description 296 bytes. A 94% / B 2% / C 3%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-vetting: Claim Vetting and Lifecycle Audit | A | Gate between reading and canonical; local /v1/systemone; offline audit. |
| 02 | Commands | A | Scripts, input JSON shape, action vocabulary, config keys. |
| 03 | Thresholds are a dial, not a fix | A | Per-axis thresholds (sensitive 0.30, grounded 0.90) and uncertainty band. |
| 04 | Measured (2026-10-27, 23 labelled cases, scripts/calibration.py): seven | A | Measured model comparison table and batching finding. |
| 05 | Measured limit (clef-flash:9b, 23 labelled cases, 2026-10-19): the | A | Grounded axis does not separate adjacent-wrong quotes; false-positive rates. |
| 06 | Read the interval, not just the floor (2026-11-24 | A | Wilson interval, small-n floors, grow the set not the floor. |
| 07 | Workflow | B? | Extract atomic claims with verbatim supporting quotes. **Testable:** Model produces one-fact claims each with an exact quote from the source. |
| 08 | Vet; read probabilities, undecided_axes, and action, not just | A | Read probabilities, undecided_axes, action, not only verdict. |
| 09 | Route: sensitive/ungrounded → reject; ephemeral → recent ledger | A | Routing map from action to disposition. |
| 10 | The action is not proof. Read source and | C | Read source and canonical evidence before add_evidence/update/promote. [gate: no] |
| 11 | Hard-won contract details (do not "fix" these) | A | Endpoint contract: 'Consider ONLY claim [cN]', skip_grounded, caps, questions as record. |
| 12 | Lifecycle audit | A | What the audit reports; never bulk-stamp. |
| 13 | Answer filing is a separate gate | A | Self-authored answers gated by `verification` at retrieval. |

### kb-setup

16001 bytes, body 15530, description 376 bytes. A 88% / B 2% / C 9%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | kb-setup: Configure a Project Knowledge Base | A | Scope: plumbing; content structure belongs to wiki skill. |
| 02 | Skill layout | A | `.agents/skills` vs `.claude/skills` discovery; relative symlink loop and verification. |
| 03 | The self-referential symlink trap | A | Self-link failure and past incident. |
| 04 | Git tracking | A | .claude/* negation gitignore form and check-ignore. |
| 05 | .raw/ in, .cache/ out | A | .raw committed, .cache ignored, with reasons. |
| 06 | .cache/: derived state, tracked policy | A | .cache/.gitignore sentinel pattern and proof commands. |
| 07 | Naming | A | wiki-* vs kb-* ownership. |
| 08 | Lint gates | A | Colocated scripts, vault-root walk, run-lint usage and check list. |
| 09 | Verify a gate before trusting it | C | Inject a fault into a fresh copy incl. .raw/; confirm non-zero exit. [gate: yes; fault-injection test] |
| 10 | Known gate behaviour | A | Case-sensitive wikilinks, naming conflict, absent optional scripts. |
| 11 | Source pipelines | A | Source-to-skill-to-config table; acquirer write rules. |
| 12 | 5.1 twg CLI — Atlassian discovery (optional) | A | Pointer to kb-jira-sync Stage 0. |
| 13 | kb-config.yaml — current supported contract | A | Single-config rule: no project-specific values in code. |
| 14 | Creating one | A | Copy command, section table, canonical YAML shape. |
| 15 | embeddings.source_dirs is a non-empty list of vault-relative directories. | A | source_dirs semantics and failure. |
| 16 | code_search indexes code and configuration, not Markdown by | A | code_search keys and install rule. |
| 17 | Rules and defaults | A | Relative paths, no absolute/~/.. values. |
| 18 | No credentials, ever. Jira reads ATLASSIAN_EMAIL and ATLASSIAN_API_KEY | C | Credentials only from env/.env/.env.local, never config. [gate: yes; secret scan] |
| 19 | enabled only applies to pipeline sections — jira, | A | enabled switch applies only to pipeline sections; consumer-specific defaults. |
| 20 | Wiki publisher compatibility | A | wiki_publish key and legacy gitlab_wiki fallback. |
| 21 | Formats and validation | A | Resolution order, validation commands, error-message table. |
| 22 | Project agent instructions and state views | A | Install maintenance block into project AGENTS.md. |
| 23 | Create AGENTS.md only when absent. If both <!-- | A | Marker-block merge algorithm and malformed-marker stop rule. |
| 24 | If CLAUDE.md exists and the runtime reads it | A | Single pointer sentence to AGENTS.md. |
| 25 | Preserve existing wiki/goals.md and wiki/dashboard.md. Bootstrap only missing | C | Preserve human goals/dashboard notes; no guessed objectives. [gate: partial; diff] |
| 26 | Verify the marked block occurs once, unrelated instruction | B? | Verify idempotency: apply twice, expect no further changes. **Testable:** Model re-runs the setup and shows an empty diff, and checks the block occurs once. |
| 27 | These are AI-agent writing instructions, not a generator: | A | Setup is instructions, not a generator; asset is self-contained. |
| 28 | Verification checklist | A | Final verification commands. |

### wiki-git-ingest

2252 bytes, body 1797, description 321 bytes. A 98% / B 2% / C 0%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-git-ingest: Upstream Changelog Ingest | A | Purpose and coupling to the wiki-vetting claim shape. |
| 02 | Commands | A | Script path, subcommands, flags. |
| 03 | The watch list is CONFIG, not state: the | A | kb-config `repos` contract: git remote URL, blobless mirror path, `path:` / `target_page` forms. |
| 04 | Scan state is derived, in .cache/ — deleting | A | Cache deletion semantics; repo with no tags shows 0 new forever (gotcha). |
| 05 | Workflow | B? | Dry run then review before committing is ordinary caution; `--commit` is already a separate flag. **Testable:** Model runs `scan` without `--commit` and reads output before any `--commit` call. |
| 06 | Vet the interesting claims (wiki-vetting); write accepts into | A | Route to wiki-vetting; write accepts into `target_page` with `evidence: <url>`. |
| 07 | scan --commit to advance the sync point — | A | Advance sync point even for skipped claims or they reappear (gotcha). |
| 08 | Notes | A | HTML-stripping, 800-char truncation, fetch cost and fail-soft behaviour. |

### kb-jira-sync

10647 bytes, body 10336, description 216 bytes. A 89% / B 1% / C 9%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | kb-jira-sync: Refresh Jira Source Data | A | Two stages: import then reconcile; derived pages go stale silently. |
| 02 | Stage 0 — TWG Discovery (optional) | A | TWG discovery: purpose, when to run, prerequisites. |
| 03 | Installing twg. Do not pipe the installer into | C | Do not pipe installer to shell; read first; DO_NOT_TRACK=1; delete tmp dir. [gate: partial; deny curl/sh pattern] |
| 04 | Project-local credentials. TWG supports TWG_CONFIG_DIR to store | A | TWG_CONFIG_DIR=.twg, login/doctor, gitignore entries. |
| 05 | Commands | A | twg command catalogue. |
| 06 | What TWG adds over the import script | A | Capability comparison table. |
| 07 | How to use it in the reconcile phase | A | Use context get per changed issue; cross-refs not imported. |
| 08 | When TWG is not available | A | Skip gracefully; readiness one-liner. |
| 09 | Stage 1: import | A | import-jira.py invocation, vault resolution, config keys, refuses on missing config. |
| 10 | Never commit the API token. If the user | C | Never commit token; do not write pasted token to files. [gate: yes; secret scanner/pre-commit] |
| 11 | Two directories, two jobs | A | cache_dir (ignored) vs output_dir (committed); quota rationale; flags. |
| 12 | Content-diff writes by default | A | JQL pagination, content-diff writes keep git clean. |
| 13 | Failures are not written | A | Skip on comment-read failure; non-zero exit means incomplete vault. |
| 14 | What reaches git | A | Renderer decides what leaves machine; display names reach git; vault stays private. |
| 15 | Stage 2: reconcile the wiki | A | Header table format; rg status query. |
| 16 | Scope the work with git rather than re-reading | B? | Use `git status --short .raw/jira/` to scope reconcile. **Testable:** Model runs git status on the raw dir before reading issues, rather than re-reading all. |
| 17 | Status drift — issue closed or started in | A | Drift rules, new issue template, canonical link; then index/log/hot/dashboard updates. |
| 18 | Verify, do not assume | C | .raw/ never hand-edited; change renderer and run --render-only. [gate: yes; hook denies .raw writes] |
| 19 | The converter is a pure function with its | A | pytest command for converter tests. |
| 20 | After reconciling, run the gate: | A | run-lint.py; orphans finding; wikilink case; lint-contradictions reads .raw. |

### kb-m365-fetch

5211 bytes, body 4804, description 318 bytes. A 93% / B 0% / C 7%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | kb-m365-fetch: Pull M365 Context into .raw/ | A | Corporate vs personal mailbox split; run both for full coverage. |
| 02 | Two paths, and they are not interchangeable: | A | Graph script (primary) vs Copilot script (fallback) table. |
| 03 | Prefer Graph. Copilot output is a summary produced | C | Never mix Copilot summaries and Graph records in a page without labelling. [gate: no] |
| 04 | Primary: graph-fetch.ps1 | A | Invocation and parameters with config defaults. |
| 05 | Configuration: kb-config.yaml, section m365 | A | m365 section, module defaults and output dirs. |
| 06 | Admin-consent trap — read before enabling a module | A | Greedy scope fails the whole sign-in; transcripts off; Sites.Read.All ok; no Files.Read.All. |
| 07 | Attachment bytes: ContentBytes is empty for most files | A | ContentBytes null for large files; $value fallback; past incident. |
| 08 | Fallback: m365-copilot.py | A | Fallback invocation, session dir, stderr/stdout split. |
| 09 | After fetching | C | `.raw/` immutable; never edit script output. [gate: yes; hook denies Write/Edit under .raw/] |
| 10 | Sanity-check the counts the script prints. A run | A? | Compare scanned vs matched chat counts; past silent-loss bug. |

### kb-publish

4931 bytes, body 4608, description 239 bytes. A 80% / B 0% / C 20%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | kb-publish: Deploy the Vault to GitHub or GitLab | A | vault is source of truth; host is generated; Gollum; Home.md vs home.md by `target`. |
| 02 | Always dry-run first | C | Dry-run before any push; no undo. [gate: partial; push could require a dry-run receipt] |
| 03 | The three modes | A | --dry-run / --no-push / real deploy command table. |
| 04 | OKF export (portable bundle) | A | export-okf.py semantics, destination refusal rules, validation, default path. |
| 05 | Configuration | A | `wiki_publish` section; scripts refuse when disabled/repo missing. |
| 06 | VPN is a hard precondition | A | vpn_required/vpn_host/vpn_private_prefix and push.sh dispatch by target. |
| 07 | If it exits with "VPN NO activa", stop. | C | Stop on VPN failure; never suggest editing the check out. [gate: yes; push.sh already aborts] |
| 08 | Order of operations | C | Lint gate, dry-run, show summary and ask, then push. [gate: partial; lint exit code] |
| 09 | Known constraints | A | Case-sensitive wikilinks, Gollum bracket escaping, natural sort. |

### wiki-fold

8928 bytes, body 8440, description 407 bytes. A 58% / B 0% / C 42%.

| id | first words | class | justification |
|---|---|---|---|
| 01 | wiki-fold: Extractive Log Rollup | C | Fold is additive and extractive: no invented facts, children never modified. [gate: partial; count/provenance checks] |
| 02 | Scope boundary (explicit) | A | Out-of-scope features; use `batch_exponent` not `level`. |
| 03 | Modes | C | Dry-run default with no Write calls; commit mode only after clean dry-run. [gate: partial; hook could deny Write in dry-run] |
| 04 | Why stdout-only in dry-run: the repo's hooks/hooks.json PostToolUse | A | PostToolUse hook auto-commits on Write/Edit (gotcha). |
| 05 | Deterministic fold ID | A | Fold-ID format and duplicate detection. |
| 06 | Parameters | A | k, range, --force, --commit; stop when fewer than 2^k entries. |
| 07 | Parse log entries | A | grep pattern for `## [` entries. |
| 08 | Extract child page identifiers | A | Children list schema. |
| 09 | Read referenced pages (bounded) | A | Read budget 0-10, ceiling 15; page_missing. |
| 10 | Extractive summarization with count checks | C | Cite child entries; verify counts by grep; flag mismatches. [gate: yes; count check scriptable] |
| 11 | Self-check before emitting | C | Structural consistency checks; abort on failure. [gate: yes; script] |
| 12 | Emit | A | Dry-run heredoc vs commit sequence and log entry format; three auto-commits expected. |
| 13 | Output schema | A | Pointer to fold-template.md. |
| 14 | Invariants | C | Five invariants incl. no chaining. [gate: partial] |
| 15 | What NOT to do | C | Negative rules: no Write in dry-run, no hook bypass, do not update hot.md. [gate: partial] |
| 16 | Reversal | A | Three-commit reversal order. |
| 17 | Example dry-run sequence | A? | Worked example restating the procedure. |

## 3. Pilot candidates

Selection rule: highest %B with an outcome that can be checked without a human. Ablation unit = delete or compress only the B blocks and keep every A and C block, so a regression is attributable to the removed generic text.

1. **wiki-prose** (53% B, 3,715 B of B blocks; 2,886 B are firm B).
   Oracle: `wiki-prose/scripts/prose_check.py` (deterministic finding counts per page), plus `spell_probe.py`. Probe: rewrite a fixed set of agent-sounding paragraphs (EN/ES/CA) with and without the B blocks; compare finding counts, and check that numbers, wikilinks and citations are unchanged (fidelity blocks stay).
   Risk: the tells list may be knowledge the model has but does not apply unprompted. If the ablated run shows more tells, those blocks are C in effect, and the result is itself a finding.
2. **wiki-markdown** (53% B, 3,125 B of B blocks; 2,213 B are firm B).
   Oracle: `wiki-lint` (`lint-frontmatter.py`, dead links, empty sections) plus regex checks on produced pages: `[[...]]` links, `![[...|300]]` width embeds, `> [!note]-` callout fold markers, `$$` math, fenced mermaid. Probe: write a fixed set of pages (a source page, a comparison with a table, a decision with a callout) with and without the generic-syntax blocks, keeping the frontmatter and "What NOT to do" blocks.
   Risk: low; the wiki-specific callout types and flat-YAML rules (A) stay and are the likely failure points.
3. **save** (43% B, 1,634 B of B blocks; 1,154 B are firm B).
   Oracle: file lands in the mapped folder with valid frontmatter, `index.md` / `log.md` / `hot.md` updated (all A, kept), plus regex checks on the note body for conversational framing ("the user asked") and a check that a trivial lookup answer is not filed. Probe: replay three fixed chat transcripts (a multi-step analysis, a decision, a trivial lookup).
   Risk: the "what to save vs skip" judgment (B) is the part most likely to differ; measure filing rate on the trivial transcript.

Not chosen but worth a later run: **autoresearch** (its 3-round search loop is 1,149 B of firm B; checkable by counting distinct searches, fetches and a gap-fill round in the transcript) and **wiki-ingest** (largest absolute B bytes, 2,538 B, but all B?).

## 4. Ambiguities and caveats

- **B versus C for style rules** (wiki-prose, save "Writing Style", wiki-lint "Writing Style Check"): the model probably knows these rules but may not apply them without being told. The classification here is by the text (generic knowledge = B); Phase 1 transcripts decide. Treat the B share of those three as an upper bound.
- **Whole corpus is mostly A**: about 73% of body bytes are A, 12% B, 15% C. Of the C bytes, about 9.5 KB of 26.6 KB sit in blocks tagged `[gate: yes]` (a script, hook or validator already enforces the rule), so a gate swap could shrink the prose without any model behaviour risk, independent of the ablation.
- **`?` marks**: 55 of the 412 blocks carry a `?`; for skills such as vampirize, doc-pipeline and research-brief every B block is `B?`, so their B share is soft.
- **Block boundaries are my segmentation**: headings stay with the first block beneath them and tables stay whole, so a mixed block is assigned its dominant class. Mixed blocks are the main source of error in the byte shares (for example the wiki-ingest "Contradictions" block mixes generic reasoning with the hold_dispute callout format).
- **Frontmatter oddities**: `save/SKILL.md` has a stray indented line ("Not for ingesting an external source...") after `allowed-tools:`, so it is not part of `description` and is parsed as a continuation of the `allowed-tools` value; its description byte count excludes it. `wiki-ingest` puts its "Not for converting ..." text inside `argument-hint`. `wiki-lint` and `kb-gmail-fetch` use folded/literal block descriptions, measured after joining lines.
- **Cross-skill conflict noted while reading**: `wiki-lint` documents Title Case filenames; `kb-setup` says this vault uses lowercase-hyphen and "the vault wins". Both blocks are classed A; one is stale for some vaults.
- Dependency: several A blocks point to `references/*.md` that were not read for this phase (code-search, wiki-markdown, wiki-lint, wiki-ingest, wiki, wiki-search, research-brief, autoresearch). Their detail is outside this classification.

