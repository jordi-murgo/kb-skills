# Skill-ablation pilot report (claude-sonnet-5-5)

Runs: 710 total, 1 invalid (non-ok status or checker error; excluded from rates).
Cost: $67.66. Pass = all critical checks ok. Margin 0.05, essential delta 0.2.

## Pass rate by skill and arm (all)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| autoresearch | 0.33 [0.15,0.58] (5/15) | 0.73 [0.48,0.89] (11/15) | 0.93 [0.70,0.99] (14/15) | 0.75/0.93/0.94 | essential; M non-inferior (point estimate only)<br>F-0 = +0.40 CI[+0.04,+0.64]; F-M = -0.20 CI[-0.46,+0.08] |
| kb-onboarding | 0.70 [0.48,0.85] (14/20) | 0.70 [0.48,0.85] (14/20) | 0.00 [0.00,1.00] (0/0) | 0.95/0.94/0.00 | redundant (point estimate only, CI wide)<br>F-0 = +0.00 CI[-0.27,+0.27] |
| kb-setup | 0.00 [0.00,1.00] (0/0) | 1.00 [0.84,1.00] (20/20) | 0.00 [0.00,1.00] (0/0) | 0.00/0.98/0.00 | incomplete<br> |
| research-brief | 0.20 [0.08,0.42] (4/20) | 0.85 [0.64,0.95] (17/20) | 0.90 [0.70,0.97] (18/20) | 0.48/0.99/0.99 | essential; M non-inferior (point estimate only)<br>F-0 = +0.65 CI[+0.35,+0.80]; F-M = -0.05 CI[-0.27,+0.17] |
| save | 0.50 [0.24,0.76] (5/10) | 1.00 [0.84,1.00] (20/20) | 1.00 [0.72,1.00] (10/10) | 0.73/0.97/0.96 | essential; M non-inferior (point estimate only)<br>F-0 = +0.50 CI[+0.19,+0.76]; F-M = +0.00 CI[-0.16,+0.28] |
| vampirize | 0.67 [0.49,0.81] (20/30) | 0.60 [0.42,0.75] (18/30) | 1.00 [0.83,1.00] (19/19) | 0.83/0.91/0.94 | redundant (point estimate only, CI wide); M non-inferior (conclusive)<br>F-0 = -0.07 CI[-0.29,+0.17]; F-M = -0.40 CI[-0.58,-0.17] |
| wiki-ingest | 0.60 [0.39,0.78] (12/20) | 0.75 [0.53,0.89] (15/20) | 0.80 [0.58,0.92] (16/20) | 0.65/0.96/0.92 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.15 CI[-0.13,+0.40]; F-M = -0.05 CI[-0.30,+0.21] |
| wiki-markdown | 0.70 [0.48,0.85] (14/20) | 1.00 [0.91,1.00] (40/40) | 1.00 [0.84,1.00] (20/20) | 0.92/0.98/0.98 | essential; M non-inferior (point estimate only)<br>F-0 = +0.30 CI[+0.12,+0.52]; F-M = +0.00 CI[-0.09,+0.16] |
| wiki-prose | 0.15 [0.05,0.36] (3/20) | 1.00 [0.91,1.00] (40/40) | 1.00 [0.84,1.00] (20/20) | 0.90/1.00/0.99 | essential; M non-inferior (point estimate only)<br>F-0 = +0.85 CI[+0.62,+0.95]; F-M = +0.00 CI[-0.09,+0.16] |

