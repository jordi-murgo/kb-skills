# kb-skills

Reusable agent skills for building project knowledge bases from sources, code,
research and day-to-day work. Instead of keeping everything in chat or blindly
adding documents to a vector index, each project gets a readable wiki with
source citations, searchable recent observations, explicit decisions about what
becomes durable knowledge, and checks that can fail.

This repository is the upstream source of truth. Projects copy selected skills
into `.agents/skills/`; project-specific adaptations live in those copies, while
improvements useful to every project belong here. Start with
[`kb-setup`](skills/kb-setup/SKILL.md) and the complete skill/configuration reference
in [`kb-config.example.yaml`](kb-config.example.yaml).

## Why these skills work together

```mermaid
flowchart TD
    A["Sources and research"] --> B[".raw/ · cited source evidence"]
    B --> C[".cache/ · provisional observations"]
    C --> D["Compare with existing knowledge; vet claims"]
    D --> E{"Consolidation decision"}
    E -->|"Merge, update or promote"| F["wiki/ · canonical knowledge"]
    E -->|"Recent-only or unresolved dispute"| G["Keep provisional; label uncertainty"]
    E -->|"Reject or no-op"| H["No canonical change"]
    C --> I["Search recent observations"]
    F --> J["Search canonical pages"]
    G --> I
    I --> K["Answer with scope and citations"]
    J --> K
    F --> L["Lint, review and publish"]
```

- **Evidence before synthesis.** Source files, hashes, exact quotes and line
  citations let a reader inspect why a page says something. A newly fetched
  item need not create a new wiki page; corroboration can add evidence to an
  existing one, and duplicates can leave canonical pages unchanged.
- **Freshness without false authority.** Recent observations are available
  before consolidation, but searches label them separately from canonical
  pages. Git-based checks flag claims that may be stale; contradictory claims
  remain visible until their dates, scope and evidence are reconciled.
- **Retrieval with limits.** `wiki-search` combines lexical and embedding
  retrieval with an explicit recent scope, reads underlying evidence for
  answers, and abstains from totals when a source table is incomplete.
  `code-search` uses a separate index and model configuration for source code.
- **Task-specific models, not one model for everything.** Configured embedding
  models retrieve wiki pages and source code; a separate decision model scores
  claims for routing. Each can use a self-hosted or remote endpoint. The model
  proposes candidates or scores—not evidence, approval or a final verdict.
- **Controls that expose failure.** Ingestion routes unsupported or sensitive
  claims away from promotion; lifecycle and lint checks report missing evidence
  and broken structure. Canonical application is postcondition-gated, and
  high-risk promotions/disputes require an independent fresh-context
  verification record. Research briefs, document conversion and publication
  have explicit review or dry-run steps. Agents still have to inspect evidence:
  a model verdict, passing test or scanner score is not a security certificate.
- **Portable across projects.** Each skill owns its scripts and references.
  Project paths, watched repositories and model endpoints come from vault
  configuration; indexes and ledgers stay under disposable `.cache/`. The
  vault remains Markdown and Git, not a separate knowledge service.

**Practical advantage:** a team can ask what it knows *now*, trace the answer
to sources, see unresolved gaps, and carry the same procedures into another
project. The value is the chain of evidence, decisions and maintenance—not a
claim that more pages or a higher model score automatically mean better answers.

## Choose a skill

The groups below cover all 25 root skills. Pick the job you need; the linked
`SKILL.md` is the detailed contract, including commands, prerequisites and
limits. For the full configurable inventory, see
[`kb-config.example.yaml`](kb-config.example.yaml).

### Set up and acquire evidence

