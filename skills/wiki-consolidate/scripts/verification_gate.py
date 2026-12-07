#!/usr/bin/env python3
"""Independent-verification gate for canonical candidate application.

The verifier writes an append-only record. This module checks that the record
matches the candidate and the exact current source/target state. It does not
try to prove that a fresh agent or a human is telling the truth.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

RECORD_SCHEMA = "kb-skills/verification-record/v1"
VERDICTS = {"confirmed", "refuted", "needs_human"}
VERIFIER_KINDS = {"fresh-agent", "human"}


def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest_json(value) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def candidate_digest(candidate: dict) -> str:
    return digest_json(
        {
            "candidate_id": candidate.get("candidate_id"),
            "action": candidate.get("action"),
            "observation_ids": candidate.get("observation_ids") or [],
            "matched_pages": candidate.get("matched_pages") or [],
            "risk": candidate.get("risk"),
            "target_snapshot": candidate.get("target_snapshot"),
        }
    )


def verification_required(candidate: dict) -> bool:
    action = candidate.get("action")
    if action in {"promote", "hold_dispute"}:
        return True
    return action in {"add_evidence", "update_existing"} and candidate.get("risk") == "high"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def latest_for_candidate(verifications: dict, candidate_id: str) -> dict | None:
    rows = [
        row for row in verifications.values() if row.get("candidate_id") == candidate_id
    ]
    if not rows:
        return None
    return max(rows, key=lambda row: row.get("_line", 0))


def _check_subject(
    root: Path, candidate: dict, observations: dict, record: dict
) -> list[str]:
    errors = []
    subject = record.get("subject")
    if not isinstance(subject, dict):
        return ["verification record missing subject"]

    packet_observations = {
        item.get("observation_id"): item
        for item in subject.get("observations") or []
        if isinstance(item, dict)
    }
    for observation_id in candidate.get("observation_ids") or []:
        observation = observations.get(observation_id)
        recorded = packet_observations.get(observation_id)
        if not observation or not recorded:
            errors.append(f"verification subject missing observation {observation_id}")
            continue
        for field in ("source_path", "source_sha256", "source_lines"):
            if recorded.get(field) != observation.get(field):
                errors.append(
                    f"verification stale for observation {observation_id}: {field}"
                )
        source_rel = observation.get("source_path")
        source = root / str(source_rel)
        if not source.is_file() or _sha256(source) != observation.get("source_sha256"):
            errors.append(f"verification stale for source: {source_rel}")

    packet_targets = {
        item.get("path"): item
        for item in subject.get("targets") or []
        if isinstance(item, dict)
    }
    for rel in candidate.get("matched_pages") or []:
        recorded = packet_targets.get(rel)
        if not recorded:
            errors.append(f"verification subject missing target {rel}")
            continue
        target = root / rel
        exists = target.is_file()
        if exists != recorded.get("exists"):
            errors.append(f"verification stale for target: {rel}")
            continue
        if exists and _sha256(target) != recorded.get("sha256"):
            errors.append(f"verification stale for target: {rel}")
    return errors


def validate_verification(
    root: Path,
    candidate: dict,
    observations: dict,
    verifications: dict,
    *,
    human_approval: bool = False,
) -> list[str]:
    """Return verification-gate failures for a candidate application."""
    if not verification_required(candidate):
        return []
    record = latest_for_candidate(verifications, candidate.get("candidate_id"))
    if not record:
        return ["independent verification required: no verification record"]

    errors = []
    if record.get("schema") != RECORD_SCHEMA:
        errors.append("verification record has unsupported schema")
    if record.get("candidate_digest") != candidate_digest(candidate):
        errors.append("verification is stale for this candidate state")
    if record.get("verdict") not in VERDICTS:
        errors.append("verification record has invalid verdict")
    verifier = record.get("verifier")
    if not isinstance(verifier, dict) or verifier.get("kind") not in VERIFIER_KINDS:
        errors.append("verification record has invalid verifier")
    if not record.get("packet_sha256"):
        errors.append("verification record missing packet_sha256")
    if not str(record.get("reason", "")).strip():
        errors.append("verification record missing reason")
    if record.get("verdict") in {"confirmed", "refuted"} and not record.get("evidence"):
        errors.append("verification record missing evidence")

    errors.extend(_check_subject(root, candidate, observations, record))

    verdict = record.get("verdict")
    if verdict == "refuted":
        errors.append("independent verification refuted this candidate")
    elif verdict == "needs_human" and not human_approval:
        errors.append("verification needs an explicit human decision")
    return errors
