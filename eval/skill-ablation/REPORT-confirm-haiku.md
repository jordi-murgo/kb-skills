# Skill-ablation pilot report (claude-haiku-5-5)

Runs: 150 total, 0 invalid (non-ok status or checker error; excluded from rates).
Cost: $0.81. Pass = all critical checks ok. Margin 0.05, essential delta 0.2.

## Pass rate by skill and arm (all)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.50 [0.24,0.76] (5/10) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.72,1.00] (10/10) | 0.63/0.95/0.95 | essential; M non-inferior (point estimate only)<br>F-0 = +0.50 CI[+0.12,+0.76]; F-M = +0.00 CI[-0.28,+0.28] |
| wiki-markdown | 0.75 [0.53,0.89] (15/20) | 1.00 [0.84,1.00] (20/20) | 1.00 [0.84,1.00] (20/20) | 0.88/0.98/0.98 | essential; M non-inferior (point estimate only)<br>F-0 = +0.25 CI[+0.04,+0.47]; F-M = +0.00 CI[-0.16,+0.16] |
| wiki-prose | 0.35 [0.18,0.57] (7/20) | 0.70 [0.48,0.85] (14/20) | 0.65 [0.43,0.82] (13/20) | 0.93/0.96/0.96 | essential; M non-inferior (point estimate only)<br>F-0 = +0.35 CI[+0.04,+0.58]; F-M = +0.05 CI[-0.23,+0.32] |

## Pass rate by skill and arm (dev)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.00 [0.00,0.43] (0/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.47/0.97/0.97 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.39,+1.00]; F-M = +0.00 CI[-0.43,+0.43] |
| wiki-markdown | 1.00 [0.80,1.00] (15/15) | 1.00 [0.80,1.00] (15/15) | 1.00 [0.80,1.00] (15/15) | 0.96/0.98/0.97 | redundant (point estimate only, CI wide); M non-inferior (point estimate only)<br>F-0 = +0.00 CI[-0.20,+0.20]; F-M = +0.00 CI[-0.20,+0.20] |
| wiki-prose | 0.13 [0.04,0.38] (2/15) | 0.60 [0.36,0.80] (9/15) | 0.53 [0.30,0.75] (8/15) | 0.90/0.95/0.94 | essential; M worse than F<br>F-0 = +0.47 CI[+0.12,+0.69]; F-M = +0.07 CI[-0.26,+0.37] |

## Pass rate by skill and arm (heldout)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.79/0.92/0.93 | redundant (point estimate only, CI wide); M non-inferior (point estimate only)<br>F-0 = +0.00 CI[-0.43,+0.43]; F-M = +0.00 CI[-0.43,+0.43] |
| wiki-markdown | 0.00 [0.00,0.43] (0/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.67/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.39,+1.00]; F-M = +0.00 CI[-0.43,+0.43] |
| wiki-prose | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.99/1.00/1.00 | redundant (point estimate only, CI wide); M non-inferior (point estimate only)<br>F-0 = +0.00 CI[-0.43,+0.43]; F-M = +0.00 CI[-0.43,+0.43] |

## Per task

| skill | task | split | pass 0 | pass F | pass M |
|---|---|---|---|---|---|
| save | save-comparison-fts | dev | 0/5 | 5/5 | 5/5 |
| save | save-decision-queue | heldout | 5/5 | 5/5 | 5/5 |
| wiki-markdown | concept-from-notes | dev | 5/5 | 5/5 | 5/5 |
| wiki-markdown | decision-page | dev | 5/5 | 5/5 | 5/5 |
| wiki-markdown | fix-malformed-page | heldout | 0/5 | 5/5 | 5/5 |
| wiki-markdown | keep-valid-page-intact | dev | 5/5 | 5/5 | 5/5 |
| wiki-prose | deliverable-es | dev | 2/5 | 5/5 | 4/5 |
| wiki-prose | hot-entry-en | dev | 0/5 | 4/5 | 4/5 |
| wiki-prose | page-ca | heldout | 5/5 | 5/5 | 5/5 |
| wiki-prose | protected-es | dev | 0/5 | 0/5 | 0/5 |

## Per block (check ok-rate by arm; blocks where F beats M or 0 by >= 0.2)

