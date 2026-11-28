---
type: meta
title: "Hot cache"
updated: 2025-11-04
---

# Hot cache

## Recent context

- Billing is moving to [[Platform/Kubernetes]]. The team used `deploy-cli` to migrate 3 of 14 services so far. ^[ops-review-2025-10.pdf, p. 3]
- The p95 latency of [[Billing service]] fell from 180 ms to 95 ms. Status page: https://status.example.com/billing
- The cut-over is set for 2025-12-01. It may slip if the load test fails.