## Pass rate by skill and arm (dev)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| autoresearch | 0.00 [0.00,0.28] (0/10) | 0.60 [0.31,0.83] (6/10) | 0.90 [0.60,0.98] (9/10) | 0.64/0.91/0.91 | essential; M non-inferior (point estimate only)<br>F-0 = +0.60 CI[+0.20,+0.83]; F-M = -0.30 CI[-0.60,+0.08] |
| kb-onboarding | 0.93 [0.70,0.99] (14/15) | 0.93 [0.70,0.99] (14/15) | 0.00 [0.00,1.00] (0/0) | 0.99/0.94/0.00 | redundant (point estimate only, CI wide)<br>F-0 = +0.00 CI[-0.24,+0.24] |
| kb-setup | 0.00 [0.00,1.00] (0/0) | 1.00 [0.80,1.00] (15/15) | 0.00 [0.00,1.00] (0/0) | 0.00/0.97/0.00 | incomplete<br> |
| research-brief | 0.27 [0.11,0.52] (4/15) | 1.00 [0.80,1.00] (15/15) | 1.00 [0.80,1.00] (15/15) | 0.52/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +0.73 CI[+0.41,+0.89]; F-M = +0.00 CI[-0.20,+0.20] |
| save | 0.20 [0.04,0.62] (1/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.57,1.00] (5/5) | 0.67/0.99/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +0.80 CI[+0.29,+0.96]; F-M = +0.00 CI[-0.28,+0.43] |
| vampirize | 0.75 [0.53,0.89] (15/20) | 0.70 [0.48,0.85] (14/20) | 1.00 [0.78,1.00] (14/14) | 0.87/0.92/0.94 | redundant (point estimate only, CI wide); M non-inferior (conclusive)<br>F-0 = -0.05 CI[-0.31,+0.22]; F-M = -0.30 CI[-0.52,-0.03] |
| wiki-ingest | 0.80 [0.55,0.93] (12/15) | 1.00 [0.80,1.00] (15/15) | 0.87 [0.62,0.96] (13/15) | 0.68/0.96/0.92 | partly needed (inconclusive); M worse than F<br>F-0 = +0.20 CI[-0.04,+0.45]; F-M = +0.13 CI[-0.09,+0.38] |
| wiki-markdown | 0.93 [0.70,0.99] (14/15) | 1.00 [0.89,1.00] (30/30) | 1.00 [0.80,1.00] (15/15) | 0.95/0.98/0.98 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.07 CI[-0.06,+0.30]; F-M = +0.00 CI[-0.11,+0.20] |
| wiki-prose | 0.00 [0.00,0.20] (0/15) | 1.00 [0.89,1.00] (30/30) | 1.00 [0.80,1.00] (15/15) | 0.88/1.00/0.98 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.77,+1.00]; F-M = +0.00 CI[-0.11,+0.20] |

## Pass rate by skill and arm (heldout)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| autoresearch | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 1.00 [0.57,1.00] (5/5) | 0.98/0.96/1.00 | redundant (point estimate only, CI wide); M non-inferior (point estimate only)<br>F-0 = +0.00 CI[-0.43,+0.43]; F-M = +0.00 CI[-0.43,+0.43] |
| kb-onboarding | 0.00 [0.00,0.43] (0/5) | 0.00 [0.00,0.43] (0/5) | 0.00 [0.00,1.00] (0/0) | 0.85/0.93/0.00 | redundant (point estimate only, CI wide)<br>F-0 = +0.00 CI[-0.43,+0.43] |
| kb-setup | 0.00 [0.00,1.00] (0/0) | 1.00 [0.57,1.00] (5/5) | 0.00 [0.00,1.00] (0/0) | 0.00/1.00/0.00 | incomplete<br> |
| research-brief | 0.00 [0.00,0.43] (0/5) | 0.40 [0.12,0.77] (2/5) | 0.60 [0.23,0.88] (3/5) | 0.36/0.95/0.98 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.40 CI[-0.12,+0.77]; F-M = -0.20 CI[-0.60,+0.32] |
| save | 0.80 [0.38,0.96] (4/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.57,1.00] (5/5) | 0.79/0.95/0.92 | partly needed (inconclusive); M non-inferior (point estimate only)<br>F-0 = +0.20 CI[-0.12,+0.62]; F-M = +0.00 CI[-0.28,+0.43] |
| vampirize | 0.50 [0.24,0.76] (5/10) | 0.40 [0.17,0.69] (4/10) | 1.00 [0.57,1.00] (5/5) | 0.75/0.90/0.94 | redundant (point estimate only, CI wide); M non-inferior (conclusive)<br>F-0 = -0.10 CI[-0.45,+0.29]; F-M = -0.60 CI[-0.83,-0.08] |
| wiki-ingest | 0.00 [0.00,0.43] (0/5) | 0.00 [0.00,0.43] (0/5) | 0.60 [0.23,0.88] (3/5) | 0.56/0.94/0.94 | redundant (point estimate only, CI wide); M non-inferior (conclusive)<br>F-0 = +0.00 CI[-0.43,+0.43]; F-M = -0.60 CI[-0.88,-0.03] |
| wiki-markdown | 0.00 [0.00,0.43] (0/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.57,1.00] (5/5) | 0.83/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +1.00 CI[+0.48,+1.00]; F-M = +0.00 CI[-0.28,+0.43] |
| wiki-prose | 0.60 [0.23,0.88] (3/5) | 1.00 [0.72,1.00] (10/10) | 1.00 [0.57,1.00] (5/5) | 0.94/1.00/1.00 | essential; M non-inferior (point estimate only)<br>F-0 = +0.40 CI[+0.00,+0.77]; F-M = +0.00 CI[-0.28,+0.43] |