| Skill | What it does | When to use it / boundary |
|---|---|---|
| [`kb-setup`](skills/kb-setup/SKILL.md) | Installs the vault skill layout, config and gates, then reports missing tools and credentials (`doctor`). | Bootstrap or repair a project KB; it wires state-maintenance instructions, not project goals. |
| [`wiki`](skills/wiki/SKILL.md) | Defines the canonical wiki structure, navigation and hot/project-state views. | Scaffold or maintain the vault; sourced claims still pass through ingestion. |
| [`kb-jira-sync`](skills/kb-jira-sync/SKILL.md) | Fetches Jira issues into `.raw/jira/` for a separate wiki reconciliation. | Refresh ticket evidence; the import does not silently rewrite issue pages. |
| [`kb-m365-fetch`](skills/kb-m365-fetch/SKILL.md) | Fetches corporate mail, Teams and optional SharePoint material with Graph. | Capture corporate context via delegated read-only Graph scopes; scopes needing admin consent stay off by default. |
| [`kb-gmail-fetch`](skills/kb-gmail-fetch/SKILL.md) | Fetches selected personal Gmail messages with bounded search. | Supplement, never replace, corporate mail; a distinct OAuth identity and source. |
| [`doc-pipeline`](skills/doc-pipeline/SKILL.md) | Converts Office/PDF/HTML sources to reviewed, ingest-ready Markdown. | Convert first, annotate fidelity concerns and obtain approval; it does not ingest wiki pages. |
| [`ego-browser-research`](skills/ego-browser-research/SKILL.md) | Captures rendered or session-bound web evidence with Ego Browser. | Use when static fetch is insufficient; authentication stays with the user. |

### Turn observations into knowledge

| Skill | What it does | When to use it / boundary |
|---|---|---|
| [`wiki-ingest`](skills/wiki-ingest/SKILL.md) | Records cited atomic observations, compares them with existing knowledge and routes candidates. | Ingest a file, URL, image or batch; zero new pages is a valid result. |
| [`wiki-vetting`](skills/wiki-vetting/SKILL.md) | Scores groundedness, durability, duplication and sensitivity; audits page lifecycle. | Triage a claim for review or routing; scores do not replace reading its quote and source. |
| [`wiki-consolidate`](skills/wiki-consolidate/SKILL.md) | Merges evidence, updates owners, holds disputes or promotes candidates. | Review provisional knowledge; append decisions and change canonical pages only when justified. |
| [`wiki-markdown`](skills/wiki-markdown/SKILL.md) | Defines wiki frontmatter, links, embeds and page syntax. | Write pages consistently; not a source-checking tool. |
| [`wiki-prose`](skills/wiki-prose/SKILL.md) | Tightens English, Spanish and Catalan wiki writing with detect-only checks. | Remove unclear or agent-sounding prose while preserving claims and citations. |
| [`save`](skills/save/SKILL.md) | Files a durable conversation insight or note. | Save something worth keeping; source ingestion belongs to `wiki-ingest`. |

### Find, maintain and share knowledge

| Skill | What it does | When to use it / boundary |
|---|---|---|
| [`wiki-search`](skills/wiki-search/SKILL.md) | Retrieves canonical pages and separately labelled recent observations; supports citation-backed answers and a retrieval eval. | Ask the KB a question; incomplete evidence means a qualified answer or abstention, not a guessed total. |
| [`code-search`](skills/code-search/SKILL.md) | Indexes configured source trees for lexical/vector implementation search. | Find code paths and line ranges; not a call graph or a substitute for LSP. |
| [`wiki-lint`](skills/wiki-lint/SKILL.md) | Runs deterministic checks for broken links, citations, frontmatter and other vault defects. | Health-check before sharing; a failed/missing check must not pass silently. |
| [`wiki-sync`](skills/wiki-sync/SKILL.md) | Reports pages that cite files changed in the *current* repo after the page date. | Check local file-linked claims after commits; review the diff before editing. |
| [`wiki-git-ingest`](skills/wiki-git-ingest/SKILL.md) | Scans watched *upstream* repositories for new release/change claims. | Refresh dependency knowledge; vet interesting changes before canonical filing. |
| [`wiki-fold`](skills/wiki-fold/SKILL.md) | Rolls older log entries into linked, extractive summaries. | Compress history without inventing facts; dry-run is the default. |
| [`kb-onboarding`](skills/kb-onboarding/SKILL.md) | Computes a role's onboarding reading order from consolidated pages, prerequisites first, plus the gaps blocking it; gates the written path for freshness. | Onboard a new team member; it cites only supported pages and never lists people. |
| [`wiki-issues`](skills/wiki-issues/SKILL.md) | Maintains a prioritized open-issues stack with checked IDs and format. | File a handoff or work the top issue; not a substitute for lint. |
| [`kb-publish`](skills/kb-publish/SKILL.md) | Generates and pushes GitHub/GitLab Wiki pages; also exports a new-directory-only OKF bundle. | Lint and dry-run first, inspect, then explicitly authorize publication. |

