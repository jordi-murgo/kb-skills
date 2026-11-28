# Skill-ablation pilot report (claude-sonnet-5-5)

Runs: 300 total, 0 invalid (non-ok status or checker error; excluded from rates).
Cost: $19.89. Pass = all critical checks ok. Margin 0.05, essential delta 0.2.

## Pass rate by skill and arm (all)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.50 [0.24,0.76] (5/10) | 1.00 [0.84,1.00] (20/20) | 1.00 [0.84,1.00] (20/20) | 0.73/0.97/0.95 | essential; M non-inferior (point estimate only)<br>F-0 = +0.50 CI[+0.19,+0.76]; F-M = +0.00 CI[-0.16,+0.16] |
| wiki-markdown | 0.70 [0.48,0.85] (14/20) | 1.00 [0.91,1.00] (40/40) | 1.00 [0.91,1.00] (40/40) | 0.92/0.98/0.98 | essential; M non-inferior (point estimate only)<br>F-0 = +0.30 CI[+0.12,+0.52]; F-M = +0.00 CI[-0.09,+0.09] |
| wiki-prose | 0.15 [0.05,0.36] (3/20) | 1.00 [0.91,1.00] (40/40) | 0.97 [0.87,1.00] (39/40) | 0.90/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +0.85 CI[+0.62,+0.95]; F-M = +0.03 CI[-0.07,+0.13] |

## Pass rate by skill and arm (dev)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.20 [0.04,0.62] (1/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.72,1.00] (10/10) | 0.67/0.99/0.98 | essential; M non-inferior (point estimate only)<br>F-0 = +0.80 CI[+0.29,+0.96]; F-M = +0.00 CI[-0.28,+0.28] |
| wiki-markdown | 0.93 [0.70,0.99] (14/15) | 1.00 [0.89,1.00] (30/30) | 1.00 [0.89,1.00] (30/30) | 0.95/0.98/0.98 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.07 CI[-0.06,+0.30]; F-M = +0.00 CI[-0.11,+0.11] |
| wiki-prose | 0.00 [0.00,0.20] (0/15) | 1.00 [0.89,1.00] (30/30) | 0.97 [0.83,0.99] (29/30) | 0.88/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.77,+1.00]; F-M = +0.03 CI[-0.08,+0.17] |

## Pass rate by skill and arm (heldout)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.80 [0.38,0.96] (4/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.72,1.00] (10/10) | 0.79/0.95/0.93 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.20 CI[-0.12,+0.62]; F-M = +0.00 CI[-0.28,+0.28] |
| wiki-markdown | 0.00 [0.00,0.43] (0/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.72,1.00] (10/10) | 0.83/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.48,+1.00]; F-M = +0.00 CI[-0.28,+0.28] |
| wiki-prose | 0.60 [0.23,0.88] (3/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.72,1.00] (10/10) | 0.94/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +0.40 CI[+0.00,+0.77]; F-M = +0.00 CI[-0.28,+0.28] |

## Per task

| skill | task | split | pass 0 | pass F | pass M |
|---|---|---|---|---|---|
| save | save-comparison-fts | dev | 1/5 | 10/10 | 10/10 |
| save | save-decision-queue | heldout | 4/5 | 10/10 | 10/10 |
| wiki-markdown | concept-from-notes | dev | 5/5 | 10/10 | 10/10 |
| wiki-markdown | decision-page | dev | 5/5 | 10/10 | 10/10 |
| wiki-markdown | fix-malformed-page | heldout | 0/5 | 10/10 | 10/10 |
| wiki-markdown | keep-valid-page-intact | dev | 4/5 | 10/10 | 10/10 |
| wiki-prose | deliverable-es | dev | 0/5 | 10/10 | 10/10 |
| wiki-prose | hot-entry-en | dev | 0/5 | 10/10 | 10/10 |
| wiki-prose | page-ca | heldout | 3/5 | 10/10 | 10/10 |
| wiki-prose | protected-es | dev | 0/5 | 10/10 | 9/10 |

## Per block (check ok-rate by arm; blocks where F beats M or 0 by >= 0.2)

