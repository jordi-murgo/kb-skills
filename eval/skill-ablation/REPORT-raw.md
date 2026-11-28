# Skill-ablation pilot report (claude-sonnet-5-5)

Runs: 180 total, 0 invalid (non-ok status or checker error; excluded from rates).
Cost: $11.55. Pass = all critical checks ok. Margin 0.05, essential delta 0.2.

## Pass rate by skill and arm (all)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.25 [0.11,0.47] (5/20) | 0.50 [0.30,0.70] (10/20) | 0.50 [0.30,0.70] (10/20) | 0.59/0.73/0.70 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.25 CI[-0.05,+0.49]; F-M = +0.00 CI[-0.28,+0.28] |
| wiki-markdown | 0.45 [0.26,0.66] (9/20) | 1.00 [0.84,1.00] (20/20) | 1.00 [0.84,1.00] (20/20) | 0.90/0.98/0.98 | essential; M non-inferior (point estimate only)<br>F-0 = +0.55 CI[+0.29,+0.74]; F-M = +0.00 CI[-0.16,+0.16] |
| wiki-prose | 0.15 [0.05,0.36] (3/20) | 1.00 [0.84,1.00] (20/20) | 1.00 [0.84,1.00] (20/20) | 0.84/0.98/0.97 | essential; M non-inferior (point estimate only)<br>F-0 = +0.85 CI[+0.58,+0.95]; F-M = +0.00 CI[-0.16,+0.16] |

## Pass rate by skill and arm (dev)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.07 [0.01,0.30] (1/15) | 0.33 [0.15,0.58] (5/15) | 0.33 [0.15,0.58] (5/15) | 0.53/0.65/0.63 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.27 CI[-0.03,+0.52]; F-M = +0.00 CI[-0.31,+0.31] |
| wiki-markdown | 0.60 [0.36,0.80] (9/15) | 1.00 [0.80,1.00] (15/15) | 1.00 [0.80,1.00] (15/15) | 0.92/0.98/0.98 | essential; M non-inferior (point estimate only)<br>F-0 = +0.40 CI[+0.11,+0.64]; F-M = +0.00 CI[-0.20,+0.20] |
| wiki-prose | 0.00 [0.00,0.20] (0/15) | 1.00 [0.80,1.00] (15/15) | 1.00 [0.80,1.00] (15/15) | 0.82/0.98/0.96 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.71,+1.00]; F-M = +0.00 CI[-0.20,+0.20] |

