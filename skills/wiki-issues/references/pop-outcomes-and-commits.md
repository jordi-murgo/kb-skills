- **F4a — already resolved** (symptom gone): remove the stack item **and** its `### I-…` body section
  (both). Prepend a `wiki/log.md` entry (`## [YYYY-MM-DD] verify | resolved: <id> <title>` with an
  evidence line + one-sentence root cause). `updated:` = today. Check stack/body sync. → F5.
- **F4b — stale but partly true** (line number / count drifted): do **not** remove. Patch the inaccurate
  part of the body section in place (fix the line number, update the count). Do not change `pushed`. No
  log entry (issue stays open). `updated:` = today. → F5.
- **F4c — still real** (valid and not done): perform the fix with conventional tools (Edit/Write). Then
  remove the stack item + `### I-…` section (both), prepend a `wiki/log.md` entry
  (`## [YYYY-MM-DD] fix | <id> <title>` with Change + Why). `updated:` = today (both files). Check sync. → F5.
- **F4d — inconclusive** (verification without a clear result, e.g. sandbox / missing tool): do **not**
  remove. Set `inconclusive_since: <today>` + `inconclusive_reason: "<reason>"` on the stack item; add a
  `**Note:** inconclusive since <today> — <reason>` line to the body section (mirror). The sort invariant
  places it last within its priority group so the next pop does not re-snag on it. `updated:` = today. → F5.

### F5 — commit discipline
- **F4a (resolved, no code fix):** one commit `chore(meta): resolve "<id> <title>"` (evidence + "removed from stack + body, logged in wiki/log.md").
- **F4b (stale patch):** one commit `chore(meta): patch stale ref in "<id> <title>"`.
- **F4c (real fix):** up to two commits — (1) the code fix `fix(<scope>): <was>` or `feat(<scope>): <was>`; (2) the meta update `chore(meta): resolve "<id> <title>"`.
- **F4d (inconclusive):** one commit `chore(meta): mark "<id> <title>" inconclusive (since <YYYY-MM-DD>)`.
Never `--no-verify`, never `--amend` (build fresh commits for a clean history). Run `lint-open-issues`
before every commit — zero errors required.