| skill | block | check ids | ok 0 | ok F | ok M | F-0 | F-M |
|---|---|---|---|---|---|---|---|
| save | A14 | confirm-string | 0.00 | 0.85 | 0.85 | +0.85 | +0.00 |
| save | A15 | fm-core, type-extra-fields | 0.50 | 1.00 | 1.00 | +0.50 | +0.00 |
| save | A13 | dashboard-refresh, hot-updated | 0.50 | 0.82 | 0.75 | +0.32 | +0.07 |
| save | none | page-created | 0.70 | 1.00 | 1.00 | +0.30 | +0.00 |
| save | A09 | folder | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| save | A03 | type-value | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| save | A12 | log-top-entry | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| wiki-markdown | A10 | decision-date, decision-status, decision-status-active, fm-complexity- | 0.83 | 1.00 | 1.00 | +0.17 | +0.00 |
| wiki-prose | 06 | headings-kept, legal-clause-verbatim, pre2022-verbatim, quote-verbatim | 0.83 | 1.00 | 0.98 | +0.17 | +0.02 |
| wiki-prose | 05 | certainty-kept, facts-preserved, frontmatter-intact, no-extra-file-edi | 0.85 | 1.00 | 1.00 | +0.15 | +0.00 |
| wiki-markdown | A18 | body-links-ok, callout-no-heading-no-html, no-heading-in-callout, no-h | 0.86 | 1.00 | 1.00 | +0.14 | +0.00 |
| wiki-prose | 02 | no-ai-vocab, no-closers, no-curly-quotes, no-dash-glue, no-ing-riders, | 0.87 | 1.00 | 1.00 | +0.13 | +0.00 |
| wiki-markdown | A09 | dates-ymd-preserved, fm-dates-ymd, fm-flat-parses, fm-related-quoted-r | 0.90 | 1.00 | 1.00 | +0.10 | +0.00 |
| save | A11 | index-entry, index-top | 0.90 | 1.00 | 1.00 | +0.10 | +0.00 |
| wiki-prose | 03 | paragraph-max-6-sentences, sentence-length | 0.92 | 1.00 | 1.00 | +0.08 | +0.00 |
| wiki-markdown | A08 | fm-required-fields, frontmatter-unchanged-except-updated, other-fm-fie | 0.95 | 1.00 | 1.00 | +0.05 | +0.00 |
| save | B16 | body-wikilinks | 1.00 | 1.00 | 0.95 | +0.00 | +0.05 |
| wiki-markdown | none | callout-text-kept, content-from-notes, meaning-preserved, no-collatera | 0.93 | 0.93 | 0.93 | +0.00 | +0.00 |
| wiki-markdown | B11 | fm-tags-no-hash | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | A03 | body-wikilinks-resolve, md-links-became-wikilinks, wikilink-to-rate-li | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | B06 | callout-types-valid, callout-valid-type, questions-in-valid-callout | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | none | outside-region-intact, target-edited | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | 04 | language-kept, no-cabe-destacar-passive, no-cal-destacar-dur-a-terme,  | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B10 | related-links | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B08 | declarative | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B05 | body-substance | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |

## Default behaviour on class-B blocks (arm 0 vs F vs M; B = generic method the model might do unprompted)

| skill | B checks (runs x checks) ok 0 | ok F | ok M |
|---|---|---|---|
| save | 40/40 = 1.00 | 80/80 = 1.00 | 79/80 = 0.99 |
| wiki-markdown | 20/20 = 1.00 | 40/40 = 1.00 | 40/40 = 1.00 |
| wiki-prose | 93/100 = 0.93 | 200/200 = 1.00 | 200/200 = 1.00 |

Exclusions applied: task `save-skip-lookup` (explicit user request overrides the skip rule in every arm); task `save-already-in-wiki` (explicit user request overrides the dedupe rule in every arm); check `read-reference-before-write` (references/ absent in arm 0 (impossible by construction)); check `ran-prose-check` (script discovery, not default behaviour)

## Cost and size

| skill | arm | mean USD | mean turns | mean s | skill text bytes |
|---|---|---|---|---|---|
| save | 0 | 0.061 | 5.3 | 13 | 0 |
| save | F | 0.069 | 5.3 | 14 | 3788 |
| save | N | 0.066 | 4.7 | 14 | 2219 |
| wiki-markdown | 0 | 0.063 | 7.1 | 14 | 0 |
| wiki-markdown | F | 0.077 | 7.2 | 13 | 5880 |
| wiki-markdown | N | 0.071 | 7.0 | 17 | 2877 |
| wiki-prose | 0 | 0.047 | 3.3 | 10 | 0 |
| wiki-prose | F | 0.067 | 4.1 | 14 | 7006 |
| wiki-prose | N | 0.062 | 4.7 | 14 | 3754 |
