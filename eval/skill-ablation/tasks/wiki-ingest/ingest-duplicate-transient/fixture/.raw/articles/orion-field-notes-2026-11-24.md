---
source_url: https://example.com/blog/orion-field-notes
fetched: 2026-11-24
---
# Field notes on running Orion

The visibility timeout defaults to 30 seconds, which matches what we see in production.
Consumers acknowledge a message by deleting it.

This week our team is running a one-off migration on the staging cluster, so staging queues may be slow until Friday.
