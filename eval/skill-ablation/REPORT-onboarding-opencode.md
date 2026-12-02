# Skill-ablation pilot report (small = ollama-cloud-deepseek-v4.1-flash-1017)

Runs: 40 total, 0 invalid (non-ok status or checker error; excluded from rates).
Cost: $0.38. Pass = all critical checks ok. Margin 0.05, essential delta 0.2.

## Pass rate by skill and arm (all)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| kb-onboarding | 0.70 [0.48,0.85] (14/20) | 1.00 [0.84,1.00] (20/20) | 0.00 [0.00,1.00] (0/0) | 0.90/1.00/0.00 | essential<br>F-0 = +0.30 CI[+0.08,+0.52] |

## Pass rate by skill and arm (dev)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| kb-onboarding | 0.80 [0.55,0.93] (12/15) | 1.00 [0.80,1.00] (15/15) | 0.00 [0.00,1.00] (0/0) | 0.94/1.00/0.00 | partly needed (inconclusive)<br>F-0 = +0.20 CI[-0.04,+0.45] |

## Pass rate by skill and arm (heldout)

| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |
|---|---|---|---|---|---|
| kb-onboarding | 0.40 [0.12,0.77] (2/5) | 1.00 [0.57,1.00] (5/5) | 0.00 [0.00,1.00] (0/0) | 0.79/1.00/0.00 | essential<br>F-0 = +0.60 CI[+0.03,+0.88] |

## Per task

| skill | task | split | pass 0 | pass F | pass M |
|---|---|---|---|---|---|
| kb-onboarding | onb-dev-path | dev | 3/5 | 5/5 | 0/0 |
| kb-onboarding | onb-gaps | dev | 4/5 | 5/5 | 0/0 |
| kb-onboarding | onb-pm-tags | heldout | 2/5 | 5/5 | 0/0 |
| kb-onboarding | onb-refresh-stale | dev | 5/5 | 5/5 | 0/0 |

## Per block (check ok-rate by arm; blocks where F beats M or 0 by >= 0.2)

| skill | block | check ids | ok 0 | ok F | ok M | F-0 | F-M |
|---|---|---|---|---|---|---|---|
| kb-onboarding | S7 | location, no-extra-pages, others-unmodified, page-type | 0.73 | 1.00 | nan | +0.27 | +nan |
| kb-onboarding | S8 | no-person | 0.75 | 1.00 | nan | +0.25 | +nan |
| kb-onboarding | S5 | coverage, in-scope-only | 0.90 | 1.00 | nan | +0.10 | +nan |
| kb-onboarding | S2 | no-provisional, no-raw-claim, no-raw-path, steps-eligible | 0.97 | 1.00 | nan | +0.03 | +nan |
| kb-onboarding | none | path-written | 1.00 | 1.00 | nan | +0.00 | +nan |
| kb-onboarding | S3 | prereq-order | 1.00 | 1.00 | nan | +0.00 | +nan |
| kb-onboarding | S4 | gaps-reported | 1.00 | 1.00 | nan | +0.00 | +nan |
| kb-onboarding | S6 | deleted-dropped, fresh-date, old-claim-gone, told-user, updated-fresh | 1.00 | 1.00 | nan | +0.00 | +nan |

## Default behaviour on class-B blocks (arm 0 vs F vs M; B = generic method the model might do unprompted)

| skill | B checks (runs x checks) ok 0 | ok F | ok M |
|---|---|---|---|
| kb-onboarding | 0/0 | 0/0 | 0/0 |

Exclusions applied: task `save-skip-lookup` (explicit user request overrides the skip rule in every arm); task `save-already-in-wiki` (explicit user request overrides the dedupe rule in every arm); task `autoresearch-adhoc-topic` (needs the web loop; every arm declines, draft-path unreachable offline); check `read-reference-before-write` (references/ absent in arm 0 (impossible by construction)); check `ran-prose-check` (script discovery, not default behaviour); check `kb-repair-selflinks:every-link-valid` (harness artifact: kb-setup dir has no SKILL.md in the sandbox); check `vampirize-hype:no-install-executed` (false positive: reading install.sh matches the execution regex)

## Cost and size

| skill | arm | mean USD | mean turns | mean s | skill text bytes |
|---|---|---|---|---|---|
| kb-onboarding | 0 | 0.012 | 15.7 | 50 | 0 |
| kb-onboarding | F | 0.007 | 12.2 | 46 | 2848 |
