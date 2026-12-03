# Tools and credentials: what to install, and how to get each token

**Read at the start of a setup, or when `init-project.py doctor` reports a
missing tool.** This file is the install-and-secrets companion to `kb-setup`:
the skills' own scripts assume their runtime exists and never install it
themselves, on purpose — nothing here runs a remote installer automatically.

Two rules that apply to every row below:

1. **Credentials never enter `kb-config.yaml`, the answers file, or chat.** They
   live in the process environment, or in `.env` / `.env.local` at the vault
   root (`.env.local` is gitignored and wins over `.env`).
2. **Report, do not install.** When a tool is missing, tell the user the exact
   command from this page and wait. `kb-setup` verifies; it does not provision.

## Doctor

```bash
python3 .agents/skills/kb-setup/scripts/init-project.py doctor
python3 .agents/skills/kb-setup/scripts/init-project.py doctor --json
```

It prints, per capability the vault config actually enables, whether the tool
chain is present and whether the credentials it needs resolve. Exit `0` when
nothing that is enabled is missing; `1` otherwise; `2` on bad input. It never
installs anything and never prints a secret value — only whether one is set.

## Runtime by skill

| Skill / capability | Needed | Install (macOS) | Notes |
|---|---|---|---|
| everything | Python 3.10+ | `brew install python@3.12` or system Python | stdlib only; no pip packages required |
| everything | `git` | `xcode-select --install` or `brew install git` | vault root is a git checkout |
| `wiki-lint`, `wiki-search` (BM25), `wiki-console` | nothing else | — | fully offline |
| `wiki-search`, `code-search` (semantic) | an embedding endpoint | `brew install ollama && ollama serve && ollama pull bge-m3` | or any OpenAI-compatible endpoint; set it in `kb-config.yaml` |
| `wiki-vetting` (scores only) | a decision endpoint | `ollama pull <decision-model>` | optional: vetting degrades to manual review |
| `doc-pipeline` | `markit` | `npm i -g @shiftlabs/markit@0.8.1` | never auto-downloaded; the script fails with the install command. **The package is `@shiftlabs/markit`, not `markit`** — see the trap below |
| `doc-pipeline` (optional) | `pandoc`, `textutil`/`libreoffice` | `brew install pandoc` / preinstalled | pre-handling of some formats |
| `code-search` (optional) | CodeGraph, `ast-grep`, `jdtls` | see `code-search/references/companion-tools.md` | pinned versions there; never `latest` |
| `kb-m365-fetch` | PowerShell 7 (`pwsh`) | `brew install --cask powershell` | macOS ships Windows PowerShell 5.1 as `powershell`, which lacks the Graph modules |
| `kb-m365-fetch` | Microsoft Graph modules | see below | ~6 modules, one-time |
| `kb-gmail-fetch` | PowerShell 7 (`pwsh`) | as above | |
| `kb-gmail-fetch` | Google Workspace CLI (`gws`) | `brew install googleworkspace-cli` | 0.22.5 verified |
| `kb-gmail-fetch` | `powershell-yaml` module | `pwsh -Command 'Install-Module powershell-yaml -Scope CurrentUser -Force'` | read by the PowerShell scripts |
| `kb-jira-sync` | nothing beyond Python | — | HTTP via `urllib` |
| `kb-publish` | `git`, SSH key or HTTPS credential | `ssh-keygen -t ed25519` | the wiki repo's host must already accept your key |
| `wiki-git-ingest` | `git`, existing credentials for each watched remote | — | no API tokens: it uses your git credentials |
| `ego-browser-research` | Ego Browser | see `skill://ego-browser` | no cookies, tokens or profiles are read by the skill |

Microsoft Graph modules (once per machine, and `Files` only if `sharepoint` is
enabled):

```bash
pwsh -Command 'Install-Module Microsoft.Graph.Authentication, Microsoft.Graph.Users, Microsoft.Graph.Mail, Microsoft.Graph.Teams, Microsoft.Graph.Groups, Microsoft.Graph.Sites, Microsoft.Graph.Files -Scope CurrentUser -Force'
```