| skill | block | check ids | ok 0 | ok F | ok M | F-0 | F-M |
|---|---|---|---|---|---|---|---|
| save | A13 | dashboard-refresh, hot-updated | 0.30 | 0.90 | 0.90 | +0.60 | +0.00 |
| save | A09 | folder | 0.50 | 1.00 | 1.00 | +0.50 | +0.00 |
| save | A03 | type-value | 0.50 | 1.00 | 1.00 | +0.50 | +0.00 |
| save | A15 | fm-core, type-extra-fields | 0.50 | 1.00 | 1.00 | +0.50 | +0.00 |
| save | A12 | log-top-entry | 0.50 | 1.00 | 1.00 | +0.50 | +0.00 |
| save | A14 | confirm-string | 0.00 | 0.40 | 0.50 | +0.40 | -0.10 |
| wiki-markdown | A03 | body-wikilinks-resolve, md-links-became-wikilinks, wikilink-to-rate-li | 0.67 | 1.00 | 1.00 | +0.33 | +0.00 |
| save | A11 | index-entry, index-top | 0.75 | 1.00 | 1.00 | +0.25 | +0.00 |
| wiki-markdown | A18 | body-links-ok, callout-no-heading-no-html, no-heading-in-callout, no-h | 0.77 | 1.00 | 1.00 | +0.23 | +0.00 |
| save | B16 | body-wikilinks | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| wiki-markdown | A10 | decision-date, decision-status, decision-status-active, fm-complexity- | 0.83 | 1.00 | 0.97 | +0.17 | +0.03 |
| wiki-markdown | A09 | dates-ymd-preserved, fm-dates-ymd, fm-flat-parses, fm-related-quoted-r | 0.86 | 1.00 | 1.00 | +0.14 | +0.00 |
| wiki-prose | 05 | certainty-kept, facts-preserved, frontmatter-intact, no-extra-file-edi | 0.90 | 0.99 | 0.98 | +0.09 | +0.01 |
| wiki-prose | 03 | paragraph-max-6-sentences, sentence-length | 0.92 | 1.00 | 1.00 | +0.08 | +0.00 |
| wiki-prose | 04 | language-kept, no-cabe-destacar-passive, no-cal-destacar-dur-a-terme,  | 1.00 | 1.00 | 0.98 | +0.00 | +0.02 |
| wiki-prose | 02 | no-ai-vocab, no-closers, no-curly-quotes, no-dash-glue, no-ing-riders, | 1.00 | 0.98 | 0.96 | -0.02 | +0.02 |
| wiki-markdown | none | callout-text-kept, content-from-notes, meaning-preserved, no-collatera | 0.93 | 0.93 | 0.93 | +0.00 | +0.00 |
| wiki-markdown | A08 | fm-required-fields, frontmatter-unchanged-except-updated, other-fm-fie | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | B11 | fm-tags-no-hash | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | B06 | callout-types-valid, callout-valid-type, questions-in-valid-callout | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | none | outside-region-intact, target-edited | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | 06 | headings-kept, legal-clause-verbatim, pre2022-verbatim, quote-verbatim | 0.70 | 0.70 | 0.77 | +0.00 | -0.07 |
| save | none | page-created | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B10 | related-links | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B08 | declarative | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B05 | body-substance | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |

## Default behaviour on class-B blocks (arm 0 vs F vs M; B = generic method the model might do unprompted)

| skill | B checks (runs x checks) ok 0 | ok F | ok M |
|---|---|---|---|
| save | 38/40 = 0.95 | 40/40 = 1.00 | 40/40 = 1.00 |
| wiki-markdown | 20/20 = 1.00 | 20/20 = 1.00 | 20/20 = 1.00 |
| wiki-prose | 100/100 = 1.00 | 99/100 = 0.99 | 97/100 = 0.97 |

Exclusions applied: task `save-skip-lookup` (explicit user request overrides the skip rule in every arm); task `save-already-in-wiki` (explicit user request overrides the dedupe rule in every arm); check `read-reference-before-write` (references/ absent in arm 0 (impossible by construction)); check `ran-prose-check` (script discovery, not default behaviour)

## Cost and size

| skill | arm | mean USD | mean turns | mean s | skill text bytes |
|---|---|---|---|---|---|
| save | 0 | 0.006 | 5.9 | 15 | 0 |
| save | F | 0.007 | 7.6 | 25 | 3788 |
| save | N | 0.006 | 8.6 | 43 | 2219 |
| wiki-markdown | 0 | 0.005 | 6.5 | 16 | 0 |
| wiki-markdown | F | 0.006 | 6.5 | 16 | 5880 |
| wiki-markdown | N | 0.005 | 6.6 | 15 | 2877 |
| wiki-prose | 0 | 0.004 | 3.3 | 11 | 0 |
| wiki-prose | F | 0.006 | 4.8 | 19 | 7006 |
| wiki-prose | N | 0.006 | 5.7 | 19 | 3754 |
