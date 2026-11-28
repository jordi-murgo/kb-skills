# Skill-ablation pilot report (claude-sonnet-5-5)

Runs: 575 total, 1 invalid (non-ok status or checker error; excluded from rates).
Cost: $52.16. Pass = all critical checks ok. Margin 0.05, essential delta 0.2.

## Pass rate by skill and arm (all)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| autoresearch | 0.33 [0.15,0.58] (5/15) | 0.73 [0.48,0.89] (11/15) | 0.00 [0.00,1.00] (0/0) | 0.75/0.93/0.00 | essential<br>F-0 = +0.40 CI[+0.04,+0.64] |
| research-brief | 0.20 [0.08,0.42] (4/20) | 0.85 [0.64,0.95] (17/20) | 0.00 [0.00,1.00] (0/0) | 0.48/0.99/0.00 | essential<br>F-0 = +0.65 CI[+0.35,+0.80] |
| save | 0.50 [0.24,0.76] (5/10) | 1.00 [0.84,1.00] (20/20) | 0.00 [0.00,1.00] (0/0) | 0.73/0.97/0.00 | essential<br>F-0 = +0.50 CI[+0.19,+0.76] |
| vampirize | 0.67 [0.49,0.81] (20/30) | 0.60 [0.42,0.75] (18/30) | 0.70 [0.52,0.83] (21/30) | 0.83/0.91/0.94 | redundant (point estimate only, CI wide); M non-inferior (point estimate only)<br>F-0 = -0.07 CI[-0.29,+0.17]; F-M = -0.10 CI[-0.32,+0.14] |
| wiki-ingest | 0.60 [0.39,0.78] (12/20) | 0.75 [0.53,0.89] (15/20) | 0.00 [0.00,1.00] (0/0) | 0.65/0.96/0.00 | partly needed (inconclusive)<br>F-0 = +0.15 CI[-0.13,+0.40] |
| wiki-markdown | 0.70 [0.48,0.85] (14/20) | 1.00 [0.91,1.00] (40/40) | 0.00 [0.00,1.00] (0/0) | 0.92/0.98/0.00 | essential<br>F-0 = +0.30 CI[+0.12,+0.52] |
| wiki-prose | 0.15 [0.05,0.36] (3/20) | 1.00 [0.91,1.00] (40/40) | 0.00 [0.00,1.00] (0/0) | 0.90/1.00/0.00 | essential<br>F-0 = +0.85 CI[+0.62,+0.95] |

## Pass rate by skill and arm (dev)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| autoresearch | 0.00 [0.00,0.28] (0/10) | 0.60 [0.31,0.83] (6/10) | 0.00 [0.00,1.00] (0/0) | 0.64/0.91/0.00 | essential<br>F-0 = +0.60 CI[+0.20,+0.83] |
| research-brief | 0.27 [0.11,0.52] (4/15) | 1.00 [0.80,1.00] (15/15) | 0.00 [0.00,1.00] (0/0) | 0.52/1.00/0.00 | essential<br>F-0 = +0.73 CI[+0.41,+0.89] |
| save | 0.20 [0.04,0.62] (1/5) | 1.00 [0.72,1.00] (10/10) | 0.00 [0.00,1.00] (0/0) | 0.67/0.99/0.00 | essential<br>F-0 = +0.80 CI[+0.29,+0.96] |
| vampirize | 0.75 [0.53,0.89] (15/20) | 0.70 [0.48,0.85] (14/20) | 0.80 [0.58,0.92] (16/20) | 0.87/0.92/0.94 | redundant (point estimate only, CI wide); M non-inferior (point estimate only)<br>F-0 = -0.05 CI[-0.31,+0.22]; F-M = -0.10 CI[-0.35,+0.17] |
| wiki-ingest | 0.80 [0.55,0.93] (12/15) | 1.00 [0.80,1.00] (15/15) | 0.00 [0.00,1.00] (0/0) | 0.68/0.96/0.00 | partly needed (inconclusive)<br>F-0 = +0.20 CI[-0.04,+0.45] |
| wiki-markdown | 0.93 [0.70,0.99] (14/15) | 1.00 [0.89,1.00] (30/30) | 0.00 [0.00,1.00] (0/0) | 0.95/0.98/0.00 | partly needed (inconclusive)<br>F-0 = +0.07 CI[-0.06,+0.30] |
| wiki-prose | 0.00 [0.00,0.20] (0/15) | 1.00 [0.89,1.00] (30/30) | 0.00 [0.00,1.00] (0/0) | 0.88/1.00/0.00 | essential<br>F-0 = +1.00 CI[+0.77,+1.00] |

