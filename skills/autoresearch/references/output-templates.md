# Output templates: synthesis draft and final report

### Synthesis draft

```markdown
---
type: question
title: "Research: [Topic]"
question: "[Research question]"
answer_quality: draft
created: YYYY-MM-DD
updated: YYYY-MM-DD
tags:
  - research
  - [topic-tag]
maturity: developing
verification: unreviewed
related: []
sources: []
---

# Research: [Topic]

## Consolidated knowledge
[What existing canonical pages already establish, with wikilinks.]

## Recent provisional findings
- [Atomic finding] — observation `obs-...`; evidence `^[.raw/path:L1-L2]`; candidate action.

## Contradictions
- [Conflicting claims, dates, scope, candidate ID, and what would resolve them.]

## Synthesis
[Cross-source interpretation. Mark inference explicitly.]

## Open questions
- [Unresolved evidence gap.]
```

### Report format

```text
Research complete: [Topic]
Rounds: N | Searches: N | Sources processed: N
Observations: N | Candidates: no_op N, evidence N, update N, dispute N, promote N, recent_only N, reject N
Draft synthesis: wiki/meta/draft-.../questions/research-....md
Canonical pages created: 0
Canonical pages updated: 0
Next: review/promote with wiki-consolidate
```

If consolidation happened in the same explicitly requested run, replace the zero counts with the exercised changes and report every affected page.
