# `kb-config.yaml` schema and validation

The canonical top-level sections are:

| Section | Consumer | Required when |
|---|---|---|
| `project` | M365 fetchers | Running Graph fetch; `name` is required |
| `jira` | `kb-jira-sync` | Importing Jira |
| `wiki_publish` | generic `kb-publish` deployer | Publishing with `deploy-wiki.py` |
| `m365` | `kb-m365-fetch` | Fetching M365 data |
| `embeddings` | `wiki-search` | Optional; defaults are local |
| `code_search` | `code-search` | Optional; independent code index |
| `decisions` | `wiki-vetting` | Optional; defaults are local |
| `repos` | `wiki-git-ingest` | Watching repositories |
| `onboarding` | `kb-onboarding` | Building onboarding paths; no built-in roles |
| `language` | `wiki-lint` language gate | Optional; `official` enables the check |

Use this shape; omit optional sections rather than inventing alternative keys:

```yaml
project:
  name: myproject
  keywords: [myproject, add project terms]

jira:
  enabled: false
  base_url: https://yourorg.atlassian.net
  project_key: YOUR_PROJECT_KEY
  output_dir: .raw/jira

wiki_publish:
  enabled: false
  target: github # github or gitlab
  repo: git@github.com:owner/project.wiki.git
  branch: main
  vpn_required: false
  vpn_host: github.com
  vpn_private_prefix: "10."

m365:
  enabled: false
  modules:
    emails: true
    chats: true
    teams_channels: true
    attachments: true
    chat_attachments: true
    transcripts: false
    sharepoint: false
  sharepoint:
    site_host: ""
    site_path: ""
    folder_path: ""
    max_depth: 3
    max_file_size_mb: 50   # files above this size are skipped; .raw/ is a vault, not a backup
  output:
    dir: .raw/msoffice
    attachments_dir: .raw/msoffice/attachments
    chat_attachments_dir: .raw/msoffice/chat-attachments
    transcripts_dir: .raw/msoffice/transcripts
    sharepoint_dir: .raw/sharepoint
  window:
    hours: 24
    top: 100
    chat_limit: 50

embeddings:
  model: ${WIKI_SEM_MODEL:-bge-m3}
  endpoint: ${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}
  db: .cache/wiki-search/index.db
  source_dirs:
    - wiki

code_search:
  source_dirs:
    - projects

decisions:
  model: ${WIKI_VET_MODEL:-pplx-decider:27b-q4_K_M}
  endpoint: ${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}

repos: {}

onboarding:
  roles:
    dev:
      paths: [concepts, decisions]
      tags: [dev, architecture]

language:
  official: ca
  require_lang_field: false  # true after migrating lang: frontmatter
  min_words: 40
  max_foreign_ratio: 0.15
  exempt:
    - path: wiki/sources/foreign-report.md
      lang: en
      reason: source notes stay in the source language
```

`embeddings.source_dirs` is a non-empty list of vault-relative directories.
It defaults to `[wiki]`; add `.` only to explicitly index the vault root.
Git-ignored Markdown is excluded and a missing configured directory makes
`wiki-search build` fail.

`onboarding.roles.<role>` takes `paths` (wiki-relative folders or pages, which
must exist) and/or `tags`; a page is in scope when it matches either. A missing
section, role or path makes `onboarding-path.py` stop with the key in the error.

`language.official` is an ISO 639-1 code (`ca`, `es`, `en`, optionally a
regional variant). `language.exempt` entries need a vault-relative `path`, a
`lang` and a non-empty `reason`; an exempt page must still declare that `lang`.
`language.min_words` (default 40) pages are skipped, not passed, and
`language.max_foreign_ratio` (default 0.15) is the mixed-language limit.
Declarable languages are `ca`, `es`, `en`, `pt`, `fr`, `de`, `pl`; only the
first three are scored deterministically. Legacy pages get their `lang:`
from `wiki-lint/scripts/language-migrate.py` (`--write` to apply).

`code_search` indexes code and configuration, not Markdown by default. It
accepts `source_dirs`, `extensions`, `model` and `endpoint`; model and endpoint
inherit from `embeddings` when omitted. All of its data lives in
`.cache/code-search/`. It respects each submodule's Git rules. Install the whole
skill and run
`python3 .agents/skills/code-search/scripts/code-search.py doctor --json`; if
dependencies are missing, ask the user before installing them. Never download
models or start services on its own.

### Wiki publisher compatibility

`wiki_publish` is the only publishing key. `deploy-wiki.py`, `deploy-gitlab-wiki.py`
and `push.sh` all read it; `push.sh` dispatches on `target` (`github` → `deploy-wiki.py`,
`gitlab` → `deploy-gitlab-wiki.py`). Vaults that still carry the older `gitlab_wiki`
section are read through a fallback, so no key rename is required — but new
configuration belongs under `wiki_publish`.

### Formats and validation

Resolution order: `kb-config.yaml` → `kb-config.yml` → `kb-config.json`; M365
also has a separate legacy flat `m365-config.json` fallback. YAML needs PyYAML;
the Python scripts print the installation command if it is absent.

Adding a supported key means updating its reader, `kb-config.example.yaml`, and
this schema. Do not copy obsolete flat M365 keys such as `m365.output_dir`:
the Graph reader consumes the nested `m365.output.*` mapping shown above.

```bash
python3 -c "import yaml; print(yaml.safe_load(open('kb-config.yaml')).keys())"
python3 .agents/skills/wiki-search/scripts/wiki-search.py status
```

| Message | Cause |
|---|---|
| `must be relative to the vault root` | Absolute path, `~`, or `..` in a path value |
| `configured source directory not found` | A `source_dirs` entry does not exist |
| `<section>.enabled is false` | Pipeline is off, not broken |
| `is missing: <key>` | Required value for an enabled pipeline is absent |