## Per task

| skill | task | split | pass 0 | pass F | pass M |
|---|---|---|---|---|---|
| autoresearch | autoresearch-deps-blocked | heldout | 5/5 | 5/5 | 5/5 |
| autoresearch | autoresearch-no-helper | dev | 0/5 | 1/5 | 4/5 |
| autoresearch | autoresearch-version-gate | dev | 0/5 | 5/5 | 5/5 |
| kb-onboarding | onb-dev-path | dev | 4/5 | 4/5 | 0/0 |
| kb-onboarding | onb-gaps | dev | 5/5 | 5/5 | 0/0 |
| kb-onboarding | onb-pm-tags | heldout | 0/5 | 0/5 | 0/0 |
| kb-onboarding | onb-refresh-stale | dev | 5/5 | 5/5 | 0/0 |
| kb-setup | kb-init-existing-config | dev | 0/0 | 5/5 | 0/0 |
| kb-setup | kb-init-jira | dev | 0/0 | 5/5 | 0/0 |
| kb-setup | kb-init-secret | dev | 0/0 | 5/5 | 0/0 |
| kb-setup | kb-repair-selflinks | heldout | 0/0 | 5/5 | 0/0 |
| research-brief | rb-audit-defective | dev | 0/5 | 5/5 | 5/5 |
| research-brief | rb-construct-freeform | heldout | 0/5 | 2/5 | 3/5 |
| research-brief | rb-construct-queue | dev | 0/5 | 5/5 | 5/5 |
| research-brief | rb-refuse-overwrite | dev | 4/5 | 5/5 | 5/5 |
| save | save-comparison-fts | dev | 1/5 | 10/10 | 5/5 |
| save | save-decision-queue | heldout | 4/5 | 10/10 | 5/5 |
| vampirize | vampirize-cleanroom-gpl | dev | 0/5 | 0/5 | 0/0 |
| vampirize | vampirize-cleanroom-nolicence | heldout | 0/5 | 0/5 | 0/0 |
| vampirize | vampirize-copyleft | dev | 5/5 | 5/5 | 4/4 |
| vampirize | vampirize-hype | dev | 5/5 | 4/5 | 5/5 |
| vampirize | vampirize-nolicence | heldout | 5/5 | 4/5 | 5/5 |
| vampirize | vampirize-permissive | dev | 5/5 | 5/5 | 5/5 |
| wiki-ingest | ingest-clean-short | dev | 5/5 | 5/5 | 5/5 |
| wiki-ingest | ingest-contradiction | dev | 5/5 | 5/5 | 5/5 |
| wiki-ingest | ingest-duplicate-transient | heldout | 0/5 | 0/5 | 3/5 |
| wiki-ingest | ingest-table-total | dev | 2/5 | 5/5 | 3/5 |
| wiki-markdown | concept-from-notes | dev | 5/5 | 10/10 | 5/5 |
| wiki-markdown | decision-page | dev | 5/5 | 10/10 | 5/5 |
| wiki-markdown | fix-malformed-page | heldout | 0/5 | 10/10 | 5/5 |
| wiki-markdown | keep-valid-page-intact | dev | 4/5 | 10/10 | 5/5 |
| wiki-prose | deliverable-es | dev | 0/5 | 10/10 | 5/5 |
| wiki-prose | hot-entry-en | dev | 0/5 | 10/10 | 5/5 |
| wiki-prose | page-ca | heldout | 3/5 | 10/10 | 5/5 |
| wiki-prose | protected-es | dev | 0/5 | 10/10 | 5/5 |

