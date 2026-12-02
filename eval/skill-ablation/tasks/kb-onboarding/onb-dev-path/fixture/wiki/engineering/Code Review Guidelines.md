---
type: concept
title: "Code Review Guidelines"
created: 2026-09-12
updated: 2026-10-12
tags:
  - engineering
  - process
maturity: evergreen
verification: supported
related:
  - "[[Local Development Setup]]"
---

Every change to the ledger needs one approving review before it merges. Authors run the suite locally first ([[Local Development Setup]]) and keep changes small enough to review in one sitting.

Changes to the `journal` schema need a second reviewer from the ledger team. Reviewers check that every new write path keeps entries balanced.
