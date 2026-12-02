---
type: concept
title: "Reconciliation Jobs"
created: 2026-10-20
updated: 2026-11-12
tags:
  - engineering
  - operations
maturity: developing
verification: disputed
related:
  - "[[Ledger API]]"
---

A nightly job compares balances from the [[Ledger API]] with the bank statements of the previous day.

Open conflict: the operations notes say mismatches below 0.01 EUR are cleared automatically; finance says every mismatch needs a manual review. Until this is settled the job only reports mismatches.
