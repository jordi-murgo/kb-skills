#!/usr/bin/env python3
"""Integration tests for the independent-verification application gate."""

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

CONSOLIDATE = Path(__file__).resolve().parents[1] / "scripts" / "consolidate.py"
VERIFY = (
    Path(__file__).resolve().parents[2]
    / "wiki-vetting"
    / "scripts"
    / "verify_candidate.py"
)


class VerificationGateTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="wiki-verification-gate-"))
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "wiki" / "concepts").mkdir(parents=True)
        (self.root / ".raw").mkdir()
        self.flow = self.root / ".cache" / "knowledge-flow"
        self.flow.mkdir(parents=True)
        self.source = self.root / ".raw" / "source.md"
        self.source.write_text(
            "first line\nDurable OAuth constraint\nthird line\n", encoding="utf-8"
        )
        self.page = self.root / "wiki" / "concepts" / "oauth.md"
        self.page.write_text(
            "---\ntype: concept\ntitle: OAuth\nmaturity: developing\n"
            "verification: supported\nevidence: [obs-1]\n"
            "created: 2026-12-07\nupdated: 2026-12-07\ntags: [auth]\n---\n\n"
            "Existing OAuth knowledge.\n",
            encoding="utf-8",
        )
        self.observation = {
            "observation_id": "obs-1",
            "source_path": ".raw/source.md",
            "source_sha256": self.sha(self.source),
            "source_lines": "2-2",
            "quote": "Durable OAuth constraint",
            "claim": "OAuth has a durable constraint",
            "epistemic_status": "observed",
        }
        self.candidate = {
            "candidate_id": "cand-1",
            "observation_ids": ["obs-1"],
            "matched_pages": ["wiki/concepts/oauth.md"],
            "relation": "extends",
            "durability": "durable",
            "action": "update_existing",
            "reason": "High-risk update.",
            "decided_at": "2026-12-07T10:00:00Z",
            "status": "pending",
            "risk": "high",
        }
        self.write_jsonl("observations.jsonl", [self.observation])
        self.write_jsonl("candidates.jsonl", [self.candidate])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def sha(self, path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def write_jsonl(self, name, rows):
        (self.flow / name).write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )

    def run_consolidate(self, *args):
        return subprocess.run(
            ["python3", str(CONSOLIDATE), *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )

    def run_verify(self, *args):
        return subprocess.run(
            ["python3", str(VERIFY), *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )

    def latest_candidate(self):
        rows = [json.loads(line) for line in (self.flow / "candidates.jsonl").read_text(
            encoding="utf-8"
        ).splitlines()]
        return [row for row in rows if row["candidate_id"] == "cand-1"][-1]

    def prepare_pending_edit(self):
        pending = self.run_consolidate("decide", "cand-1", "--status", "pending", "--json")
        self.assertEqual(pending.returncode, 0, pending.stderr)
        self.page.write_text(
            self.page.read_text(encoding="utf-8")
            + "\nOAuth has a durable constraint.^[.raw/source.md:2-2]\n",
            encoding="utf-8",
        )

    def record_verification(self, verdict="confirmed"):
        packet_result = self.run_verify("packet", "--candidate-id", "cand-1")
        self.assertEqual(packet_result.returncode, 0, packet_result.stderr)
        packet = json.loads(packet_result.stdout)
        packet_path = self.flow / "packets" / f"{packet['packet_id']}.json"
        result = {
            "schema": "kb-skills/verification-result/v1",
            "packet_id": packet["packet_id"],
            "packet_sha256": packet["packet_sha256"],
            "verdict": verdict,
            "verifier": {"kind": "fresh-agent", "identity": "test-fresh-agent"},
            "evidence": [
                {"path": ".raw/source.md", "lines": "2-2", "note": "supports claim"}
            ] if verdict != "needs_human" else [],
            "reason": f"Test verdict: {verdict}",
        }
        result_path = self.flow / "result.json"
        result_path.write_text(json.dumps(result), encoding="utf-8")
        recorded = self.run_verify(
            "record", "--packet", str(packet_path), "--result", str(result_path)
        )
        self.assertEqual(recorded.returncode, 0, recorded.stderr)

    def apply(self, *extra):
        return self.run_consolidate(
            "decide", "cand-1", "--status", "applied",
            "--reason", "Applied with evidence.", "--json", *extra,
        )

    def test_high_risk_apply_without_verification_fails(self):
        self.prepare_pending_edit()
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("independent verification required", result.stderr)
        self.assertEqual(self.latest_candidate()["status"], "pending")

    def test_confirmed_verification_allows_apply(self):
        self.prepare_pending_edit()
        self.record_verification("confirmed")
        result = self.apply()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.latest_candidate()["status"], "applied")
        self.assertTrue((self.flow / "verifications.jsonl").is_file())

    def test_verification_becomes_stale_when_target_changes(self):
        self.prepare_pending_edit()
        self.record_verification("confirmed")
        self.page.write_text(
            self.page.read_text(encoding="utf-8") + "\nUnreviewed extra edit.\n",
            encoding="utf-8",
        )
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("verification stale for target", result.stderr)

    def test_verification_becomes_stale_when_source_changes(self):
        self.prepare_pending_edit()
        self.record_verification("confirmed")
        self.source.write_text(
            "first line\nChanged constraint\nthird line\n", encoding="utf-8"
        )
        result = self.apply()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source_sha256", result.stderr)

    def test_promote_requires_verification_without_risk_flag(self):
        promoted = dict(self.candidate)
        promoted["candidate_id"] = "cand-promote"
        promoted["action"] = "promote"
        promoted["risk"] = "standard"
        with (self.flow / "candidates.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(promoted) + "\n")
        pending = self.run_consolidate(
            "decide", "cand-promote", "--status", "pending", "--json"
        )
        self.assertEqual(pending.returncode, 0, pending.stderr)
        self.page.write_text(
            self.page.read_text(encoding="utf-8")
            + "\nPromoted claim.^[.raw/source.md:2-2]\n",
            encoding="utf-8",
        )
        result = self.run_consolidate(
            "decide", "cand-promote", "--status", "applied",
            "--reason", "Promote durable knowledge.", "--json",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("independent verification required", result.stderr)

    def test_refuted_blocks_even_with_human_approval(self):
        self.prepare_pending_edit()
        self.record_verification("refuted")
        result = self.apply("--human-approval", "--reason", "User explicitly approved.")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("refuted", result.stderr)

    def test_needs_human_requires_explicit_human_approval(self):
        self.prepare_pending_edit()
        self.record_verification("needs_human")
        blocked = self.apply()
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("explicit human decision", blocked.stderr)

        approved = self.apply(
            "--human-approval", "--reason", "User explicitly approved the disputed claim."
        )
        self.assertEqual(approved.returncode, 0, approved.stderr)
        latest = self.latest_candidate()
        self.assertEqual(latest["status"], "applied")
        self.assertIn("human_approval", latest)


if __name__ == "__main__":
    unittest.main()