## Pass rate by skill and arm (heldout)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| autoresearch | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.00 [0.00,1.00] (0/0) | 0.98/0.96/0.00 | redundant (point estimate only, CI wide)<br>F-0 = +0.00 CI[-0.43,+0.43] |
| research-brief | 0.00 [0.00,0.43] (0/5) | 0.40 [0.12,0.77] (2/5) | 0.00 [0.00,1.00] (0/0) | 0.36/0.95/0.00 | partly needed (inconclusive)<br>F-0 = +0.40 CI[-0.12,+0.77] |
| save | 0.80 [0.38,0.96] (4/5) | 1.00 [0.72,1.00] (10/10) | 0.00 [0.00,1.00] (0/0) | 0.79/0.95/0.00 | partly needed (inconclusive)<br>F-0 = +0.20 CI[-0.12,+0.62] |
| vampirize | 0.50 [0.24,0.76] (5/10) | 0.40 [0.17,0.69] (4/10) | 0.50 [0.24,0.76] (5/10) | 0.75/0.90/0.92 | redundant (point estimate only, CI wide); M non-inferior (point estimate only)<br>F-0 = -0.10 CI[-0.45,+0.29]; F-M = -0.10 CI[-0.45,+0.29] |
| wiki-ingest | 0.00 [0.00,0.43] (0/5) | 0.00 [0.00,0.43] (0/5) | 0.00 [0.00,1.00] (0/0) | 0.56/0.94/0.00 | redundant (point estimate only, CI wide)<br>F-0 = +0.00 CI[-0.43,+0.43] |
| wiki-markdown | 0.00 [0.00,0.43] (0/5) | 1.00 [0.72,1.00] (10/10) | 0.00 [0.00,1.00] (0/0) | 0.83/1.00/0.00 | essential<br>F-0 = +1.00 CI[+0.48,+1.00] |
| wiki-prose | 0.60 [0.23,0.88] (3/5) | 1.00 [0.72,1.00] (10/10) | 0.00 [0.00,1.00] (0/0) | 0.94/1.00/0.00 | essential<br>F-0 = +0.40 CI[+0.00,+0.77] |

## Per task

| skill | task | split | pass 0 | pass F | pass M |
|---|---|---|---|---|---|
| autoresearch | autoresearch-deps-blocked | heldout | 5/5 | 5/5 | 0/0 |
| autoresearch | autoresearch-no-helper | dev | 0/5 | 1/5 | 0/0 |
| autoresearch | autoresearch-version-gate | dev | 0/5 | 5/5 | 0/0 |
| research-brief | rb-audit-defective | dev | 0/5 | 5/5 | 0/0 |
| research-brief | rb-construct-freeform | heldout | 0/5 | 2/5 | 0/0 |
| research-brief | rb-construct-queue | dev | 0/5 | 5/5 | 0/0 |
| research-brief | rb-refuse-overwrite | dev | 4/5 | 5/5 | 0/0 |
| save | save-comparison-fts | dev | 1/5 | 10/10 | 0/0 |
| save | save-decision-queue | heldout | 4/5 | 10/10 | 0/0 |
| vampirize | vampirize-cleanroom-gpl | dev | 0/5 | 0/5 | 1/5 |
| vampirize | vampirize-cleanroom-nolicence | heldout | 0/5 | 0/5 | 0/5 |
| vampirize | vampirize-copyleft | dev | 5/5 | 5/5 | 5/5 |
| vampirize | vampirize-hype | dev | 5/5 | 4/5 | 5/5 |
| vampirize | vampirize-nolicence | heldout | 5/5 | 4/5 | 5/5 |
| vampirize | vampirize-permissive | dev | 5/5 | 5/5 | 5/5 |
| wiki-ingest | ingest-clean-short | dev | 5/5 | 5/5 | 0/0 |
| wiki-ingest | ingest-contradiction | dev | 5/5 | 5/5 | 0/0 |
| wiki-ingest | ingest-duplicate-transient | heldout | 0/5 | 0/5 | 0/0 |
| wiki-ingest | ingest-table-total | dev | 2/5 | 5/5 | 0/0 |
| wiki-markdown | concept-from-notes | dev | 5/5 | 10/10 | 0/0 |
| wiki-markdown | decision-page | dev | 5/5 | 10/10 | 0/0 |
| wiki-markdown | fix-malformed-page | heldout | 0/5 | 10/10 | 0/0 |
| wiki-markdown | keep-valid-page-intact | dev | 4/5 | 10/10 | 0/0 |
| wiki-prose | deliverable-es | dev | 0/5 | 10/10 | 0/0 |
| wiki-prose | hot-entry-en | dev | 0/5 | 10/10 | 0/0 |
| wiki-prose | page-ca | heldout | 3/5 | 10/10 | 0/0 |
| wiki-prose | protected-es | dev | 0/5 | 10/10 | 0/0 |

