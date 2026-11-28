---
name: wiki-prose
description: "Write wiki prose without AI tells, in English, Spanish or Catalan: rewrite agent-sounding pages, log and hot entries, deliverables and answers into plain, human prose (STE-80 structure). Triggers on: humanize wiki text, remove AI writing, de-AI, sounds robotic, simplify prose, ASD-STE100, STE, tightened deliverable, passiu, gerundis, «cabe destacar», «cal destacar», treure l'estil IA, passiu perifràstic. For markdown syntax (wikilinks, callouts, frontmatter) use wiki-markdown; this skill owns the words."
allowed-tools: Read Write Edit Glob Grep Bash
---

# wiki-prose: prose without AI tells

Vault pages, `log.md` entries, `hot.md` bullets and deliverables are mostly
agent-written. This skill rewrites that prose so a careful person could have
written it, and checks drafts deterministically.

Two passes. Pass 1 removes AI tells: run the checker below and fix what it
flags. Use straight quotes only (no curly quotes) and no em dashes. Pass 2
rebuilds sentence structure the way ASD-STE100 does, softened to 80%.

## Pass 2: STE-80 structure

| S | Rule |
|---|---|
| S1 | One idea per sentence; one action per step. |
| S2 | Instructions ≤ 20 words, descriptions ≤ 25; a number with its unit is one word. |
| S3 | Condition first, then the command. |
| S4 | Keep articles and the verb; fragments only in tables and headings. |
| S5 | Sequences and options become vertical lists; number steps. |
| S6 | Active voice; name who acts. |
| S7 | Simple tenses: present, past, "will"/"farà", imperative. |
| S8 | Action in the verb ("decide", not "take a decision"); no gerund chains. |
| S9 | Honest modals; keep the source's certainty ("pot fallar" never becomes "falla"). |
| S10 | Plain words, one meaning each. |
| S11 | One term per thing; no synonym rotation. |
| S12 | Three nouns in a row at most. |
| S13 | One topic per paragraph, ≤ 6 sentences, topic first. |
| S14 | Warnings before the step they protect. |
| S15 | No semicolons; no dashes. |

## Fidelity rules (non-negotiable)

Wiki prose carries claims. The rewrite must not change them.

- List the facts first (claims, numbers, names, dates, quotes, certainty).
- An added or lost fact is an error; compare against the list at the end.
- Keep certainty at its strength; keep numbers, names and identifiers exact.
- Never touch: wikilinks and their targets, code, commands, paths, URLs,
  frontmatter, citations `^[...]`, tables' data cells.
- Flag contradictions in a note; do not resolve them silently.

## When not to act

Quotes, titles, names, and pre-2022 text. Fiction and brand copy: tell removal only.
Legal or contractual deliverable sections: offer a plain summary beside them,
never rewrite the normative text. A writing sample from the user overrides the
style defaults, not the fidelity rules.

## Checker

`scripts/prose_check.py` — deterministic, stdlib, EN/ES/CA. Finds places to
look at; it is not an AI detector.

```bash
python3 .agents/skills/wiki-prose/scripts/prose_check.py wiki/hot.md
python3 .agents/skills/wiki-prose/scripts/prose_check.py --max-words 30 wiki/log.md
```

Use it on drafts and on pages you are about to edit; findings are hints, and a
page may keep a "finding" when the sentence earns it (a real list of three, a
quoted slop example).

`scripts/spell_probe.py` — spell_probe, the orthography companion of
prose_check: detect-only, never rewrites. It runs the **system** hunspell
(`-l` unknown-word list) over the prose, with every protected fragment
removed before detection: fenced and inline code, wikilinks, markdown links,
`^[...]` citations, callouts, URLs, e-mail, paths and digit-bearing tokens
never reach the dictionary, so they cannot produce findings. Frontmatter is
skipped; language is declared (CLI `--lang`, then frontmatter `lang:`, then
default `ca`) — never detected. A per-vault glossary of project terms lives
under `.cache/spell-probe/glossary-<lang>.txt`. Hunspell and its LGPL/GPL
dictionaries are never bundled; a missing binary or dictionary exits 2 with
an explicit message — never a silent pass. The agent applies corrections
with the diff in view; this probe only points.

```bash
python3 .agents/skills/wiki-prose/scripts/spell_probe.py --lang ca wiki/hot.md
python3 .agents/skills/wiki-prose/scripts/spell_probe.py --lang ca --json wiki/entities/x.md
```

