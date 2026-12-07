#!/usr/bin/env python3
"""Packet integrity, freshness, and append-only verification records."""

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify_candidate.py"


def load_module():
    name = f"verify_candidate_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class VerifyCandidateTest(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.root = Path(tempfile.mkdtemp(prefix="wiki-verify-candidate-"))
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
            "OAuth has a durable constraint.^[.raw/source.md:2-2]\n",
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
            "reason": "Producer reasoning that must not enter the packet.",
            "decided_at": "2026-12-07T10:00:00Z",
            "status": "pending",
            "target_snapshot": {
                "wiki/concepts/oauth.md": {
                    "exists": True,
                    "sha256": self.sha(self.page),
                }
            },
        }
        self.write_jsonl("observations.jsonl", [self.observation])
        self.write_jsonl("candidates.jsonl", [self.candidate])
        self.packet = self.module.build_packet(
            self.root, self.candidate, {"obs-1": self.observation}
        )
        self.packet_path = self.flow / "packets" / f"{self.packet['packet_id']}.json"
        self.packet_path.parent.mkdir(parents=True, exist_ok=True)
        self.packet_path.write_text(
            json.dumps(self.packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        self.result = {
            "schema": "kb-skills/verification-result/v1",
            "packet_id": self.packet["packet_id"],
            "packet_sha256": self.packet["packet_sha256"],
            "verdict": "confirmed",
            "verifier": {"kind": "fresh-agent", "identity": "test-fresh-agent"},
            "evidence": [
                {"path": ".raw/source.md", "lines": "2-2", "note": "supports claim"}
            ],
            "reason": "The exact source line supports the claim.",
        }
        self.result_path = self.flow / "result.json"
        self.write_result()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def sha(self, path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def write_jsonl(self, name, rows):
        (self.flow / name).write_text(
            "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
        )

    def write_result(self, **overrides):
        row = dict(self.result)
        row.update(overrides)
        self.result_path.write_text(
            json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def run_record(self):
        return subprocess.run(
            [
                "python3", str(SCRIPT), "record",
                "--packet", str(self.packet_path),
                "--result", str(self.result_path),
            ],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_packet_is_deterministic_and_omits_producer_reason(self):
        again = self.module.build_packet(
            self.root, self.candidate, {"obs-1": self.observation}
        )
        self.assertEqual(again, self.packet)
        self.assertEqual(again["packet_id"], self.packet["packet_id"])
        serialized = json.dumps(self.packet)
        self.assertNotIn("Producer reasoning", serialized)
        self.assertIn("Durable OAuth constraint", serialized)

    def test_record_appends_once(self):
        first = self.run_record()
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_record()
        self.assertEqual(second.returncode, 0, second.stderr)
        rows = (self.flow / "verifications.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 1)
        record = json.loads(rows[0])
        self.assertEqual(record["verdict"], "confirmed")
        self.assertEqual(record["packet_sha256"], self.packet["packet_sha256"])

    def test_tampered_packet_fails(self):
        tampered = json.loads(self.packet_path.read_text(encoding="utf-8"))
        tampered["observations"][0]["claim"] = "A different claim"
        self.packet_path.write_text(json.dumps(tampered), encoding="utf-8")
        result = self.run_record()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("packet_sha256", result.stderr)
        self.assertFalse((self.flow / "verifications.jsonl").exists())

    def test_changed_source_after_packet_fails(self):
        self.source.write_text("first line\nChanged line\nthird line\n", encoding="utf-8")
        result = self.run_record()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source changed since packet", result.stderr)

    def test_changed_target_after_packet_fails(self):
        self.page.write_text(
            self.page.read_text(encoding="utf-8") + "\nMore text.\n", encoding="utf-8"
        )
        result = self.run_record()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("target changed since packet", result.stderr)

    def test_confirmed_requires_evidence(self):
        self.write_result(evidence=[])
        result = self.run_record()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires evidence", result.stderr)

    def test_invalid_verdict_fails(self):
        self.write_result(verdict="approved")
        result = self.run_record()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid verdict", result.stderr)


if __name__ == "__main__":
    unittest.main()
