# Skill-ablation pilot: file contract

Used by `run.py` (runs) and `analyze.py` (verdicts). Stdlib Python only.

## Layout

```
eval/skill-ablation/
  run.py  analyze.py  CONTRACT.md  phase0-classification.md
  arms/<skill>/M.md            # F minus class-B blocks (verbatim subset of SKILL.md lines, same order)
  tasks/<skill>/<task-id>/
    task.json                  # {"id","skill","split":"dev|heldout","description","setup_cmd"?}
    prompt.md                  # the user request, natural wording, NEVER mentions the skill or its rules
    fixture/                   # files copied into the sandbox vault root (wiki/, .raw/, ...)
    check.py                   # deterministic checker
  results/<model>/<skill>/<task-id>/<arm>/<rep>/{transcript.jsonl,check.json,meta.json}
```

## Sandbox (built by run.py per run)

A fresh temp dir = vault root: `git init`, fixture copied in, and
`.agents/skills/<skill>/` containing the skill's `scripts/` (all arms) and `references/` (arms F and M only).
`SKILL.md` is NEVER placed in the sandbox: the backend passes its text (frontmatter stripped) to the model.

Two backends (`--backend`):

| Backend | Invocation | Skill text |
| --- | --- | --- |
| `opencode` (default) | `opencode run --standalone --format json --auto --archived --model <id> <prompt>` | the `AGENTS.md` of a throwaway `XDG_CONFIG_HOME` |
| `claude` | `claude -p --append-system-prompt ...` | appended system prompt |

Both get a per-run throwaway config and an empty `HOME` (a minimal `.gitconfig` only), so no global
`AGENTS.md`, plugin, MCP server, or `~/.agents`/`~/.claude` skill can reach the model. `XDG_DATA_HOME`
stays the real one so provider credentials resolve.

`--model small|large` are aliases: `small` = `ollama-cloud/deepseek-v4.1-flash:1017`,
`large` = `ollama-cloud/glm-5.3`. Results land under `results/<model id with / and : as ->/...`.
The per-run timeout defaults by alias (900 s small, 2400 s large) because the large model is much slower;
`--timeout` overrides it.

Containment (opencode backend): `skill`, `subagent`, `question`, `webfetch`, `websearch` and
`external_directory` are denied, and on macOS the process runs under `sandbox-exec` with the eval repo
(`skills/`, `tasks/`, `results/`) denied for read and write. Without that the model reads the real
`skills/<name>/SKILL.md` in arm 0 and the task's own `check.py`. `--no-jail` disables it; `meta.json`
records `jail` and `jail_blocked`. Note the model's own provider data dir stays readable.

The model runs with cwd = sandbox. `PWD` is set to the sandbox: an inherited `PWD` made the CLI treat
the eval repo as its project.

## check.py

`python3 check.py <sandbox_dir> <transcript.jsonl>` prints ONE JSON object on stdout, exit 0:

```json
{"checks":[{"id":"short-id","block":"B3","ok":true,"critical":true,"note":"why, <=120 chars"}]}
```

- `block` = id of the SKILL.md block from `phase0-classification.md` that the check tests (e.g. `B3`, `A7`, `C2`),
  or `"none"` when it tests the task outcome generally. This attribution is how analysis finds which blocks matter.
- `critical:true` checks define task pass (all critical ok). Non-critical feed the continuous score.
- Deterministic only: parse files, regex, existing scripts. No LLM calls. Tool-call conformance may read the transcript
  (stream-json lines; assistant `tool_use` content blocks).

The transcript is always Claude-shaped, whichever backend ran: `run.py` rewrites `opencode --format json`
events into `{"type":"assistant","message":{"content":[{"type":"tool_use","name","input"}]}}` plus a final
`{"type":"result","result","total_cost_usd","num_turns"}`. opencode tool names are mapped to the Claude ones
the checkers already use (`shell`->`Bash`, `read`->`Read`, `write`->`Write`, `edit`->`Edit`, `glob`->`Glob`,
`grep`->`Grep`, `webfetch`->`WebFetch`, `websearch`->`WebSearch`, `task`->`Task`) and input keys are mirrored
(`path`->`file_path`, `oldString`->`old_string`, ...). Keep new checkers on that vocabulary.
- Checks must be fair to arm 0: test outcomes (file content, files touched, forbidden writes), not whether the model
  "mentioned" the skill. A check that only the skill text could make pass is class A/C; that is legitimate, label it so.
- Include 8-15 checks per task, mixing block classes A, B and C so that F vs M vs 0 differences are attributable.
- Must fail on a bad outcome: before finishing, run the checker against (a) an untouched fixture (should fail critical
  checks) and (b) a hand-made good outcome (should pass). When a skill script drafts the artifact (e.g.
  `onboarding-path.py path <role> --markdown`), also run (c) the script's real draft (should pass): it keeps script
  output and checker grammar in sync for $0. Record all in `tasks/<skill>/<task-id>/SELFTEST.txt`.

## Tasks per skill

4 tasks: 3 `dev`, 1 `heldout`. Mix: 2 happy path, 1 gotcha documented in the skill text, 1 negative/edge
(e.g. content that must NOT be changed). Prompts are what a real user would type. Fixtures are small, synthetic and
public-safe (no real client data).

## M.md

Take `SKILL.md` body; delete exactly the blocks classified B (with `?` too) in `phase0-classification.md`; keep A and C verbatim.
`M.md` must be a subsequence of SKILL.md lines. `run.py --verify-arms` checks this.

## Lessons from the pilot (binding for new tasks)

1. **Prompts must not hand the model an explicit order that contradicts a skill rule.** "Save this" beat the skill's skip
   rule in every arm (0/15 everywhere), so the task measured nothing. Write the request the way a user who does NOT
   know the rule would, e.g. ask for the outcome, not the forbidden step.
2. **A check must be passable in arm 0.** `references/` and `SKILL.md` are absent in arm 0, so never check that the model
   read a reference or ran a script it could only learn about from the skill. Test outcomes (files, content), not discovery.
3. **Tag every check with its block id** (`A03`, `B06`, `C02`...). B checks are the ones that decide simplification;
   include several, each testing one generic-method behaviour the skill text prescribes.
4. **Partial lists mislead.** When producing M.md, never keep an orphaned fragment of a removed list/table (a
   4-row remnant of a 17-row table made the model invent invalid values). Remove the whole list or keep it whole.
5. **Cross-skill scripts:** if a task needs another skill's scripts, list them in `task.json` as `"also_skills": ["wiki-lint"]`;
   their `scripts/` are copied into the sandbox for every arm.
6. **No network, no external services, no secrets.** Tasks must run offline from the fixture alone.
7. The model runs headless with no way to answer questions: say everything it needs in the prompt.

8. A task may ship `setup.sh`; run.py runs it with cwd = the sandbox after the fixture is copied and before `git init`, for things copytree cannot carry (dangling symlinks, file modes).