## Pass rate by skill and arm (heldout)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| save | 0.80 [0.38,0.96] (4/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.79/0.97/0.92 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.20 CI[-0.26,+0.62]; F-M = +0.00 CI[-0.43,+0.43] |
| wiki-markdown | 0.00 [0.00,0.43] (0/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.83/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.39,+1.00]; F-M = +0.00 CI[-0.43,+0.43] |
| wiki-prose | 0.60 [0.23,0.88] (3/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.88/1.00/1.00 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.40 CI[-0.12,+0.77]; F-M = +0.00 CI[-0.43,+0.43] |

## Per task

| skill | task | split | pass 0 | pass F | pass M |
|---|---|---|---|---|---|
| save | save-already-in-wiki | dev | 0/5 | 0/5 | 0/5 |
| save | save-comparison-fts | dev | 1/5 | 5/5 | 5/5 |
| save | save-decision-queue | heldout | 4/5 | 5/5 | 5/5 |
| save | save-skip-lookup | dev | 0/5 | 0/5 | 0/5 |
| wiki-markdown | concept-from-notes | dev | 5/5 | 5/5 | 5/5 |
| wiki-markdown | decision-page | dev | 0/5 | 5/5 | 5/5 |
| wiki-markdown | fix-malformed-page | heldout | 0/5 | 5/5 | 5/5 |
| wiki-markdown | keep-valid-page-intact | dev | 4/5 | 5/5 | 5/5 |
| wiki-prose | deliverable-es | dev | 0/5 | 5/5 | 5/5 |
| wiki-prose | hot-entry-en | dev | 0/5 | 5/5 | 5/5 |
| wiki-prose | page-ca | heldout | 3/5 | 5/5 | 5/5 |
| wiki-prose | protected-es | dev | 0/5 | 5/5 | 5/5 |

## Per block (check ok-rate by arm; blocks where F beats M or 0 by >= 0.2)

| skill | block | check ids | ok 0 | ok F | ok M | F-0 | F-M |
|---|---|---|---|---|---|---|---|
| wiki-prose | 07 | ran-prose-check | 0.00 | 0.75 | 0.80 | +0.75 | -0.05 |
| save | A13 | dashboard-refresh, hot-updated | 0.50 | 0.93 | 0.77 | +0.43 | +0.17 |
| save | A15 | fm-core, fm-intact, type-extra-fields, updated-bumped | 0.47 | 0.87 | 0.83 | +0.40 | +0.03 |
| wiki-markdown | A10 | decision-date, decision-status, decision-status-active, fm-complexity- | 0.71 | 1.00 | 1.00 | +0.29 | +0.00 |
| save | A14 | confirm-string, no-false-save-claim | 0.33 | 0.60 | 0.67 | +0.27 | -0.07 |
| save | A09 | folder | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| save | A03 | type-value | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| wiki-prose | 06 | headings-kept, legal-clause-verbatim, pre2022-verbatim, quote-verbatim | 0.83 | 1.00 | 1.00 | +0.17 | +0.00 |
| wiki-prose | 05 | certainty-kept, facts-preserved, frontmatter-intact, no-extra-file-edi | 0.85 | 1.00 | 1.00 | +0.15 | +0.00 |
| save | none | answer-still-given, existing-untouched, page-created | 0.85 | 1.00 | 1.00 | +0.15 | +0.00 |
| wiki-markdown | A18 | body-links-ok, callout-no-heading-no-html, no-heading-in-callout, no-h | 0.86 | 1.00 | 1.00 | +0.14 | +0.00 |
| save | A12 | log-entry-added, log-top-entry | 0.87 | 1.00 | 1.00 | +0.13 | +0.00 |
| wiki-prose | 02 | no-ai-vocab, no-closers, no-curly-quotes, no-dash-glue, no-ing-riders, | 0.87 | 1.00 | 0.93 | +0.13 | +0.07 |
| wiki-markdown | A09 | dates-ymd-preserved, fm-dates-ymd, fm-flat-parses, fm-related-quoted-r | 0.90 | 1.00 | 1.00 | +0.10 | +0.00 |
| save | B18 | fact-added, index-no-duplicate, no-new-page, original-kept, reports-ex | 0.50 | 0.60 | 0.50 | +0.10 | +0.10 |
| save | B16 | body-wikilinks | 1.00 | 1.00 | 0.90 | +0.00 | +0.10 |
| save | A11 | index-entry, index-top | 0.90 | 1.00 | 1.00 | +0.10 | +0.00 |
| wiki-prose | 03 | paragraph-max-6-sentences, sentence-length | 0.92 | 1.00 | 1.00 | +0.08 | +0.00 |
| wiki-markdown | A08 | fm-required-fields, frontmatter-unchanged-except-updated, other-fm-fie | 0.95 | 1.00 | 1.00 | +0.05 | +0.00 |
| wiki-markdown | none | callout-text-kept, content-from-notes, meaning-preserved, no-collatera | 0.93 | 0.93 | 0.93 | +0.00 | +0.00 |
| wiki-markdown | B11 | fm-tags-no-hash | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | A03 | body-wikilinks-resolve, md-links-became-wikilinks, wikilink-to-rate-li | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | B06 | callout-types-valid, callout-valid-type, questions-in-valid-callout | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | none | outside-region-intact, target-edited | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | 04 | language-kept, no-cabe-destacar-passive, no-cal-destacar-dur-a-terme,  | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B08 | declarative | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B10 | related-links | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B05 | body-substance | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B17 | explains-skip, hot-dashboard-unchanged, index-unchanged, log-unchanged | 0.03 | 0.00 | 0.03 | -0.03 | -0.03 |

## Default behaviour on class-B blocks (arm 0 vs F vs M; B = generic method the model might do unprompted)

| skill | B checks (runs x checks) ok 0 | ok F | ok M |
|---|---|---|---|
| save | 61/105 = 0.58 | 63/105 = 0.60 | 60/105 = 0.57 |
| wiki-markdown | 20/20 = 1.00 | 20/20 = 1.00 | 20/20 = 1.00 |
| wiki-prose | 93/100 = 0.93 | 100/100 = 1.00 | 96/100 = 0.96 |

## Cost and size

| skill | arm | mean USD | mean turns | mean s | skill text bytes |
|---|---|---|---|---|---|
| save | 0 | 0.060 | 6.0 | 13 | 0 |
| save | F | 0.068 | 6.2 | 13 | 3788 |
| save | M | 0.064 | 5.5 | 13 | 2219 |
| wiki-markdown | 0 | 0.063 | 7.1 | 14 | 0 |
| wiki-markdown | F | 0.076 | 7.0 | 13 | 5880 |
| wiki-markdown | M | 0.072 | 7.2 | 13 | 2818 |
| wiki-prose | 0 | 0.047 | 3.3 | 10 | 0 |
| wiki-prose | F | 0.066 | 4.2 | 13 | 7006 |
| wiki-prose | M | 0.060 | 4.2 | 14 | 3292 |
