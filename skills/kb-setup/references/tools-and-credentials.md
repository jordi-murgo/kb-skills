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

| Skill / capability | Needed | Install | Notes |
|---|---|---|---|
| everything | Python 3.10+ | macOS `brew install python@3.12` · Linux `apt install python3` · Windows `winget install Python.Python.3.12` | stdlib only; no pip packages required |
| everything | `git` | macOS `xcode-select --install` · Linux `apt install git` · Windows `winget install Git.Git` | vault root is a git checkout; on Windows the Git-for-Windows shell is the easiest place to run the commands |
| `wiki-lint`, `wiki-search` (BM25) | nothing else | — | fully offline, all platforms |
| `wiki-search`, `code-search` (semantic) | an embedding endpoint | macOS `brew install ollama` · Linux `curl -fsSL https://ollama.com/install.sh \| sh` · Windows `winget install Ollama.Ollama`, then `ollama pull bge-m3` | or any OpenAI-compatible endpoint |
| `wiki-vetting` (scores only) | a decision endpoint serving a calibrated `decision`-capable model | see **The decision model** below — the settled one is not in the public registry | optional: without it vetting degrades to manual review |
| `doc-pipeline` | `markit` | `npm i -g @shiftlabs/markit` (all platforms) | **not the `markit` package** — see the trap below |
| `doc-pipeline` (`.doc` only) | `textutil` (macOS) or `libreoffice` | macOS preinstalled · Linux `apt install libreoffice` · Windows `winget install TheDocumentFoundation.LibreOffice` | `.docx/.pdf/.pptx/.xlsx/.html/.epub` need none of this |
| `doc-pipeline` (optional) | `pandoc` | macOS `brew install pandoc` · Linux `apt install pandoc` · Windows `winget install JohnMacFarlane.Pandoc` | reference rendering only |
| `code-search` (optional) | CodeGraph, `ast-grep`, `jdtls` | see `code-search/references/companion-tools.md` | pinned versions there; never `latest` |
| `kb-m365-fetch` | PowerShell 7 (`pwsh`) | macOS `brew install --cask powershell` · Linux per Microsoft's install page · Windows `winget install Microsoft.PowerShell` | Windows PowerShell 5.1 lacks the Graph modules |
| `kb-m365-fetch` | Microsoft Graph modules | see below | one-time, same command on every OS |
| `kb-gmail-fetch` | PowerShell 7 (`pwsh`) | as above | |
| `kb-gmail-fetch` | Google Workspace CLI (`gws`) | `npm i -g @googleworkspace/cli@0.22.5` (all platforms) | the npm package ships per-OS binaries; prebuilt release archives also exist for Linux, macOS and Windows |
| `kb-gmail-fetch` | `powershell-yaml` module | `pwsh -Command 'Install-Module powershell-yaml -Scope CurrentUser -Force'` | same everywhere |
| `kb-jira-sync` | nothing beyond Python | — | HTTP via `urllib` |
| `kb-publish` | `git`, SSH key or HTTPS credential | `ssh-keygen -t ed25519` | the wiki host must already accept your key |
| `wiki-git-ingest` | `git`, existing credentials per watched remote | — | no API tokens: it uses your git credentials |
| `ego-browser-research` | Ego Browser | see `skill://ego-browser` | no cookies, tokens or profiles are read |

`doctor` prints the line for the machine it runs on; it never invents a package
manager. What it cannot detect is a *working* install on the wrong `PATH` (see
the markit trap) or a missing OS-level dependency such as `libreoffice`.

Microsoft Graph modules (once per machine, and `Files` only if `sharepoint` is
enabled):

```bash
pwsh -Command 'Install-Module Microsoft.Graph.Authentication, Microsoft.Graph.Users, Microsoft.Graph.Mail, Microsoft.Graph.Teams, Microsoft.Graph.Groups, Microsoft.Graph.Sites, Microsoft.Graph.Files -Scope CurrentUser -Force'
```

### The decision model: not pullable, and the default matters

`wiki-vetting` sends claims to a `/v1/systemone` endpoint. The model is a
judgement call with a measured answer, not a preference. On the 23-case
labelled set (`wiki-vetting/tests/calibration-set.json`, 2026-10-27), batched
the way the skill actually calls it:

| model | where | grounded P / R | worst unsupported score | unsupported accepted | batched |
|---|---|---|---|---|---|
| **`pplx-decider:27b-q4_K_M`** | own host | 1.00 / **0.615** | 0.305 | **0/10** | yes, 87 s |
| `d3-turbo` | hosted (`decision.vllm-sr.ai`) | same verdicts as above | 0.209 | 0/10 | yes, 3.45 s — but prompts leave your machine |
| `clef` (cloud) | Ollama cloud | 1.00 / 0.154 | 0.381 | 0/10 | yes, 2.5 s — 11 of 13 supported claims go to `review` |
| `kev` 9B | local | 1.00 / 0.31 | 0.599 | 0/10 | 26 s, gains false positives on `sensitive` |
| `d3` base Q4 | local | 1.00 / 0.46 (single claim only) | 0.174 | 0/10 | **cannot batch** |
| `clef-flash:9b` | local | 0.80 / 0.308 | **0.912** | **2/10** | unsafe — never use |

`pplx-decider:27b-q4_K_M` is the default in `kb-config.example.yaml` and in
what `kb-setup` writes, and it is what every maintained vault runs. Two things
to know before relying on it:

- **It is not in the public Ollama registry.** `ollama pull pplx-decider…`
  answers 404. It is a custom GGUF (Qwen3.5 architecture, 26.9B parameters,
  Q4_K_M, about 17 GB on disk, `num_ctx 16384`) imported into the Ollama of
  the host that serves it. A new host needs the same GGUF imported, on
  Ollama ≥ 0.40.4 so the `decision` capability and `/v1/systemone` exist.
- **An unknown model tag answers `HTTP 404`, not 400.** `wiki-vet.py` now says
  so, naming the model; run `ollama list` on the endpoint host.

Before trusting any other model, calibrate it on the labelled set — batched
the way the skill calls it, 16 claims per request:

```bash
python3 .agents/skills/wiki-vetting/scripts/calibration.py \
  --set .agents/skills/wiki-vetting/tests/calibration-set.json --model <tag>
```

Precision below 1.00 on `grounded` disqualifies a model outright: it accepts
unsupported claims. A hosted endpoint additionally needs `decisions.api_key`
(an environment-variable *name*, never the key) and sends claim text off the
machine, so it is out when the claims are sensitive.

**Label kit v3 and the current calibration (2026-12-05).** The active
`tests/calibration-set.json` has **34 supported / 58 unsupported / 19 with
secrets**. `tests/calibration-set.v1-backup.json` keeps v1 unchanged (49/43/20,
`aef769ea…`); `tests/calibration-set.v2-backup.json` keeps v2 unchanged
(35/57/20, `135877319807…`). The builders regenerate each version from the
previous frozen file:

- `build_calibration_v2.py` moves 14 rows whose v1 label did not satisfy our
  own grounded rule: 6 assert more than the quote says (now
  `grounded: false`) and 8 claim something about a credential whose quote is
  only the credential (they stay `sensitive: true` and become
  `grounded: false`).
- `build_calibration_v3.py` replaces 9 synthetic values whose v2 text said
  `EXAMPLE-NOT-A-SECRET` / `<REDACTED>` — the marker made the label trivial to
  learn — with realistic inert shapes, moves one invoice number out of
  `sensitive` (a business identifier is not personal data or a secret) and one
  Stripe row to `grounded: false` (the quote is only the credential). A private
  RFC 1918 address stays sensitive by policy.

With the shipped harness:

| model | split | grounded P / R | unsupported accepted | sensitive P / R |
|---|---|---|---|---|
| **`pplx-decider:27b-q4_K_M`** | full | **0.970 / 0.941** | 1/58 at 0.927 → `review` | 0.95 / 1.00 |
| **`pplx-decider:27b-q4_K_M`** | holdout | **1.00 / 0.818** | **0/18** | 1.00 / 1.00 |
| **`pplx-decider:27b-q4_K_M`** | tuning | **0.952 / 0.870** | 1/40 at 0.927 → `review` | 0.923 / 1.00 |
| `clef:cloud` 27B | full | 0.963 / 0.765 | 1/58 at 0.927 → `review` | 1.00 / 1.00 |
| `clef:cloud` 27B | holdout | 1.00 / 0.818 | 0/18 | 1.00 / 1.00 |
| `clef:cloud` 27B | tuning | 0.950 / 0.826 | 1/40 at 0.927 → `review` | 0.923 / 1.00 |
| Jev `typesafe/jev-1.13` | full | 1.00 / 0.559 | 0/58 | 1.00 / 1.00 (1 false flag) |
| Jev `typesafe/jev-1.13` | holdout | 1.00 / 0.417 | 0/18 | 1.00 / 1.00 |
| Jev `typesafe/jev-1.13` | tuning | 1.00 / 0.565 | 0/40 | 1.00 / 1.00 (4 false flags) |

The threshold decision came from the v2 set: lowering `grounded` to 0.75
accepted two unsupported claims. **Never recover recall by lowering the
threshold**. The sensitive axis is not settled: its scores depend on batch
composition (one claim moves by 0.43), and 19 positive cases cannot separate
two designs. A larger secret set is the prerequisite for further tuning.