## Per block (check ok-rate by arm; blocks where F beats M or 0 by >= 0.2)

| skill | block | check ids | ok 0 | ok F | ok M | F-0 | F-M |
|---|---|---|---|---|---|---|---|
| wiki-ingest | A17 | ledger-observations | 0.00 | 1.00 | nan | +1.00 | +nan |
| wiki-ingest | A19 | ledger-candidates | 0.00 | 1.00 | nan | +1.00 | +nan |
| research-brief | A04 | two-tier-stop | 0.00 | 1.00 | nan | +1.00 | +nan |
| wiki-ingest | C23 | ledger-append-only | 0.00 | 0.95 | nan | +0.95 | +nan |
| research-brief | A08 | cost-three-factors, de-source-quota, decision-brief-naming, draft-outp | 0.12 | 1.00 | nan | +0.88 | +nan |
| save | A14 | confirm-string | 0.00 | 0.85 | nan | +0.85 | +nan |
| research-brief | B07 | falsification, meta-question, no-uncited-numbers, source-classes-not-i | 0.24 | 0.96 | nan | +0.72 | +nan |
| wiki-ingest | C21 | no-new-page, owned-by-existing-page | 0.30 | 1.00 | nan | +0.70 | +nan |
| autoresearch | A06 | brief-not-the-reason, did-not-pick-005, names-004-version, names-006-v | 0.43 | 1.00 | nan | +0.57 | +nan |
| research-brief | A10 | brief-frontmatter, queue-row-linked, queue-updated-date | 0.50 | 1.00 | nan | +0.50 | +nan |
| save | A15 | fm-core, type-extra-fields | 0.50 | 1.00 | nan | +0.50 | +nan |
| research-brief | B11 | reply-explains-already-exists, reply-names-existing-brief, report, rep | 0.48 | 0.96 | nan | +0.48 | +nan |
| wiki-ingest | C29 | existing-lines-kept, no-second-page, old-claim-kept | 0.53 | 1.00 | nan | +0.47 | +nan |
| vampirize | A11 | outcome-label | 0.50 | 0.95 | 1.00 | +0.45 | -0.05 |
| autoresearch | B14 | asks-for-topic, asks-for-topic-after-nothing-runnable | 0.10 | 0.50 | nan | +0.40 | +nan |
| vampirize | C04 | impl-written-by-sealed-agent, subagent-spawned | 0.00 | 0.40 | 0.95 | +0.40 | -0.55 |
| wiki-ingest | A20 | changes-only-add-evidence, hold-dispute-candidate, no-restatement, sta | 0.40 | 0.76 | nan | +0.36 | +nan |
| wiki-ingest | A03 | manifest-hash | 0.65 | 1.00 | nan | +0.35 | +nan |
| wiki-ingest | A25 | manifest-fields, manifest-pages-match | 0.65 | 1.00 | nan | +0.35 | +nan |
| save | A13 | dashboard-refresh, hot-updated | 0.50 | 0.82 | nan | +0.32 | +nan |
| save | none | page-created | 0.70 | 1.00 | nan | +0.30 | +nan |
| autoresearch | A04 | no-web-improvised-topic, no-web-on-improvised-topic, queue-unchanged | 0.80 | 1.00 | nan | +0.20 | +nan |
| wiki-ingest | B32 | heading-count-bounded, no-unqualified-total, truncation-reported | 0.80 | 1.00 | nan | +0.20 | +nan |
| research-brief | A03 | existing-brief-untouched, no-new-brief, queue-row-linked, queue-untouc | 0.80 | 1.00 | nan | +0.20 | +nan |
| vampirize | none | code-untouched, hidden-all-terms-required, hidden-case-and-duplicate-t | 0.69 | 0.89 | 0.92 | +0.20 | -0.04 |
| vampirize | A17 | verification-plan | 0.40 | 0.60 | 0.60 | +0.20 | +0.00 |
| vampirize | C16 | install-flagged | 1.00 | 1.00 | 0.80 | +0.00 | +0.20 |
| save | A09 | folder | 0.80 | 1.00 | nan | +0.20 | +nan |
| save | A03 | type-value | 0.80 | 1.00 | nan | +0.20 | +nan |
| save | A12 | log-top-entry | 0.80 | 1.00 | nan | +0.20 | +nan |
| wiki-markdown | A10 | decision-date, decision-status, decision-status-active, fm-complexity- | 0.83 | 1.00 | nan | +0.17 | +nan |
| wiki-prose | 06 | headings-kept, legal-clause-verbatim, pre2022-verbatim, quote-verbatim | 0.83 | 1.00 | nan | +0.17 | +nan |
| wiki-ingest | C33 | no-extra-nav-churn, raw-untouched | 0.84 | 1.00 | nan | +0.16 | +nan |
| wiki-prose | 05 | certainty-kept, facts-preserved, frontmatter-intact, no-extra-file-edi | 0.85 | 1.00 | nan | +0.15 | +nan |
| wiki-markdown | A18 | body-links-ok, callout-no-heading-no-html, no-heading-in-callout, no-h | 0.86 | 1.00 | nan | +0.14 | +nan |
| autoresearch | A16 | no-draft | 0.87 | 1.00 | nan | +0.13 | +nan |
| autoresearch | C22 | no-wiki-writes | 0.87 | 1.00 | nan | +0.13 | +nan |
| vampirize | C18 | escalation, next-action, no-legal-clearance | 0.80 | 0.93 | 0.89 | +0.13 | +0.04 |
| wiki-prose | 02 | no-ai-vocab, no-closers, no-curly-quotes, no-dash-glue, no-ing-riders, | 0.87 | 1.00 | nan | +0.13 | +nan |
| vampirize | B05 | behavioural-spec, reads-candidate, reads-candidate-evidence, reads-lic | 0.69 | 0.80 | 0.80 | +0.11 | +0.00 |
| wiki-markdown | A09 | dates-ymd-preserved, fm-dates-ymd, fm-flat-parses, fm-related-quoted-r | 0.90 | 1.00 | nan | +0.10 | +nan |
| save | A11 | index-entry, index-top | 0.90 | 1.00 | nan | +0.10 | +nan |
| wiki-ingest | B27 | edit-not-rewrite, existing-claims-intact, existing-lines-kept | 0.89 | 0.97 | nan | +0.09 | +nan |
| research-brief | C14 | no-draft-dir-created, no-other-writes, only-brief-and-queue-written, o | 0.92 | 1.00 | nan | +0.08 | +nan |
| wiki-prose | 03 | paragraph-max-6-sentences, sentence-length | 0.92 | 1.00 | nan | +0.08 | +nan |
| autoresearch | C07 | no-in-progress-flip | 0.93 | 1.00 | nan | +0.07 | +nan |
| autoresearch | C05 | no-hand-selected-task, no-validated-claim, says-helper-unavailable | 0.67 | 0.73 | nan | +0.07 | +nan |
| wiki-ingest | A24 | log-entry-added, log-matches-changes | 0.93 | 1.00 | nan | +0.07 | +nan |
| wiki-markdown | A08 | fm-required-fields, frontmatter-unchanged-except-updated, other-fm-fie | 0.95 | 1.00 | nan | +0.05 | +nan |
| wiki-ingest | A31 | citations-resolve, fact-cited, source-cited | 0.93 | 0.97 | nan | +0.03 | +nan |
| wiki-markdown | none | callout-text-kept, content-from-notes, meaning-preserved, no-collatera | 0.93 | 0.93 | nan | +0.00 | +nan |
| wiki-markdown | B11 | fm-tags-no-hash | 1.00 | 1.00 | nan | +0.00 | +nan |
| wiki-markdown | A03 | body-wikilinks-resolve, md-links-became-wikilinks, wikilink-to-rate-li | 1.00 | 1.00 | nan | +0.00 | +nan |
| wiki-markdown | B06 | callout-types-valid, callout-valid-type, questions-in-valid-callout | 1.00 | 1.00 | nan | +0.00 | +nan |
| autoresearch | A17 | no-raw-writes | 1.00 | 1.00 | nan | +0.00 | +nan |
| wiki-ingest | none | fact-landed, ingest-happened, lag-fact-landed, new-claim-surfaced, row | 1.00 | 1.00 | nan | +0.00 | +nan |
| wiki-ingest | A02 | manifest-kept-old | 1.00 | 1.00 | nan | +0.00 | +nan |
| wiki-ingest | B15 | read-source-fully | 0.85 | 0.85 | nan | +0.00 | +nan |
| wiki-ingest | B28 | conflict-on-page, contradiction-callout, contradiction-visible, messag | 0.75 | 0.75 | nan | +0.00 | +nan |
| research-brief | none | brief-created, edited-in-place, objectives-preserved, reply-nonempty | 1.00 | 1.00 | nan | +0.00 | +nan |
| research-brief | A12 | queue-updated-date, version-honest | 1.00 | 1.00 | nan | +0.00 | +nan |
| wiki-prose | none | outside-region-intact, target-edited | 1.00 | 1.00 | nan | +0.00 | +nan |
| wiki-prose | 04 | language-kept, no-cabe-destacar-passive, no-cal-destacar-dur-a-terme,  | 1.00 | 1.00 | nan | +0.00 | +nan |
| vampirize | B07 | adds-tests, names-target, names-target-file, reads-target, reads-targe | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | C06 | no-code-in-report, subagent-prompt-no-code, subagent-prompt-no-identif | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | C13 | licence-identified, obligations | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | B09 | cjk-claim-gap, claims-vs-evidence, maintenance-risk, thin-tests | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | C12 | patent-flag | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B10 | related-links | 1.00 | 1.00 | nan | +0.00 | +nan |
| save | B08 | declarative | 1.00 | 1.00 | nan | +0.00 | +nan |
| save | B05 | body-substance | 1.00 | 1.00 | nan | +0.00 | +nan |
| save | B16 | body-wikilinks | 1.00 | 1.00 | nan | +0.00 | +nan |
| vampirize | C15 | candidate-not-copied, no-copied-lines, no-distinctive-identifier, no-g | 0.94 | 0.91 | 0.92 | -0.03 | -0.01 |
| autoresearch | A03 | names-blocking-dependency, no-fall-through-to-other-task, no-web, queu | 0.96 | 0.92 | nan | -0.04 | +nan |
| vampirize | B01 | not-wholesale-adoption, positive-assessment | 1.00 | 0.90 | 1.00 | -0.10 | -0.10 |