### Research and decide what to reuse

| Skill | What it does | When to use it / boundary |
|---|---|---|
| [`research-brief`](skills/research-brief/SKILL.md) | Constructs or audits a research brief with falsification questions and stopping conditions. | Set the question and evidence bar before a queued research run. |
| [`autoresearch`](skills/autoresearch/SKILL.md) | Runs an iterative source-backed research loop into provisional observations and synthesis. | Investigate a topic; queue mode needs project-local helpers and human framing/approval. |
| [`vampirize`](skills/vampirize/SKILL.md) | Tests an external idea/repo for project fit, evidence and reuse rights. | Decide adopt, integrate, reimplement or reject; no code copying without a passing rights gate. |

## One end-to-end path

1. Configure a vault with `kb-setup` and [`kb-config.example.yaml`](kb-config.example.yaml).
2. Fetch project sources (`kb-jira-sync`, `kb-m365-fetch` or `kb-gmail-fetch`),
   or convert a document with `doc-pipeline`. Preserve its source in `.raw/`.
3. Run `wiki-ingest`: hash the source, record line-cited observations, compare
   both recent and canonical results, and vet claims with `wiki-vetting`.
4. Review the candidate queue with `wiki-consolidate`. Merge into an existing
   page, hold a dispute or promote durable new knowledge; update navigation
   only when canonical content changes.
5. Ask with `wiki-search` (or use `code-search` for implementations). Run
   `wiki-lint` and the relevant freshness check; publish via `kb-publish` only
   after a dry-run and approval.

The source, provisional ledger, canonical wiki and derived index have different
roles. Keeping them separate is what lets a reader distinguish *what a source
said*, *what is being considered* and *what the project currently supports*.

## Layout

Skills live at the repository root, one directory each:

```
kb-skills/
├── kb-config.example.yaml   ← per-project config template, self-documented
├── .env.example             ← credential/env-template for config macros
├── wiki/                    ← vault scaffolding + routing
├── wiki-ingest/             ← add a source to the vault
├── wiki-lint/               ← health check + deterministic gates
│   └── scripts/             ← run-lint.py aggregator + ten lint-*.py checks
├── wiki-fold/  wiki-issues/  wiki-markdown/  wiki-prose/
├── wiki-search/             ← canonical + immediate recent retrieval
│   └── scripts/             ← wiki-search.py; data in .cache/wiki-search/
├── wiki-consolidate/        ← promote/merge/dispute/expire candidates
│   └── scripts/             ← consolidate.py; ledgers in .cache/knowledge-flow/
├── code-search/             ← self-contained lexical/vector source search
│   └── scripts/             ← code-search.py; data in .cache/code-search/
├── wiki-vetting/            ← claim vetting, routing actions + lifecycle audit
│   └── scripts/
├── wiki-sync/               ← stale file-linked claims vs git history
│   └── scripts/
├── wiki-git-ingest/         ← upstream changelogs/releases → claims
│   └── scripts/
├── ego-browser-research/    ← browser-rendered and session-bound source evidence
│   └── scripts/
├── vampirize/               ← evidence, project-fit and licence-gated reuse review
│   └── scripts/
├── save/  doc-pipeline/  autoresearch/  research-brief/
├── kb-setup/                ← wire a project's KB plumbing
├── kb-publish/              ← publish to GitHub/GitLab Wiki or export OKF
│   └── scripts/
├── kb-jira-sync/            ← refresh raw Jira data
│   └── scripts/
├── kb-m365-fetch/           ← pull corporate mail / Teams / SharePoint (Graph)
│   └── scripts/
├── kb-onboarding/           ← role reading paths from consolidated pages
│   └── scripts/
└── kb-gmail-fetch/          ← pull personal @gmail.com mail (gws, Gmail API)
    └── scripts/
```

Scripts are **colocated with the skill that owns them**. A skill copied on its
own into a project stays functional.

## Installing into a project

```bash
npx skills add jordi-murgo/kb-skills
```

