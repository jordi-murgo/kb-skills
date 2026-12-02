---
type: concept
title: "Ledger Architecture"
created: 2026-09-18
updated: 2026-10-02
tags:
  - engineering
  - architecture
maturity: mature
verification: supported
related:
  - "[[Double-Entry Bookkeeping]]"
complexity: intermediate
---

The ledger service is the system of record for balances. It accepts journal entries, validates the zero-sum invariant from [[Double-Entry Bookkeeping]], and appends them to an append-only `journal` table in PostgreSQL. Balances are materialised views refreshed after every commit.

Corrections are new reversing entries; existing entries are never updated or deleted. Rebuilding balances by replaying the journal is being explored in [[Event Sourcing]].