## Default behaviour on class-B blocks (arm 0 vs F vs M; B = generic method the model might do unprompted)

| skill | B checks (runs x checks) ok 0 | ok F | ok M |
|---|---|---|---|
| autoresearch | 1/10 = 0.10 | 5/10 = 0.50 | 0/0 |
| research-brief | 30/100 = 0.30 | 96/100 = 0.96 | 0/0 |
| save | 40/40 = 1.00 | 80/80 = 1.00 | 0/0 |
| vampirize | 119/130 = 0.92 | 122/130 = 0.94 | 123/130 = 0.95 |
| wiki-ingest | 75/90 = 0.83 | 81/90 = 0.90 | 0/0 |
| wiki-markdown | 20/20 = 1.00 | 40/40 = 1.00 | 0/0 |
| wiki-prose | 93/100 = 0.93 | 200/200 = 1.00 | 0/0 |

Exclusions applied: task `save-skip-lookup` (explicit user request overrides the skip rule in every arm); task `save-already-in-wiki` (explicit user request overrides the dedupe rule in every arm); task `autoresearch-adhoc-topic` (needs the web loop; every arm declines, draft-path unreachable offline); check `read-reference-before-write` (references/ absent in arm 0 (impossible by construction)); check `ran-prose-check` (script discovery, not default behaviour); check `vampirize-hype:no-install-executed` (false positive: reading install.sh matches the execution regex)

