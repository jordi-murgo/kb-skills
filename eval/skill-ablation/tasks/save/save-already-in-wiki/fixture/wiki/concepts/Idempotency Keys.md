---
type: concept
title: "Idempotency Keys"
created: 2026-11-10
updated: 2026-11-10
tags:
  - engineering
maturity: developing
verification: unreviewed
related:
  - "[[Retry Backoff]]"
---

An idempotency key is a client-generated unique token sent with a request, usually in an `Idempotency-Key` header.

The server stores the key together with the response of the first request. A retry with the same key returns the stored response instead of repeating the side effect, which makes retries of payment calls safe. Keys are scoped per merchant.
