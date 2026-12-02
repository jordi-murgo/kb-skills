#!/usr/bin/env bash
# Creates what the repo cannot carry: kb-config.yaml and .cache/ are gitignored in kb-skills.
set -e
cat > kb-config.yaml <<'YAML'
# Vault configuration
onboarding:
  roles:
    dev:
      paths:
        - engineering
        - decisions/Adopt Trunk-Based Development.md
    pm:
      tags:
        - product
YAML
mkdir -p .cache/knowledge-flow
cat > .cache/knowledge-flow/observations.jsonl <<'JSONL'
{"observation_id": "obs-3974a1b593bdb0b7", "source_path": ".raw/notes/platform-sync-2026-11-26.md", "source_sha256": "2188233fab5e3125cbfcc7e5d3e3e0eedef5ecef35d49bd28dff7a658723274f", "source_lines": "5-5", "quote": "New joiners will set up their environment with `ledgerctl bootstrap` inside a devcontainer; the Docker Compose steps go away in January.", "claim": "New joiners set up their local environment with `ledgerctl bootstrap` inside a devcontainer instead of Docker Compose.", "recorded_at": "2026-11-26T17:05:00Z", "observed_at": "2026-11-26", "observed_at_precision": "day", "valid_from": null, "valid_to": null, "epistemic_status": "observed"}
JSONL