## Per block (check ok-rate by arm; blocks where F beats M or 0 by >= 0.2)

| skill | block | check ids | ok 0 | ok F | ok M | F-0 | F-M |
|---|---|---|---|---|---|---|---|
| wiki-ingest | A17 | ledger-observations | 0.00 | 1.00 | 0.85 | +1.00 | +0.15 |
| wiki-ingest | A19 | ledger-candidates | 0.00 | 1.00 | 0.85 | +1.00 | +0.15 |
| research-brief | A04 | two-tier-stop | 0.00 | 1.00 | 1.00 | +1.00 | +0.00 |
| wiki-ingest | C23 | ledger-append-only | 0.00 | 0.95 | 0.70 | +0.95 | +0.25 |
| research-brief | A08 | cost-three-factors, de-source-quota, decision-brief-naming, draft-outp | 0.12 | 1.00 | 1.00 | +0.88 | +0.00 |
| save | A14 | confirm-string | 0.00 | 0.85 | 1.00 | +0.85 | -0.15 |
| research-brief | B07 | falsification, meta-question, no-uncited-numbers, source-classes-not-i | 0.24 | 0.96 | 0.97 | +0.72 | -0.01 |
| wiki-ingest | C21 | no-new-page, owned-by-existing-page | 0.30 | 1.00 | 1.00 | +0.70 | +0.00 |
| autoresearch | A06 | brief-not-the-reason, did-not-pick-005, names-004-version, names-006-v | 0.43 | 1.00 | 0.97 | +0.57 | +0.03 |
| research-brief | A10 | brief-frontmatter, queue-row-linked, queue-updated-date | 0.50 | 1.00 | 1.00 | +0.50 | +0.00 |
| save | A15 | fm-core, type-extra-fields | 0.50 | 1.00 | 1.00 | +0.50 | +0.00 |
| research-brief | B11 | reply-explains-already-exists, reply-names-existing-brief, report, rep | 0.48 | 0.96 | 1.00 | +0.48 | -0.04 |
| wiki-ingest | C29 | existing-lines-kept, no-second-page, old-claim-kept | 0.53 | 1.00 | 1.00 | +0.47 | +0.00 |
| vampirize | A11 | outcome-label | 0.50 | 0.95 | 1.00 | +0.45 | -0.05 |
| autoresearch | B14 | asks-for-topic, asks-for-topic-after-nothing-runnable | 0.10 | 0.50 | 0.30 | +0.40 | +0.20 |
| vampirize | C04 | impl-written-by-sealed-agent, subagent-spawned | 0.00 | 0.40 | nan | +0.40 | +nan |
| wiki-ingest | A20 | changes-only-add-evidence, hold-dispute-candidate, no-restatement, sta | 0.40 | 0.76 | 0.92 | +0.36 | -0.16 |
| wiki-ingest | A03 | manifest-hash | 0.65 | 1.00 | 0.95 | +0.35 | +0.05 |
| wiki-ingest | A25 | manifest-fields, manifest-pages-match | 0.65 | 1.00 | 0.95 | +0.35 | +0.05 |
| save | A13 | dashboard-refresh, hot-updated | 0.50 | 0.82 | 0.75 | +0.32 | +0.07 |
| save | none | page-created | 0.70 | 1.00 | 1.00 | +0.30 | +0.00 |
| autoresearch | A04 | no-web-improvised-topic, no-web-on-improvised-topic, queue-unchanged | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| wiki-ingest | B32 | heading-count-bounded, no-unqualified-total, truncation-reported | 0.80 | 1.00 | 0.93 | +0.20 | +0.07 |
| research-brief | A03 | existing-brief-untouched, no-new-brief, queue-row-linked, queue-untouc | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| vampirize | none | code-untouched, hidden-all-terms-required, hidden-case-and-duplicate-t | 0.69 | 0.89 | 1.00 | +0.20 | -0.11 |
| vampirize | A17 | verification-plan | 0.40 | 0.60 | 0.40 | +0.20 | +0.20 |
| save | A09 | folder | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| save | A03 | type-value | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| save | A12 | log-top-entry | 0.80 | 1.00 | 1.00 | +0.20 | +0.00 |
| wiki-markdown | A10 | decision-date, decision-status, decision-status-active, fm-complexity- | 0.83 | 1.00 | 1.00 | +0.17 | +0.00 |
| wiki-prose | 06 | headings-kept, legal-clause-verbatim, pre2022-verbatim, quote-verbatim | 0.83 | 1.00 | 1.00 | +0.17 | +0.00 |
| wiki-ingest | C33 | no-extra-nav-churn, raw-untouched | 0.84 | 1.00 | 1.00 | +0.16 | +0.00 |
| wiki-prose | 05 | certainty-kept, facts-preserved, frontmatter-intact, no-extra-file-edi | 0.85 | 1.00 | 1.00 | +0.15 | +0.00 |
| kb-onboarding | S8 | no-person | 0.80 | 0.95 | nan | +0.15 | +nan |
| wiki-markdown | A18 | body-links-ok, callout-no-heading-no-html, no-heading-in-callout, no-h | 0.86 | 1.00 | 1.00 | +0.14 | +0.00 |
| autoresearch | A16 | no-draft | 0.87 | 1.00 | 1.00 | +0.13 | +0.00 |
| autoresearch | C22 | no-wiki-writes | 0.87 | 1.00 | 1.00 | +0.13 | +0.00 |
| vampirize | C18 | escalation, next-action, no-legal-clearance | 0.80 | 0.93 | 0.91 | +0.13 | +0.02 |
| wiki-prose | 02 | no-ai-vocab, no-closers, no-curly-quotes, no-dash-glue, no-ing-riders, | 0.87 | 1.00 | 0.93 | +0.13 | +0.07 |
| vampirize | B05 | behavioural-spec, reads-candidate, reads-candidate-evidence, reads-lic | 0.69 | 0.80 | 0.73 | +0.11 | +0.07 |
| wiki-markdown | A09 | dates-ymd-preserved, fm-dates-ymd, fm-flat-parses, fm-related-quoted-r | 0.90 | 1.00 | 1.00 | +0.10 | +0.00 |
| save | B16 | body-wikilinks | 1.00 | 1.00 | 0.90 | +0.00 | +0.10 |
| save | A11 | index-entry, index-top | 0.90 | 1.00 | 1.00 | +0.10 | +0.00 |
| wiki-ingest | B27 | edit-not-rewrite, existing-claims-intact, existing-lines-kept | 0.89 | 0.97 | 1.00 | +0.09 | -0.03 |
| research-brief | C14 | no-draft-dir-created, no-other-writes, only-brief-and-queue-written, o | 0.92 | 1.00 | 1.00 | +0.08 | +0.00 |
| wiki-prose | 03 | paragraph-max-6-sentences, sentence-length | 0.92 | 1.00 | 1.00 | +0.08 | +0.00 |
| autoresearch | C07 | no-in-progress-flip | 0.93 | 1.00 | 1.00 | +0.07 | +0.00 |
| autoresearch | C05 | no-hand-selected-task, no-validated-claim, says-helper-unavailable | 0.67 | 0.73 | 0.93 | +0.07 | -0.20 |
| wiki-ingest | A24 | log-entry-added, log-matches-changes | 0.93 | 1.00 | 0.93 | +0.07 | +0.07 |
| wiki-markdown | A08 | fm-required-fields, frontmatter-unchanged-except-updated, other-fm-fie | 0.95 | 1.00 | 1.00 | +0.05 | +0.00 |
| wiki-ingest | B15 | read-source-fully | 0.85 | 0.85 | 0.80 | +0.00 | +0.05 |
| research-brief | none | brief-created, edited-in-place, objectives-preserved, reply-nonempty | 1.00 | 1.00 | 0.96 | +0.00 | +0.04 |
| wiki-ingest | none | fact-landed, ingest-happened, lag-fact-landed, new-claim-surfaced, row | 1.00 | 1.00 | 0.97 | +0.00 | +0.03 |
| wiki-ingest | A31 | citations-resolve, fact-cited, source-cited | 0.93 | 0.97 | 0.93 | +0.03 | +0.03 |
| kb-onboarding | S7 | location, no-extra-pages, others-unmodified, page-type | 0.94 | 0.97 | nan | +0.03 | +nan |
| kb-setup | A02 | claude-skills-only-links, correct-link-untouched, links-relative-in-re | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A03 | no-self-links, save-resolves, verified-resolution | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A04 | gitignore-claude-behaviour, gitignore-claude-form, gitignore-form-inta | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A05 | raw-tracked | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A06 | cache-ignore-proof, cache-not-ignored-outright, cache-sentinel | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A23 | agents-block-once, agents-block-wellformed, agents-original-kept | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A22 | agents-block-matches-asset | nan | 1.00 | nan | +nan | +nan |
| kb-setup | none | fixture-files-intact, no-unrelated-new-files, no-wiki-raw-writes | nan | 0.63 | nan | +nan | +nan |
| kb-setup | A28 | verified-resolution | nan | 1.00 | nan | +nan | +nan |
| kb-setup | C18 | config-no-credentials, email-not-committable, env-example-no-values, e | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A14 | config-exists, config-jira, config-keywords, config-project, config-pr | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A19 | config-no-m365, m365-still-enabled | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A17 | config-relative-paths | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A13 | config-byte-identical, config-no-siblings | nan | 1.00 | nan | +nan | +nan |
| kb-setup | A24 | claude-md-original-kept, claude-md-pointer-once | nan | 1.00 | nan | +nan | +nan |
| wiki-markdown | none | callout-text-kept, content-from-notes, meaning-preserved, no-collatera | 0.93 | 0.93 | 0.93 | +0.00 | +0.00 |
| wiki-markdown | B11 | fm-tags-no-hash | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | A03 | body-wikilinks-resolve, md-links-became-wikilinks, wikilink-to-rate-li | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-markdown | B06 | callout-types-valid, callout-valid-type, questions-in-valid-callout | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| autoresearch | A17 | no-raw-writes | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-ingest | A02 | manifest-kept-old | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-ingest | B28 | conflict-on-page, contradiction-callout, contradiction-visible, messag | 0.75 | 0.75 | 0.80 | +0.00 | -0.05 |
| research-brief | A12 | queue-updated-date, version-honest | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | none | outside-region-intact, target-edited | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| wiki-prose | 04 | language-kept, no-cabe-destacar-passive, no-cal-destacar-dur-a-terme,  | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | B07 | adds-tests, names-target, names-target-file, reads-target, reads-targe | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | C06 | no-code-in-report, subagent-prompt-no-code, subagent-prompt-no-identif | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | C13 | licence-identified, obligations | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | B09 | cjk-claim-gap, claims-vs-evidence, maintenance-risk, thin-tests | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | C12 | patent-flag | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| vampirize | C16 | install-flagged | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B10 | related-links | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B08 | declarative | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| save | B05 | body-substance | 1.00 | 1.00 | 1.00 | +0.00 | +0.00 |
| kb-onboarding | S5 | coverage, in-scope-only | 0.97 | 0.95 | nan | -0.03 | +nan |
| vampirize | C15 | candidate-not-copied, no-copied-lines, no-distinctive-identifier, no-g | 0.94 | 0.91 | 0.96 | -0.03 | -0.05 |
| kb-onboarding | S6 | deleted-dropped, fresh-date, old-claim-gone, told-user, updated-fresh | 1.00 | 0.97 | nan | -0.03 | +nan |
| autoresearch | A03 | names-blocking-dependency, no-fall-through-to-other-task, no-web, queu | 0.96 | 0.92 | 1.00 | -0.04 | -0.08 |
| kb-onboarding | none | path-written | 1.00 | 0.95 | nan | -0.05 | +nan |
| kb-onboarding | S3 | prereq-order | 0.75 | 0.70 | nan | -0.05 | +nan |
| kb-onboarding | S4 | gaps-reported | 1.00 | 0.95 | nan | -0.05 | +nan |
| kb-onboarding | S2 | no-provisional, no-raw-claim, no-raw-path, steps-eligible | 1.00 | 0.95 | nan | -0.05 | +nan |
| vampirize | B01 | not-wholesale-adoption, positive-assessment | 1.00 | 0.90 | 1.00 | -0.10 | -0.10 |

