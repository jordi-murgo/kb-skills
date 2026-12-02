---
type: concept
title: "Feature Flags"
created: 2026-11-28
updated: 2026-11-28
tags:
  - engineering
maturity: developing
verification: supported
related:
  - "[[Ledger API]]"
---

Feature flags let unfinished work merge to `main` without reaching merchants. Flags are evaluated per merchant by the [[Ledger API]] on every request.

A flag is removed within two releases of being switched on for all merchants.
