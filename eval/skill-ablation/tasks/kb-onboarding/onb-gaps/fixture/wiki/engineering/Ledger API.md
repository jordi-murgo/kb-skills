---
type: entity
title: "Ledger API"
created: 2026-09-20
updated: 2026-10-05
tags:
  - engineering
  - api
maturity: mature
verification: supported
related:
  - "[[Ledger Architecture]]"
  - "[[Double-Entry Bookkeeping]]"
entity_kind: service
owner: "ledger team"
endpoint: "/v1"
---

The Ledger API is the only write path into the journal described in [[Ledger Architecture]].

- `POST /v1/entries` accepts a balanced set of entries (see [[Double-Entry Bookkeeping]]) and returns the committed transaction id.
- `GET /v1/balances/{account}` returns the current balance of one account.

Every write carries an `Idempotency-Key` header; a retry with the same key returns the original transaction id.

Terms used in responses are defined in the [[Ledger Glossary]].
