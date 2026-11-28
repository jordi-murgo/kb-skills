# Verifying lint gates and known gate behaviour

A gate reporting "pass" may be passing vacuously. The sharpest version of this:
if `run_check` cannot find a sibling script it returns a non-`fail` status, so a
relocated script set would report four skipped checks and **exit 0** — a green
gate testing nothing. Missing scripts therefore count as failures here.

Prove the gate fails on a fault:
copy the vault to a scratch dir (**including `.raw/`** — `lint-contradictions.py`
reads it to validate entity sourcing, and without it every entity reads as
unsourced), inject one fault, confirm the matching check fires and the exit code
is `1`. Use a fresh copy per fault, or the tests contaminate each other.

### Known gate behaviour

- **Wikilinks are case-sensitive**: `[[keycloak]]` resolves, `[[Keycloak]]` is
  reported dead. the wiki accepts both, so the vault can look fine and still
  fail the gate. Fix links to match the filename exactly.
- `wiki-lint/SKILL.md` documents Title Case filenames (`Machine Learning.md`)
  while this vault uses lowercase-hyphen (`keycloak.md`). The vault wins.
- These optional scripts are referenced by `wiki-lint` but absent here:
  `lint-title-overlap.py`, `lint-terminology.py`, `allocate-address.py`,
  `tiling-check.py`. Their features are unavailable, not broken.
