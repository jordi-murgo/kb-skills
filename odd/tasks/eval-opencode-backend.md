# eval-opencode-backend
Objective: run the skill-ablation harness on `opencode` instead of `claude`, with a small and a large model as aliases. Branch: feat/kb-onboarding. Delivery: local commits, push only when the user asks. Runner: `python3 run.py --skills <s> --arms 0 F --reps 5 --jobs 3`.

## Specs
- S1 (L1 verbatim): "modificamos los tests para que ejecuten opencode en lugar de claude"
  - The harness shells out to `opencode run --standalone --format json --auto --archived --model <id> <prompt>`.
  - `--backend claude` stays available so the pilot's results remain reproducible.
- S2 (L1 verbatim): "usar el modelo pequeño ollama-cloud/deepseek-v4.1-flash:1017 y el grande ollama-cluud/glm-5.3"
  - `--model small|large` are aliases for those two ids (`large` uses `ollama-cloud/glm-5.3`; the user's
    `ollama-cluud` is a typo, the provider is `ollama-cloud`). Any `provider/model#variant` passes through.
  - Default is `small`: cheap iteration, `large` for confirmation runs.
- S3 Arm separation must survive the new backend. Arm 0 must not be able to obtain the skill text:
  - skill text goes to `AGENTS.md` of a throwaway `XDG_CONFIG_HOME`; arm 0 gets none.
  - `HOME` is a throwaway dir (minimal `.gitconfig`): no `~/.agents/skills`, no `~/.claude`, no global plugins/MCP.
  - `skill`, `subagent`, `question`, `webfetch`, `websearch` and `external_directory` are denied.
  - macOS: `sandbox-exec` denies read+write of the eval repo (`skills/`, `tasks/`, `results/`). `--no-jail` opts out;
    `meta.json` records `jail` and `jail_blocked`.
- S4 Checkers keep working unchanged: `run.py` rewrites opencode events into Claude-shaped `transcript.jsonl`
  (assistant `tool_use` blocks with Claude tool names and `file_path`/`old_string` keys, final `result` event).
- S5 Cost and turns come from the opencode `step_finish` events (`cost`, `tokens`); the `--budget` guard and the
  resumable `check.json` skip behave as before. Results live under `results/<model id with / and : ->/`.
- S5b (L4 verbatim): "claro que hay que subir el timeout, el modelo grande tarda más". Per-run timeout defaults by
  alias: 900 s (small), 2400 s (large); `--timeout` still overrides. A timeout is recorded with `status: timeout`
  and excluded from the rates, so the run has to be retried after deleting its directory.
- S6 `PWD` is set to the sandbox: an inherited `PWD` made the CLI treat the eval repo as the project, which is why
  the first smoke let the model list `tasks/` and `skills/`.

## Tasks
- T1 (inline) RED test for the S3 cycle rule + `order_steps`/`cycle_break`/`strongly_connected` fix; docstring and SKILL.md rule text - done (25/25 tests)
- T2 (inline) opencode backend: model aliases, event normalization, isolated HOME/config, permissions, jail - done (2-task smoke)
- T3 (inline) CONTRACT.md: backends, containment, transcript mapping - done
- T4 (inline) re-measure kb-onboarding, 4 tasks x 2 arms x 5 reps, small model - done: 40/40 valid, 0 = 14/20, F = 20/20
- T5 (inline) analyze + REPORT (`REPORT-onboarding-opencode.md`), decide kb-onboarding merge vs script-only - done (verdict: essential)

## Log
- L1 (2026-12-02): "si, vamos a corregirlo y modificamos los tests para que ejecuten opencode en lugar de claude, y usar el modelo pequeño ollama-cloud/deepseek-v4.1-flash:1017 y el grande ollama-cluud/glm-5.3"
- L2 evidence: smoke on `save-skip-lookup` with the first (uncontained) version showed arm 0 calling `skill {"id":"save"}` and reading `/Users/jpmo/GFT/.../skills/save/SKILL.md` plus `tasks/*/check.py`; that is what S3 now prevents. `sandbox-exec` probe: `cat` into the eval repo returns "Operation not permitted", network to `127.0.0.1:11434` still 200.
- L3 evidence: opencode costs ~$0.005 per short run on the small model (20k input tokens baseline after instruction isolation; 49k with the user's global AGENTS.md).
- L4 (2026-12-02): "claro que hay que subir el timeout, el modelo grande tarda más"
- L5 evidence: the first full re-measure hit one timeout at the old 600 s default (`onb-dev-path/F/1`, small model); that run is invalid and excluded, not a pass. Timeouts now default per alias (900 s small, 2400 s large).
- Engram mirror: pending (memory tools unavailable this session).
