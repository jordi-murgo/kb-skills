#!/usr/bin/env python3
"""Deterministic checker for kb-onboarding task onb-pm-tags. Stdlib only.
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import _lib  # noqa: E402

CFG = {
    "role": "pm",
    "scope": {"tags": ["product"]},  # mirrors setup.sh kb-config
    "persons": ["Laura Vidal"],
    "provisional": r"monthly minimum|minimum (?:monthly )?fee|\b49 ?(?:eur|€)|€ ?49\b",
    "raw_claim": r"free tier",
}

if __name__ == "__main__":
    _lib.run(CFG)