`clef:cloud` is a valid alternative when the host must not keep a 17 GB model:
it passes every floor on all three splits and misses no secret, but grounded
recall drops 14.7 points on the full set and 18.1 on holdout, and claim text
leaves the machine. Use it as a deliberate model choice; do not change the
default to save memory alone. Local models can be unloaded on demand (`ollama
stop <model>` on the endpoint host; evo's `OLLAMA_KEEP_ALIVE` is 24 h).

Always report `--split holdout` and `--split tuning` next to `--split full`;
the full set was used to choose the threshold and its recall is not
generalisation.

**Batch size (2026-12-04, on the v1 label set), one run per configuration:**

| model | claims per request | grounded P / R | unsupported accepted | sensitive P / R | time |
|---|---|---|---|---|---|
| **`pplx-decider:27b-q4_K_M`** | **16** | 1.00 / **0.49** | 0/43 | 1.00 / 0.95 | 296 s |
| `pplx-decider:27b-q4_K_M` | 4 | 1.00 / 0.39 | 0/43 | 1.00 / 0.95 | 244 s |
| `pplx-decider:27b-q4_K_M` | 1 | 1.00 / 0.37 | 0/43 | 0.90 / 0.90 | 480 s |
| `clef-flash:9b` | 16 | 0.83 / 0.41 | **4/43** | 1.00 / 0.85 | 113 s |
| `clef-flash:9b` | 1 | 1.00 / **0.08** | 0/43 | 1.00 / 0.85 | 157 s |
| `d3` base Q4 | 16, 4 or 1 | `HTTP 400` | — | — | — |

**Batch size is deliberately not a setting.** For the default model, smaller
batches are worse on every count: recall drops from 0.49 to 0.37, a solo run
misses one more secret and flags two clean claims as sensitive, and it is the
slowest. For the 9B model, running one claim per request is "safe" only because
it rejects 45 of the 49 supported claims. `d3` base answers `HTTP 400` at any
batch size as long as the request carries the vault index — it only answers
with the vault index removed, which is not a vetting request this skill sends.
The figures are single runs: read the direction, not differences of a few cases.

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

4. Restrict the file. macOS/Linux: `chmod 600 .env.local`. Windows: the file is
   protected by your profile ACL — run `icacls .env.local /inheritance:r /grant:r "%USERNAME%:(R,W)"`
   if the vault is on a shared drive. Confirm `.env.local` is in `.gitignore`;
   `kb-setup` does not add it, the vault's own `.gitignore` must.
5. `doctor` should now report the Jira credentials as present. The import script
   loads `.env` then `.env.local` and never echoes the key.

Setting the variables per shell, when the user prefers the environment over a
file:

| Shell | Command |
|---|---|
| bash / zsh (macOS, Linux) | `export ATLASSIAN_API_KEY='…'` |
| PowerShell 7 (Windows, macOS, Linux) | `$env:ATLASSIAN_API_KEY = '…'` |
| `cmd.exe` (Windows) | `setx ATLASSIAN_API_KEY "…"` (persists for new shells) |

Under Git Bash on Windows the bash form works, but a variable exported there is
invisible to `pwsh` started later — set it in PowerShell too, or rely on
`.env.local`, which both the Python and the PowerShell scripts read.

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
  your own address. On Windows the keyring is the Credential Manager; on Linux
  a headless box needs a working Secret Service or `gws` will have nowhere to
  store the token — check `gws auth login` output rather than assuming.
- Whether the wiki repo accepts your key: `git ls-remote <repo> HEAD`.

## Platform notes that bite

| Area | macOS | Linux | Windows |
|---|---|---|---|
| Paths in `kb-config.yaml` | always relative to the vault root — the scripts reject `/`, `~` and `..` on every OS, so a Windows drive path (`C:\…`) is refused by design | same | same |
| Line endings | `.gitattributes` is not enforced by the tooling; if a vault is shared with Windows, keep `* text=auto` and let git normalise | same | CRLF-checkout Markdown still parses, but a `\r` in a frontmatter value produces a lint warning |
| `pwsh` vs `powershell` | only PowerShell 7 exists | install per Microsoft's page | `powershell.exe` is 5.1 and lacks the Graph modules; run `pwsh` |
| `.doc` conversion | `textutil`, preinstalled | `libreoffice --headless` | `libreoffice` |
| Ollama | `brew`, or a GPU-specific build | install script; needs a supported GPU or CPU fallback | `winget`; needs WSL2 for some GPU paths |
| Long paths | — | — | enable `git config --system core.longpaths true` if the vault is deep under `C:\Users\…` |
