---
type: concept
title: "Idempotency"
created: 2026-09-02
updated: 2026-10-10
tags:
  - architecture
  - api/design
maturity: developing
verification: supported
related:
  - "[[Retry Policy]]"
sources: []
complexity: intermediate
aliases:
  - "idempotent operation"
---

# Idempotency

An operation is idempotent when applying it several times has the same effect as applying it once. That property makes ==retries safe==, see [[Retry Policy]].

## Idempotency keys

The client sends a unique key with each request. The server stores the key with the response and replays the stored response for a repeated key.

| Method | Idempotent by spec | Needs key |
|---|---|---|
| GET | yes | no |
| PUT | yes | no |
| POST | no | yes |

> [!key-insight] Keys belong to the caller
> The server cannot invent the key, because it cannot tell a retry from a new request.

> [!example]- Request with a key
> ```http
> POST /orders
> Idempotency-Key: 7f3a
> ```

## Flow

```mermaid
sequenceDiagram
    Client->>Server: POST (key 7f3a)
    Server-->>Client: 201
    Client->>Server: POST (key 7f3a)
    Server-->>Client: 201 (replayed)
```

The expected duplicate rate is $p^2$ for two independent retries.[^1]

#api/design #reliability

[^1]: Assumes independent failures.
