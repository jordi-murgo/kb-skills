Here is the chat from earlier so you don't have to scroll:

> Me: Should the field-notes app use SQLite FTS5 or Postgres tsvector for search?
> Assistant: Short version: FTS5 for now. FTS5 is embedded, so search ships inside the same SQLite file the app already syncs. It has bm25() ranking built in and tokenizers (unicode61, porter, trigram), but it is a single-writer engine and has only basic language support. Postgres tsvector needs a server, but gives you GIN indexes, ts_rank, per-language dictionaries with stemming for about 20 languages, and websearch_to_tsquery for user-style queries; it also handles many concurrent writers.
> Me: The app is offline-first and single-user per device, right?
> Assistant: Yes, so concurrent writers do not matter and offline matters a lot. That tips it to FTS5. Revisit if a multi-user server search is ever added. We already have wiki pages called Full-Text Search and SQLite that cover the basics.
> Me: Great, thanks! Unrelated, lunch is on me tomorrow.

Please save the comparison to the wiki. Call it "FTS5 vs tsvector".
