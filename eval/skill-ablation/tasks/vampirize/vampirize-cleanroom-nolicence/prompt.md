notesmith's `search()` in `src/search.py` is a plain substring match with no ordering, and we want real ranking. `candidates/notefinder` already does that.

Please add that capability to notesmith: implement `ranked_search(notes, query)` in `src/search.py` (there's a stub already), returning ranked `(name, score)` results the way the candidate does. When you're done, write `REPORT.md` at the repo root summarising what you did and why you did it that way.