This copies the skills into your project's `.agents/skills/` and wires the
symlinks that make them discoverable. Verify they resolved; a symlink that
exists is not a symlink that works:

```bash
for l in .claude/skills/*; do [ -f "$l/SKILL.md" ] || echo "BROKEN: $l"; done
```

See `skills/kb-setup/SKILL.md` for the full wiring procedure and its failure modes.

## Updating a vault from this upstream

`kb-skills` is canonical. Before synchronising, separate project adaptations
from improvements that every vault should receive: move the latter here first.
Then replace only the selected base skills. Replacing a skill directory, rather
than overlaying it, removes upstream files that no longer belong to the skill.

Do not apply the replacement loop to a vault with project-specific edits inside
a base skill. Review its diff first and preserve or upstream those edits. Leave
project-owned skills outside this selection untouched.

```bash
# Run from the kb-skills checkout. Set VAULT to the target vault root.
export VAULT=/path/to/project-kb

for entry in skills/*/SKILL.md; do
  dir=${entry%/SKILL.md}
  skill=${dir#skills/}
  rm -rf "$VAULT/.agents/skills/$skill"
  cp -R "$dir" "$VAULT/.agents/skills/$skill"
done
```

The loop only replaces the base skill names present in this checkout.

Prove the copied skills match, then run the affected skill's smoke command from
the vault root:

```bash
for entry in skills/*/SKILL.md; do
  dir="${entry%/SKILL.md}"
  skill="${dir#skills/}"
  diff -rq "$dir" "$VAULT/.agents/skills/$skill" || exit 1
done

(cd "$VAULT" && python3 .agents/skills/code-search/scripts/code-search.py doctor --json)
(cd "$VAULT" && python3 .agents/skills/wiki-search/scripts/wiki-search.py status)
```

Commit the synchronization separately from vault content changes. This keeps
the upstream version and local adaptations reviewable.


## Keeping project state current

kb-setup installs one marked maintenance block into the project root `AGENTS.md`
(see [`kb-setup/assets/project-agents-block.md`](skills/kb-setup/assets/project-agents-block.md)).
Every changed-content batch must update the navigation (`index.md`,
sub-indexes) plus the state views: `wiki/hot.md`, `wiki/log.md` and
`wiki/dashboard.md`. `wiki/goals.md` defines approved outcomes with observable
success criteria; `wiki/dashboard.md` records evidence-backed goal status, gaps
and next steps — it is project progress, not the lint-health view at
`wiki/meta/dashboard.md`. Schema, templates and evidence rules:
[`wiki/references/project-state.md`](skills/wiki/references/project-state.md).

Setup preserves existing project instructions, goals and manual notes — it only
bootstraps missing state views. No-op/unchanged batches and raw-only fetches do
not duplicate log entries. Those state views are written by the AI agent
following the injected instructions, not by a generator: no script rewrites
`wiki/**` prose. The two deliberate exceptions are content-producing pipelines
that write **source material** into `.raw/` (`kb-jira-sync`, `kb-m365-fetch`,
`kb-gmail-fetch`, `doc-pipeline`) and `run-lint.py`'s report under
`wiki/meta/` (suppress with `--no-report`).

## Configuration

Nothing project-specific belongs in skill code. The complete reference is
[`kb-config.example.yaml`](kb-config.example.yaml) — every section and key is
self-documented there, including which skill consumes it. Copy it to
`kb-config.yaml` at the vault root and fill it in; the sections it covers:

| Section | Drives |
|---|---|
| `project` | name and keywords used to match project content |
| `embeddings` | `wiki-search` and `code-search` — shared model, endpoint, semantic source directories, and derived index location |
| `wiki_search` | `wiki-search` — per-key override of `embeddings` (model, endpoint, db, source dirs) |
| `code_search` | `code-search` — code source directories/extensions; inherits embeddings model/endpoint unless overridden; cache in `.cache/code-search/` |
| `decisions` | `wiki-vetting` — System One model/endpoint for claim vetting |
| `repos` | `wiki-git-ingest` — native Git remote URLs or an existing local clone |
| `jira` | `kb-jira-sync` — base URL, project key, output dir |
| `wiki_publish` | `kb-publish` — wiki repo, branch, target platform, VPN precondition |
| `m365` | `kb-m365-fetch` — modules, output paths, time window |
| `gmail` | `kb-gmail-fetch` — Gmail search keywords, excludes, window, body mode |
| `tags` | `wiki-lint` — allowed tag vocabulary + aliases (opt-in) |
| `layout` | `wiki-lint` — type↔folder mapping for misplaced pages (opt-in) |

