# AGENTS.md — Conventions for agents working in `kb-skills`

This repo is the upstream source of truth for the knowledge-base skills. Projects
consume copies; changes that benefit every project belong here.

## Layout rules

- One skill per directory under `skills/`: `skills/<skill>/SKILL.md` plus whatever the
  skill owns (`scripts/`, `references/`). **Scripts are colocated with the skill
  that owns them** — a skill copied on its own into a project stays functional.
  No shared import module between skills; a helper that more than one skill
  needs gets inlined, not imported (precedent: `wiki-lint/scripts/run-lint.py`).
- **SKILL.md budget: 5,000 tokens / 500 lines, enforced by
  `tests/test_skill_budget.py`.** The test measures bytes (18,000) because the
  suite is stdlib-only and `tiktoken` is not stdlib; on this corpus the mean is
  4.01 bytes/token and the densest skill is 3.66, so the byte cap cannot pass a
  skill over the token budget. Over budget means move detail into a
  `references/` file the skill reads explicitly — not shorten the body.
- SKILL.md frontmatter: `name`, `description` with trigger phrases in English
  (the fleet's common language; non-English trigger phrases are additive, never
  the only description), optional `argument-hint`, and `allowed-tools` as a
  **space-separated** list when the skill restricts tools. Body: terse,
  imperative, commands first, rationale only where a future agent would
  otherwise break something.

## Hard rules

1. **Vault-root resolution**: scripts walk up for `wiki/` AND `.git`, and reject
   a `wiki/` that contains `SKILL.md` (that is a skill directory, not a vault) —
   never count `.parent` levels. Walk **cwd first, then `__file__`**: a script
   run from a project resolves that project even when it lives in another repo.
   There is no `wiki/`-only fallback: resolving to the wrong root fails
   silently, which is worse than failing loudly.
2. **Nothing project-specific in skill code**: models, endpoints, paths and
   watch lists come from `kb-config.yaml` at the vault root, with boring
   defaults. Copy `kb-config.example.yaml` when adding a section, and keep
   credentials in env/`.env.local`, never in config. Scripts do **not** read
   model/endpoint env vars directly: to drive a value from the environment,
   reference it from `kb-config.yaml` with a `${VAR:-default}` macro
   (`default` when `VAR` is unset or empty). Bare `${VAR}` expands to an empty
   string when unset: `wiki-search` treats that as unset, `code-search` rejects
   an empty model/endpoint — prefer the `:-default` form. Scripts load
   vault-root `.env` then `.env.local` at startup to
   supply macro values (process env wins, later file wins; the loader and the
   macro expander are inlined per skill, never imported — precedent:
   `load_config` in `kb-jira-sync`). Copy `.env.example` when wiring a vault.
   Precedence overall: CLI flag > kb-config value (macro-expanded) > built-in
   default. Direct env reads are limited to credentials and operational
   switches (`WIKI_SEM_NO_FTS5`, `KM_VAULT_PATH`).
3. **Gates must fail**: before trusting any lint/gate, inject a fault and
   confirm a non-zero exit. A gate that has never failed has never been tested.
4. **Python stdlib only** for the wiki tooling (urllib, json, sqlite3, hashlib,
   argparse, re). PyYAML is acceptable only for reading `kb-config.yaml`, with
   the install command in the error message (precedent: `kb-jira-sync`).
5. **Never write `wiki/**` or `.raw/**`** from analysis tooling. Derived state
   (indexes, mirrors, scan state) goes to `.cache/` — it is a cache and must be
   deletable at any time. Two deliberate exceptions, both content-producing
   pipelines rather than derived state: the acquirers (`kb-jira-sync`,
   `kb-m365-fetch`, `kb-gmail-fetch`, `doc-pipeline`) write fetched/rendered
   source into `.raw/`, and `run-lint.py` writes its human-readable report to
   `wiki/meta/` (suppress with `--no-report`). Nothing else writes those trees.

## System One decision endpoints (wiki-vetting, wiki-git-ingest)

- `questions` is a **record keyed by question id**, never an array; array
  bodies fail with a misleading JSON parse error.
- Instructions must name the item they judge (`Consider ONLY claim [cN]`) —
  question keys never reach the model, so unnamed questions smear answers
  across items (observed: every claim "sensitive" at p≈0.97).
- Event-type claims (releases, commits) take `skip_grounded` + `source`: the
  feed is the provenance, not a quote. Content claims keep the full axes.
- Caps: 64 questions per request, 64 KiB body, batch ≤16 claims.
- The default decision model is `pplx-decider:27b-q4_K_M`: the only one measured
  both safe (0/10 unsupported accepted) and usable batched. It is a custom GGUF
  on the endpoint host, **not** in the public Ollama registry — never swap the
  default for a pullable but unsafe model (`clef-flash:9b` accepts 2/10).
  An unknown model tag answers `404`, not `400`; `wiki-vet.py` names the model.

## Embeddings (wiki-search)

Index at `.cache/wiki-search/index.db` is derived: deleting it must always be
safe. Model/endpoint come from `kb-config.yaml` (`wiki_search`, falling back
per key to `embeddings`), defaults `bge-m3` at `http://127.0.0.1:11434`. The
example config wires them to the environment with
`${WIKI_SEM_MODEL:-bge-m3}` / `${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}`;
without those macros in the vault's config, exporting the variables changes
nothing. Embedding dimensions read from
SQLite `meta` come back as **strings** — cast before comparing (this bug
survived one fix; it had two call sites).

## Measurement notes worth keeping

- Ollama 0.40.1 serves `/v1/systemone` **natively** for models tagged with the
  `decision` capability (full noul/choice/score wire contract; `answers.<qid>.noul`,
  echo of `model`, `usage` block). Verified end-to-end with `wiki-vet.py` against a
  live server on 2026-10-11 — no special middleware needed. Two sharp edges:
  decision-capability models refuse `/api/chat` (400 "does not support chat"), and
  an unknown model tag in the payload yields a misleading 404, not a 400.
- The official `langchain-typesafe` SDK (LangChain partner) works against the same
  endpoint, but `model=` must be passed explicitly — its default `jev-latest` 404s
  and only `TYPESAFE_API_KEY`/`TYPESAFE_BASE_URL` env vars exist.
- System One prefill on an iGPU costs ~1.4 s per 1k state tokens; keep states
  small (≤6k tokens) or requests blow both the client timeout and the host
  agent's context-handler limit.
- A 35-page vault re-embeds from scratch in ~6 s; incremental rebuilds are
  sub-second. Do not build caching layers on top of the index.

## When porting from project forks

Scripts developed inside a project (e.g. `scripts/wiki_*.py`) arrive assuming
`parent.parent` is the vault root and hardcoded local models. Porting means:
root walk (cwd-first), env/config-driven settings, and re-verification **from
the repo against a real vault** before committing — syntax-checking is not
porting.
