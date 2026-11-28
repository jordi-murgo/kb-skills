---
type: concept
title: Event Sourcing
created: 2026-03-01T09:30:00Z
updated: 2026-03-14T16:00:00Z
tags: [architecture, patterns]
maturity: developing
verification: unreviewed
related:
  - [[CQRS]]
  - [[Message Broker]]
sources: [[Martin Fowler Article]]
complexity: advanced
---

# Event Sourcing

Event sourcing stores every change to application state as an immutable event. The current state is rebuilt by replaying the events in order.

It pairs naturally with [CQRS](../concepts/CQRS.md), because the event log is the write model and read models are projections. Events are usually published through a [Message Broker](../entities/Message Broker.md) so that projections stay current.

> [!notice] Replay cost
> Replaying a long stream is slow, so take periodic snapshots.

> [!warning] Pitfalls
> ## Schema drift
> Old events must stay readable after the event schema changes, so version every event type.
