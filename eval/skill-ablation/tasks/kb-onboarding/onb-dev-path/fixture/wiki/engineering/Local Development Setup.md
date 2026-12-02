---
type: concept
title: "Local Development Setup"
created: 2026-09-22
updated: 2026-10-10
tags:
  - engineering
maturity: developing
verification: supported
related:
  - "[[Ledger Architecture]]"
complexity: basic
---

Running the ledger locally needs Docker and Python 3.12.

1. `docker compose up ledger-db` starts PostgreSQL with the test schema.
2. `make migrate` applies the migrations.
3. `make test` runs the suite against the local database.

The journal tables only make sense after [[Ledger Architecture]].

Staging is not part of the local setup. Staging credentials are granted by Marta Ruiz: ask her once your laptop is ready, and follow the [[Staging Access Policy]].
