---
type: decision
title: "Use PostgreSQL for the Ledger"
created: 2026-09-05
updated: 2026-09-15
tags:
  - engineering
maturity: evergreen
verification: supported
related:
  - "[[Ledger Architecture]]"
decision_date: 2026-09-05
decision_status: active
---

## Decision

The ledger stores its journal in PostgreSQL.

## Why

Serialisable transactions make the zero-sum check atomic, and the team already operates PostgreSQL.

## Consequences

See [[Ledger Architecture]] for how the journal tables are laid out.