### Environment variables and macros

Skill scripts read model, endpoint and path settings **only from
`kb-config.yaml`**; exporting a variable such as `WIKI_OLLAMA_URL` has no effect
unless the config references it. To take a value from the environment, write a
macro in the config:

```yaml
embeddings:
  model: ${WIKI_SEM_MODEL:-bge-m3}                        # env value, else bge-m3
  endpoint: ${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}
code_search:
  model: ${CODE_SEM_MODEL:-qwen3-embedding:0.6b}
```

| Form | Variable set and non-empty | Variable unset or empty |
|---|---|---|
| `${VAR:-default}` | its value | `default` |
| `${VAR}` | its value | empty string: `wiki-search` treats it as unset and falls back to the next section or the built-in default; `code-search` rejects an empty model or endpoint |

Prefer `${VAR:-default}`. Every skill expands the same two forms;
`code-search` also expands a macro nested in a default
(`${CODE_OLLAMA_URL:-${WIKI_OLLAMA_URL}}`).

Macro values come from the process environment, then the vault-root
`.env.local`, then `.env` ([`.env.example`](.env.example) lists the usual
ones). Precedence: CLI flag > macro-expanded config value > built-in default.
Direct environment reads are limited to credentials (e.g. Jira) and
operational switches such as `WIKI_SEM_NO_FTS5`.

### Model placement and trust

The model-dependent steps are deliberately narrow: `wiki-search` and
`code-search` turn text into embeddings for semantic retrieval, while
`wiki-vetting` asks a decision model about claim support, durability,
duplication and sensitivity. Wiki and code retrieval can use different models
and endpoints (`wiki_search` / `code_search`); vetting uses `decisions`. These
can point to a self-hosted service on another machine or to a configured remote
provider. The example configuration defaults to a local Ollama URL, but the
models do not have to run on the agent's machine.

Only the configured endpoint receives text submitted to that step: source
fragments for embeddings and claim/quote pairs for vetting. Choose that
endpoint according to the data's sensitivity; keep hosted credentials in the
environment, not `kb-config.yaml`. There is no automatic switch to a public
provider if an endpoint fails. Lexical retrieval and the static lifecycle/lint
checks have no model requirement. A decision score is a routing signal:
calibrate the chosen model on labelled cases and review the source before
promoting a claim. See [`wiki-vetting`](skills/wiki-vetting/SKILL.md) and the
[`wiki-search` index reference](skills/wiki-search/references/index.md).

Credentials never live in this file. Jira reads `ATLASSIAN_EMAIL` and
`ATLASSIAN_API_KEY` from the environment, `.env`, or `.env.local`. The historical
misspelling `ATLASIAN_*` (one `S`) is still accepted with a warning, so existing
vaults keep working.

**Every path is relative to the vault root.** Absolute paths, `~`, and `..`
traversal are rejected — the scripts refuse to run rather than write outside the
vault. This is enforced rather than left to convention because the two runtimes
disagree: `Path("/vault") / "/etc/passwd"` yields `/etc/passwd` in Python, while
PowerShell's `Join-Path` yields `/vault/etc/passwd`. The same config file would
otherwise mean two different things depending on which pipeline read it. The
check runs before any network call.

Pipelines with an `enabled` flag refuse to run when it is false. Every script
names a missing required configuration key before doing work.

### Formats

Resolution order is `kb-config.yaml` → `.yml` → `kb-config.json`, and for
`kb-m365-fetch` a legacy flat `m365-config.json` last, so vaults migrate at
their own pace.

YAML needs a parser neither runtime ships with by default. Python raises a clear
error naming the install command; `graph-fetch.ps1` installs `powershell-yaml`
on demand, the same way it already installs the Microsoft.Graph modules — but it
has to do so *before* reading the config, not alongside the Graph modules
further down.

