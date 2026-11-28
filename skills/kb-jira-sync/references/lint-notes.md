# Lint gotchas after reconcile

Exit `1` means a check failed. A batch of new issue pages most often trips
`lint-orphans.py` — new pages nothing links to yet — which is a real finding, not
noise. Link them from the relevant domain or index page.

Watch for wikilink case: `[[proj-45]]` resolves, `[[PROJ-45]]` is reported
dead even though the wiki accepts both.

`lint-contradictions.py` reads `.raw/**/*` to decide whether an entity is
sourced. That is why the rendered markdown stays in git: ignore `.raw/` and the
check still passes, but it passes vacuously with every entity unsourced.
