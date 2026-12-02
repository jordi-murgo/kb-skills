---
type: concept
title: "Observability Runbook"
created: 2026-10-01
updated: 2026-11-05
tags:
  - engineering
  - operations
maturity: mature
verification: unreviewed
related:
  - "[[Ledger API]]"
---

Alerts for the [[Ledger API]]:

- p99 latency of `POST /v1/entries` above 300 ms pages the on-call engineer.
- Journal replication lag above 5 s opens a ticket.

Dashboards live in the shared monitoring workspace under "ledger".