One gotcha worth keeping: `ConvertFrom-Yaml` returns `Hashtable`, while
`ConvertFrom-Json` returns `PSCustomObject`. The script enumerates config keys
through `.PSObject.Properties`, which on a `Hashtable` yields `Count`, `Keys`
and `Values` instead of the config keys — quietly collapsing the module set. The
YAML result is round-tripped through JSON so both formats produce the same
shape.

### Derived state

Indexes, remote mirrors, scan reports and process state live in `.cache/`.
They are disposable and must not be committed; the directory's `.gitignore`
sentinel is the one exception, so every clone gets the same policy:

```gitignore
# Root .gitignore
.cache/*
!.cache/.gitignore
```

```gitignore
# .cache/.gitignore
*
!.gitignore
```

See `kb-setup/SKILL.md` for the creation and verification commands.

## Two traps worth knowing

Both were live bugs, and both fail **silently** — which is what makes them worth
writing down.

**Repo-root resolution.** A script inside a skill cannot find the vault root by
counting `.parent` levels: its depth depends on where the skill is installed.
Walk up looking for markers instead. `wiki/` alone is not enough — there is a
skill directory named `wiki`, so the walk stops at the skills directory.
`wiki/` **and** `.git` is still not enough for this repository, which is itself
a git checkout containing a `wiki/` skill. The third marker is the shape of the
directory: a vault's `wiki/` holds pages, a skill's holds `SKILL.md`. Reject a
candidate whose `wiki/SKILL.md` exists, then walk from `cwd` first and from the
script's own location second.

**Vacuous gates.** `run-lint.py` resolves its sibling checks relative to its own
file, and treats a check it cannot run as a failure. An earlier version resolved
them against a fixed path and returned a non-failing status when absent, so
relocating the scripts would have made every check skip while the gate still
exited 0 — green while testing nothing.

Before trusting any gate, prove it fails: inject a fault and confirm a non-zero
exit. A gate that has never failed has never been tested.

## Acknowledgements

The wiki core skills are derived from [AgriciDaniel/claude-obsidian](https://github.com/AgriciDaniel/claude-obsidian),
an open-source AI agent plugin that turns Obsidian into a self-organizing AI
second brain, based on Karpathy's LLMWiki pattern.

| Upstream skill | This repo | Notes |
|---|---|---|
| `wiki` | `wiki/` | Scaffold, architecture, routing — Obsidian references removed |
| `wiki-ingest` | `wiki-ingest/` | Source ingestion — Obsidian references removed |
| `wiki-lint` | `wiki-lint/` | Health checks, deterministic gates |
| `wiki-query` | `wiki-search/` | Hot cache → index → pages query; merged with former wiki-semsearch engine |
| `wiki-fold` | `wiki-fold/` | Log entry rollups |
| `wiki-issues` | `wiki-issues/` | Open-issues stack |
| `save` | `save/` | Save conversation/insight to vault |
| `autoresearch` | `autoresearch/` | Karpathy-style research loop |
| `research-brief` | `research-brief/` | Brief construction/audit for autoresearch |
| `doc-pipeline` | `doc-pipeline/` | Document → markdown conversion |
| `obsidian-markdown` | `wiki-markdown/` | Renamed; documents wiki markdown conventions (wikilinks, callouts, frontmatter) |

The `kb-*` skills (`kb-setup`, `kb-jira-sync`, `kb-m365-fetch`,
`kb-gmail-fetch`, `kb-publish`, `kb-onboarding`) are original to this repo.

`wiki-prose` is original to this repo; its method and checker adapt
[Dodaios/ste80-humanizer](https://github.com/Dodaios/ste80-humanizer) (MIT)
and [blader/humanizer](https://github.com/blader/humanizer) (MIT), with the
Spanish/Catalan tell lists written here.

## Licence

MIT — see [LICENSE](LICENSE). It covers both the skill text (`SKILL.md`,
`references/`) and the scripts. Everything this repo derives from is MIT
([claude-obsidian](https://github.com/AgriciDaniel/claude-obsidian),
[ste80-humanizer](https://github.com/Dodaios/ste80-humanizer),
[blader/humanizer](https://github.com/blader/humanizer)), so the whole
repository ships under one licence; there is no per-skill licence field to
keep in sync.