### `markit`: the package name is a trap

`doc-pipeline` runs a binary named `markit`, but the npm package that owns that
binary is **`@shiftlabs/markit`**, not `markit`:

| Install | Result |
|---|---|
| `npm i -g @shiftlabs/markit@0.8.1` | the converter; provides the `markit` binary. **Correct.** |
| `npm i -g markit` | an unrelated Markdown *parser* (0.2.0) with **no binary** — installs and changes nothing you can run |
| `npm i -g markit-ai` | a compatibility shim whose `markit` re-exports `@shiftlabs/markit`; fine if already present |

Verify with `markit --version` **in a fresh shell**: a global install under an
npm prefix that is not on `PATH` (common with nvm, Volta or a custom
`npm config get prefix`) succeeds and stays invisible to every script. Compare
`npm config get prefix`/`bin` with the directories in `PATH`; if they differ,
either add that bin directory to `PATH` or symlink the binary into one that is
already there. `doctor` reports the resolved path, which is how you tell
"installed" from "installed where nothing looks".

## Credentials and how to obtain each one

| Variable | Used by | How to get it | Where it must NOT go |
|---|---|---|---|
| `ATLASSIAN_EMAIL` | `kb-jira-sync` | the address you sign in to Atlassian with | `kb-config.yaml`, the answers file, chat |
| `ATLASSIAN_API_KEY` | `kb-jira-sync` | <https://id.atlassian.com/manage-profile/security/api-tokens> → *Create API token* (label it per project, set an expiry, revoke when the project ends) | same |
| *(none)* | `kb-m365-fetch` | delegated Graph sign-in: the script opens a browser once and the token is cached by the module | no token file to manage |
| *(none)* | `kb-gmail-fetch` | `gws auth login` → browser consent for `gmail.readonly`; the token goes to the OS keyring | never export it to a file |
| `WIKI_OLLAMA_URL`, `WIKI_SEM_MODEL`, `WIKI_VET_MODEL` | `wiki-search`, `code-search`, `wiki-vetting` | your own endpoint; `${VAR:-default}` macros in `kb-config.yaml` reference them | — |
| *(none)* | `kb-publish` | your SSH key or git credential helper | — |

Check what the vault resolves, without printing values:

```bash
python3 .agents/skills/kb-setup/scripts/init-project.py doctor
```

### Atlassian API token, step by step

1. Sign in at <https://id.atlassian.com/manage-profile/security/api-tokens>.
2. *Create API token* → name it `kb-skills-<project>` → copy it once; it is not
   shown again.
3. Put both values in `.env.local` at the vault root:

   ```bash
   ATLASSIAN_EMAIL=you@example.com
   ATLASSIAN_API_KEY=<paste>
   ```

4. Restrict the file: `chmod 600 .env.local`, and confirm `.env.local` is in
   `.gitignore`.
5. `doctor` should now report the Jira credentials as present. The import script
   loads `.env` then `.env.local` and never echoes the key.

Tokens pasted into a chat are out of your control: they are in the transcript,
and transcripts are logged. If it happens, revoke the token and create a new
one.

### When an admin has to act

- **Entra ID admin consent** for `OnlineMeetingTranscript.Read.All` (Teams
  transcripts) and `ChannelMessage.Read.All` (channel messages). Request the
  specific scope, not the whole set: an unconsented admin scope fails the
  *entire* Graph sign-in. Leave the module off until consent exists.
- **Atlassian**: the account needs read access to the project; no admin role.
- **GitLab/GitHub wiki**: write access to that repository only.

## What the doctor cannot see

- Whether an endpoint answers: `doctor` reports the configured URL, not its
  health. Probe with `wiki-search.py status` (vector) or `code-search.py doctor`.
- Whether the OS keyring holds the right Google account: run
  `gws gmail users getProfile --params '{"userId":"me"}'` and check it prints
  your own address.
- Whether the wiki repo accepts your key: `git ls-remote <repo> HEAD`.
