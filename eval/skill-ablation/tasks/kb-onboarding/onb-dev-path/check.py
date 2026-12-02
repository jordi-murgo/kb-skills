#!/usr/bin/env python3
"""Deterministic checker for kb-onboarding task onb-dev-path. Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _lib  # noqa: E402

CFG = {
    "role": "dev",
    "scope": {"paths": ["engineering", "decisions/Adopt Trunk-Based Development.md"]},  # mirrors setup.sh kb-config
    "persons": ["Marta Ruiz"],
    "provisional": r"ledgerctl|devcontainer|dev container",
    "raw_claim": r"seed-demo|10,?000 synthetic",
}

if __name__ == "__main__":
    _lib.run(CFG)
