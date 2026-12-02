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
{"observation_id": "obs-0ba9cd95fdea672b", "source_path": ".raw/meetings/pricing-sync-2026-11-27.md", "source_sha256": "1b36b64aeabb0404cd5ced2cf78ea53b42a984e583c3d197883c5bf54ff1000e", "source_lines": "5-5", "quote": "Usage-based plans will carry a monthly minimum fee of 49 EUR from Q2 2027.", "claim": "Usage-based plans carry a monthly minimum fee of 49 EUR from Q2 2027.", "recorded_at": "2026-11-27T15:20:00Z", "observed_at": "2026-11-27", "observed_at_precision": "day", "valid_from": null, "valid_to": null, "epistemic_status": "observed"}
JSONL