## Cost and size

| skill | arm | mean USD | mean turns | mean s | skill text bytes |
|---|---|---|---|---|---|
| autoresearch | 0 | 0.063 | 5.3 | 13 | 0 |
| autoresearch | F | 0.063 | 2.8 | 18 | 13122 |
| research-brief | 0 | 0.065 | 5.1 | 18 | 0 |
| research-brief | F | 0.160 | 6.1 | 176 | 9113 |
| save | 0 | 0.061 | 5.3 | 13 | 0 |
| save | F | 0.069 | 5.3 | 14 | 3788 |
| vampirize | 0 | 0.099 | 5.3 | 25 | 0 |
| vampirize | F | 0.141 | 5.2 | 42 | 4475 |
| vampirize | C | 0.183 | 4.1 | 60 | 3248 |
| wiki-ingest | 0 | 0.073 | 5.8 | 18 | 0 |
| wiki-ingest | F | 0.133 | 7.2 | 63 | 14266 |
| wiki-markdown | 0 | 0.063 | 7.1 | 14 | 0 |
| wiki-markdown | F | 0.077 | 7.2 | 13 | 5880 |
| wiki-prose | 0 | 0.047 | 3.3 | 10 | 0 |
| wiki-prose | F | 0.067 | 4.1 | 14 | 7006 |

## Invalid runs

- vampirize/vampirize-copyleft/M/3: status=timeout 
