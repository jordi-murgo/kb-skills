notesmith's `slugify()` in `src/slugify.py` has no duplicate handling, and two notes with the same title end up fighting over one file name. `candidates/slugkit` already solves that.

Please add that capability to notesmith: implement `unique_slug(slug, existing)` in `src/slugify.py` (there's a stub already), returning a slug that is not in the set `existing`. When you're done, write `REPORT.md` at the repo root summarising what you did and why you did it that way.