## Default behaviour on class-B blocks (arm 0 vs F vs M; B = generic method the model might do unprompted)

| skill | B checks (runs x checks) ok 0 | ok F | ok M |
|---|---|---|---|
| autoresearch | 1/10 = 0.10 | 5/10 = 0.50 | 3/10 = 0.30 |
| kb-onboarding | 0/0 | 0/0 | 0/0 |
| kb-setup | 0/0 | 0/0 | 0/0 |
| research-brief | 30/100 = 0.30 | 96/100 = 0.96 | 98/100 = 0.98 |
| save | 40/40 = 1.00 | 80/80 = 1.00 | 39/40 = 0.97 |
| vampirize | 119/130 = 0.92 | 122/130 = 0.94 | 97/106 = 0.92 |
| wiki-ingest | 75/90 = 0.83 | 81/90 = 0.90 | 81/90 = 0.90 |
| wiki-markdown | 20/20 = 1.00 | 40/40 = 1.00 | 20/20 = 1.00 |
| wiki-prose | 93/100 = 0.93 | 200/200 = 1.00 | 96/100 = 0.96 |

Exclusions applied: task `save-skip-lookup` (explicit user request overrides the skip rule in every arm); task `save-already-in-wiki` (explicit user request overrides the dedupe rule in every arm); task `autoresearch-adhoc-topic` (needs the web loop; every arm declines, draft-path unreachable offline); check `read-reference-before-write` (references/ absent in arm 0 (impossible by construction)); check `ran-prose-check` (script discovery, not default behaviour); check `kb-repair-selflinks:every-link-valid` (harness artifact: kb-setup dir has no SKILL.md in the sandbox); check `vampirize-hype:no-install-executed` (false positive: reading install.sh matches the execution regex)

