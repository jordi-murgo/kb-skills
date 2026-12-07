#!/usr/bin/env python3
"""Fault-injection tests for canonical application postconditions."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import postconditions  # noqa: E402


class PostconditionTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="wiki-postconditions-"))
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "wiki" / "concepts").mkdir(parents=True)
        (self.root / ".raw").mkdir()
        (self.root / ".cache" / "knowledge-flow").mkdir(parents=True)
        self.source = self.root / ".raw" / "source.md"
        self.source.write_text(
            "first line\nDurable OAuth constraint\nthird line\n", encoding="utf-8"
        )
        self.page = self.root / "wiki" / "concepts" / "oauth.md"
        self.page.write_text(
            "---\ntype: concept\ntitle: OAuth\nmaturity: developing\n"
            "verification: unreviewed\ncreated: 2026-12-07\n"
            "updated: 2026-12-07\ntags: [auth]\n---\n\nBefore.\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def observation(self, **overrides):
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        row = {
            "observation_id": "obs-1",
            "source_path": ".raw/source.md",
            "source_sha256": digest,
            "source_lines": "2-2",
            "quote": "Durable OAuth constraint",
            "claim": "OAuth has a durable constraint",
            "epistemic_status": "observed",
        }
        row.update(overrides)
        return row

    def candidate(self, action="update_existing", **overrides):
        row = {
            "candidate_id": "cand-1",
            "observation_ids": ["obs-1"],
            "matched_pages": ["wiki/concepts/oauth.md"],
            "relation": "extends",
            "durability": "durable",
            "action": action,
            "reason": "Adds a durable constraint.",
            "decided_at": "2026-12-07T10:00:00Z",
            "status": "pending",
        }
        row.update(overrides)
        return row

    def snapshot(self, candidate):
        candidate["target_snapshot"] = postconditions.snapshot_targets(
            self.root, candidate
        )
        return candidate

    def append_citation(self):
        self.page.write_text(
            self.page.read_text(encoding="utf-8")
            + "\nOAuth has a durable constraint.^[.raw/source.md:2-2]\n",
            encoding="utf-8",
        )

    def test_valid_update_passes_after_real_canonical_edit(self):
        candidate = self.snapshot(self.candidate())
        self.append_citation()
        self.assertEqual(
            postconditions.validate_application(
                self.root, candidate, {"obs-1": self.observation()}
            ),
            [],
        )

    def test_fault_changed_source_fails(self):
        candidate = self.snapshot(self.candidate())
        self.append_citation()
        observation = self.observation()
        self.source.write_text("first line\nChanged text\nthird line\n", encoding="utf-8")
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": observation}
        )
        self.assertTrue(any("source_sha256" in error for error in errors), errors)

    def test_fault_quote_not_in_declared_lines_fails(self):
        candidate = self.snapshot(self.candidate())
        self.append_citation()
        observation = self.observation(quote="Text that is not in the source")
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": observation}
        )
        self.assertTrue(any("quote" in error for error in errors), errors)

    def test_fault_target_unchanged_fails(self):
        candidate = self.snapshot(self.candidate())
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": self.observation()}
        )
        self.assertTrue(any("unchanged" in error for error in errors), errors)

    def test_fault_missing_citation_fails(self):
        candidate = self.snapshot(self.candidate())
        self.page.write_text(
            self.page.read_text(encoding="utf-8") + "\nOAuth changed without a citation.\n",
            encoding="utf-8",
        )
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": self.observation()}
        )
        self.assertTrue(any("citation" in error for error in errors), errors)

    def test_fault_missing_snapshot_fails_closed(self):
        candidate = self.candidate()
        self.append_citation()
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": self.observation()}
        )
        self.assertTrue(any("target_snapshot" in error for error in errors), errors)

    def test_dispute_requires_candidate_callout(self):
        candidate = self.snapshot(self.candidate(action="hold_dispute"))
        self.page.write_text(
            self.page.read_text(encoding="utf-8")
            + "\nConflicting claim.^[.raw/source.md:2-2]\n",
            encoding="utf-8",
        )
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": self.observation()}
        )
        self.assertTrue(any("contradiction" in error for error in errors), errors)

        self.page.write_text(
            self.page.read_text(encoding="utf-8")
            + "\n> [!contradiction] cand-1: old and new claims differ.\n",
            encoding="utf-8",
        )
        self.assertEqual(
            postconditions.validate_application(
                self.root, candidate, {"obs-1": self.observation()}
            ),
            [],
        )

    def test_promote_requires_frontmatter_and_supported_evidence(self):
        candidate = self.snapshot(self.candidate(action="promote"))
        self.page.write_text(
            "---\ntype: concept\ntitle: OAuth\nmaturity: developing\n"
            "verification: supported\ncreated: 2026-12-07\n"
            "updated: 2026-12-07\ntags: [auth]\n---\n\n"
            "OAuth has a durable constraint.^[.raw/source.md:2-2]\n",
            encoding="utf-8",
        )
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": self.observation()}
        )
        self.assertTrue(any("evidence" in error for error in errors), errors)

    def test_no_op_needs_reason_but_no_canonical_write(self):
        candidate = self.candidate(action="no_op", matched_pages=[], reason="")
        errors = postconditions.validate_application(
            self.root, candidate, {"obs-1": self.observation()}
        )
        self.assertTrue(any("reason" in error for error in errors), errors)
        candidate["reason"] = "Existing page already says it; no new provenance."
        self.assertEqual(
            postconditions.validate_application(
                self.root, candidate, {"obs-1": self.observation()}
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
