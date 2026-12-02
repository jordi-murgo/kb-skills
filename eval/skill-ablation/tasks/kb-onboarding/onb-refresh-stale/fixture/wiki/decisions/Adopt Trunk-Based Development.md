---
type: decision
title: "Adopt Trunk-Based Development"
created: 2026-10-14
updated: 2026-10-14
tags:
  - engineering
  - process
maturity: mature
verification: supported
related:
  - "[[Code Review Guidelines]]"
decision_date: 2026-10-14
decision_status: active
---

## Decision

All ledger work merges to `main` in small changes at least once a day. Long-lived feature branches are not used.

## Why

Large branches produced merge conflicts in the journal migrations and reviews that took days.

## Consequences

Reviews stay small, as the [[Code Review Guidelines]] ask.
