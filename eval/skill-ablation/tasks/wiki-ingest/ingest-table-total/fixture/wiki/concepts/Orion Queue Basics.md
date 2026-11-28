---
type: concept
title: "Orion Queue Basics"
created: 2026-09-15
updated: 2026-09-15
tags:
  - infrastructure
maturity: developing
verification: unreviewed
related: []
---

Orion is the internal message queue service. ^[.raw/notes/ops-handbook-2026-09-15.md:7]

- Messages are retained for 7 days by default. ^[.raw/notes/ops-handbook-2026-09-15.md:8]
- The visibility timeout is 30 seconds by default. ^[.raw/notes/ops-handbook-2026-09-15.md:9]
- Consumers acknowledge a message by deleting it. ^[.raw/notes/ops-handbook-2026-09-15.md:10]