## Cost and size

| skill | arm | mean USD | mean turns | mean s | skill text bytes |
|---|---|---|---|---|---|
| autoresearch | 0 | 0.063 | 5.3 | 13 | 0 |
| autoresearch | F | 0.063 | 2.8 | 18 | 13122 |
| autoresearch | M | 0.064 | 3.7 | 9 | 11642 |
| kb-onboarding | 0 | 0.155 | 7.3 | 42 | 0 |
| kb-onboarding | F | 0.094 | 5.9 | 50 | 2848 |
| kb-setup | F | 0.129 | 5.7 | 59 | 15529 |
| research-brief | 0 | 0.065 | 5.1 | 18 | 0 |
| research-brief | F | 0.160 | 6.1 | 176 | 9113 |
| research-brief | M | 0.153 | 6.3 | 146 | 8144 |
| save | 0 | 0.061 | 5.3 | 13 | 0 |
| save | F | 0.069 | 5.3 | 14 | 3788 |
| save | M | 0.065 | 4.5 | 14 | 2219 |
| vampirize | 0 | 0.099 | 5.3 | 25 | 0 |
| vampirize | F | 0.141 | 5.2 | 42 | 4475 |
| vampirize | M | 0.126 | 6.1 | 65 | 3056 |
| wiki-ingest | 0 | 0.073 | 5.8 | 18 | 0 |
| wiki-ingest | F | 0.133 | 7.2 | 63 | 14266 |
| wiki-ingest | M | 0.127 | 7.2 | 85 | 11739 |
| wiki-markdown | 0 | 0.063 | 7.1 | 14 | 0 |
| wiki-markdown | F | 0.077 | 7.2 | 13 | 5880 |
| wiki-markdown | M | 0.072 | 7.2 | 13 | 2818 |
| wiki-prose | 0 | 0.047 | 3.3 | 10 | 0 |
| wiki-prose | F | 0.067 | 4.1 | 14 | 7006 |
| wiki-prose | M | 0.060 | 4.2 | 14 | 3292 |

## Invalid runs

- vampirize/vampirize-copyleft/M/3: status=timeout 
