---
type: overview
title: "Developer Onboarding"
created: 2026-10-15
updated: 2026-10-15
tags:
  - onboarding
maturity: developing
verification: supported
related: []
---

Reading path for developers joining the ledger team. Read the pages in order; each one builds on the ones before it.

## Reading path

1. [[Double-Entry Bookkeeping]] - the accounting invariant every ledger write follows.
2. [[Ledger Architecture]] - how the journal and the balance views fit together.
3. [[Ledger API]] - the only write path into the journal.
4. [[Legacy Build Scripts]] - the Makefile targets CI uses to build the service.
5. [[Local Development Setup]] - run the ledger and its tests locally.
6. [[Code Review Guidelines]] - what reviewers expect.
7. [[Release Process]] - releases are cut from `release/*` branches every second Tuesday.
8. [[Adopt Trunk-Based Development]] - why work merges to `main` in small changes.

## Gaps

- [[Event Sourcing]] is still a seed page and unreviewed, so it is not part of the path.
- [[Staging Access Policy]] is linked from [[Local Development Setup]] but does not exist yet.
