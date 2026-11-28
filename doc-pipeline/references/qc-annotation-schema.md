# QC annotation schema (Stage 2)

### 2a. Prepend the PIPELINE-REVIEW header

Insert at the very top of the staging file (HTML comment → invisible in rendered markdown):

```html
<!-- PIPELINE-REVIEW
source: <relative path to original>
converter: markit <version>[ + <pre-handling, e.g. textutil .doc→.docx>]
reference: pandoc <version> | original-read (PDF/deck)
fidelity: <0.00–1.00> — <one-line justification>
counts: src≈<words> / md=<words>
status: pending-approval        # change to "approved" to unlock finalize
flags: <tally, e.g. 2×fidelity:high, 3×redundancy, 1×table, 2×fact?, 1×mermaid?>
checkworthy:                    # facts a web check could verify — see Fact-check
  - "<verbatim claim>" — <why it's checkworthy>
ingest-hints: <e.g. promote **bold** section titles to ##; PAGE footer removed>
-->
```

`fidelity` judges how completely the MD carries the original's information
(1.00 = nothing lost/distorted). Justify it from the diff/original.

### 2b. Inline annotation schema

Place each comment **immediately above or beside** the spot it refers to:

```html
<!-- REVIEW[<category>|<severity>]: <concise note, in the vault's content language> -->
```

- **severity**: `high` (blocks faithful ingest) · `med` · `low` · `info`
- **categories** (scan for every one):

| Category     | What to look for                                                            |
|--------------|-----------------------------------------------------------------------------|
| `fidelity`   | Missing/garbled/duplicated content vs. original or reference; cut-off text. |
| `structure`  | Heading hierarchy lost — e.g. `**Bold**`-only lines that should be `##`.     |
| `table`      | Tables rendered as prose/tabs; columns merged; should be a Markdown table.  |
| `language`   | Spelling, grammar, OCR typos, broken umlauts/diacritics.                     |
| `clarity`    | Convoluted sentences, undefined jargon, ambiguous phrasing.                  |
| `redundancy` | Content repeats an earlier passage. **Flag only — do not delete.**          |
| `verbosity`  | Unnecessarily long-winded explanation. **Flag only — do not tighten.**      |
| `currency`   | Possibly outdated study/year/figure/term; "new/current" claims to re-date.  |
| `link`       | Mentioned resource/URL not linked; internal reference → `[[wikilink]]`; dead link. |
| `source`     | Citation incomplete (author/year/title) or unattributed quote.              |
| `footnote`   | Footnote markers without targets — convert to MD footnotes `[^1]` … `[^1]:`.|
| `image`      | Image dropped or relevant figure missing (auto-marked by Stage 1).          |
| `mermaid?`   | A process/sequence/hierarchy in prose that a Mermaid diagram would clarify. Name the diagram type; do not insert unless asked. |
| `fact?`      | A checkworthy factual claim (statistic, attribution, date, study). Mirror into `checkworthy:`. **Do not web-search now.** |

### 2c. Annotation example

```html
<!-- REVIEW[structure|med]: '**Zielklärung**' ist Abschnittsüberschrift → beim Ingest zu '## Zielklärung' promoten -->
<!-- REVIEW[fidelity|high]: Tabelle S.2 des Originals (Phasen × Fragen) fehlt hier komplett -->
<!-- REVIEW[redundancy|low]: wiederholt die Definition aus Abschnitt 1 — nur anmerken, nicht löschen -->
<!-- REVIEW[mermaid?|info]: 4 Phasen als Ablauf — als Mermaid 'flowchart LR' darstellbar -->
<!-- REVIEW[fact?|med]: "80 % erfolgreich" — Quelle unklar, web-prüfbar -->
```

### 2d. Mermaid suggestions

When `mermaid?` applies, name the diagram type (`flowchart`, `sequenceDiagram`,
`mindmap`, `timeline`) and the nodes. **Do not insert the diagram during QC.**
Insert it only if the author says so — then add a fenced `mermaid` block and
drop the `mermaid?` comment.
