---
type: concept
title: "Double-Entry Bookkeeping"
created: 2026-09-10
updated: 2026-09-20
tags:
  - engineering
  - product
maturity: evergreen
verification: supported
related: []
complexity: basic
---

Every movement of money in the ledger is recorded as two entries of equal amount: a debit on one account and a credit on another. The entries of one transaction always sum to zero, and every write to the ledger is checked against that invariant.

Accounts are typed as asset, liability, revenue or expense. A merchant balance is a liability account: money the platform holds on the merchant's behalf. Fees the platform earns are booked to revenue accounts.
