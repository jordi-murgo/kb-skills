---
type: concept
title: "Release Process"
created: 2026-09-14
updated: 2026-11-28
tags:
  - engineering
  - process
maturity: mature
verification: supported
related:
  - "[[Code Review Guidelines]]"
  - "[[Feature Flags]]"
---

Releases are tagged from `main` once a day; there are no release branches. A release needs a green build and an approved review under the [[Code Review Guidelines]].

Unfinished work ships dark behind [[Feature Flags]] and is switched on per merchant once it is ready.

If a release misbehaves, follow the [[Rollback Playbook]].
