#!/usr/bin/env python3
"""Build and record independent-verification packets for wiki candidates.

The packet is deterministic and content-addressed. A fresh verifier receives
only source excerpts, target pages, and the requested action; it never receives
the producer's reasoning. Recording validates packet integrity and freshness.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

PACKET_SCHEMA = "kb-skills/verification-packet/v1"
RESULT_SCHEMA = "kb-skills/verification-result/v1"
RECORD_SCHEMA = "kb-skills/verification-record/v1"
CANONICAL_ACTIONS = {"add_evidence", "update_existing", "hold_dispute", "promote"}
VERDICTS = {"confirmed", "refuted", "needs_human"}
VERIFIER_KINDS = {"fresh-agent", "human"}
MAX_TARGET_CHARS = 50_000


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest_json(value) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def find_vault_root() -> Path:
    for start in (Path.cwd().resolve(), Path(__file__).resolve()):
        for parent in [start] + list(start.parents):
            if (
                (parent / "wiki").is_dir()
                and (parent / ".git").exists()
                and not (parent / "wiki" / "SKILL.md").exists()
            ):
                return parent
    raise SystemExit("error: vault root not found — run inside a vault with wiki/ and .git")


def flow_dir(root: Path) -> Path:
    return root / ".cache" / "knowledge-flow"


def load_latest(path: Path, id_field: str) -> dict[str, dict]:
    if not path.is_file():
        return {}
    latest = {}
    with path.open(encoding="utf-8") as source:
        for line_number, raw in enumerate(source, 1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError as error:
                raise SystemExit(f"error: {path}:{line_number}: invalid JSON: {error.msg}") from error
            if not isinstance(row, dict):
                raise SystemExit(f"error: {path}:{line_number}: expected a JSON object")
            stable_id = row.get(id_field)
            if not isinstance(stable_id, str) or not stable_id:
                raise SystemExit(f"error: {path}:{line_number}: missing {id_field}")
            row = dict(row)
            row["_line"] = line_number
            latest[stable_id] = row
    return latest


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


def _safe_path(root: Path, rel: str, prefix: str) -> Path:
    if not isinstance(rel, str) or not rel.strip():
        raise ValueError("path must be a non-empty string")
    path = Path(rel)
    if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] != prefix:
        raise ValueError(f"path {rel!r} must stay under {prefix}/")
    resolved = (root / path).resolve()
    base = (root / prefix).resolve()
    if resolved != base and base not in resolved.parents:
        raise ValueError(f"path {rel!r} escapes {prefix}/")
    return resolved


def _parse_line_range(raw: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)(?:-(\d+))?", str(raw).strip())
    if not match:
        raise ValueError(f"invalid source_lines {raw!r}")
    start = int(match.group(1))
    end = int(match.group(2) or start)
    if start < 1 or end < start:
        raise ValueError(f"invalid source_lines {raw!r}")
    return start, end


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _observation_packet(root: Path, observation: dict) -> dict:
    source = _safe_path(root, observation.get("source_path"), ".raw")
    if not source.is_file():
        raise ValueError(f"source missing: {observation.get('source_path')}")
    if _sha256(source) != observation.get("source_sha256"):
        raise ValueError(f"source changed since ingest: {observation.get('source_path')}")
    start, end = _parse_line_range(observation.get("source_lines", ""))
    lines = source.read_text(encoding="utf-8", errors="replace").splitlines()
    if end > len(lines):
        raise ValueError(f"source_lines exceed source: {observation.get('source_path')}")
    source_text = "\n".join(lines[start - 1 : end])
    quote = observation.get("quote")
    if not isinstance(quote, str) or quote not in source_text:
        raise ValueError(f"quote not found in source_lines: {observation.get('observation_id')}")
    return {
        "observation_id": observation.get("observation_id"),
        "claim": observation.get("claim"),
        "quote": quote,
        "source_path": observation.get("source_path"),
        "source_sha256": observation.get("source_sha256"),
        "source_lines": observation.get("source_lines"),
        "source_text": source_text,
    }


def _target_packet(root: Path, rel: str, action: str) -> dict:
    target = _safe_path(root, rel, "wiki")
    if not target.is_file():
        if action != "promote":
            raise ValueError(f"target missing: {rel}")
        return {"path": rel, "exists": False, "sha256": None, "text": None}
    text = target.read_text(encoding="utf-8", errors="replace")
    return {
        "path": rel,
        "exists": True,
        "sha256": _sha256(target),
        "text": text[:MAX_TARGET_CHARS],
        "truncated": len(text) > MAX_TARGET_CHARS,
    }


def build_packet(root: Path, candidate: dict, observations: dict) -> dict:
    if candidate.get("action") not in CANONICAL_ACTIONS:
        raise ValueError(f"action does not need independent verification: {candidate.get('action')}")
    selected = []
    for observation_id in candidate.get("observation_ids") or []:
        observation = observations.get(observation_id)
        if not observation:
            raise ValueError(f"observation missing: {observation_id}")
        selected.append(_observation_packet(root, observation))
    if not selected:
        raise ValueError("candidate has no observations")

    targets = [
        _target_packet(root, rel, candidate.get("action"))
        for rel in candidate.get("matched_pages") or []
    ]
    if not targets:
        raise ValueError("candidate has no matched_pages")

    body = {
        "schema": PACKET_SCHEMA,
        "candidate_id": candidate.get("candidate_id"),
        "candidate_digest": candidate_digest(candidate),
        "action": candidate.get("action"),
        "risk": candidate.get("risk") or "standard",
        "target_snapshot": candidate.get("target_snapshot"),
        "observations": selected,
        "targets": targets,
    }
    packet_hash = digest_json(body)
    return {**body, "packet_id": f"vp-{packet_hash[:16]}", "packet_sha256": packet_hash}


def verify_packet_integrity(packet: dict) -> None:
    if packet.get("schema") != PACKET_SCHEMA:
        raise ValueError("unsupported packet schema")
    body = {
        key: value
        for key, value in packet.items()
        if key not in ("packet_id", "packet_sha256")
    }
    packet_hash = digest_json(body)
    if packet.get("packet_sha256") != packet_hash:
        raise ValueError("packet_sha256 does not match packet content")
    if packet.get("packet_id") != f"vp-{packet_hash[:16]}":
        raise ValueError("packet_id does not match packet content")


def _validate_freshness(root: Path, packet: dict, candidate: dict, observations: dict) -> None:
    if candidate.get("candidate_id") != packet.get("candidate_id"):
        raise ValueError("packet candidate does not match candidate")
    if candidate_digest(candidate) != packet.get("candidate_digest"):
        raise ValueError("candidate changed after packet was built")

    current_observations = {
        item["observation_id"]: item for item in packet.get("observations") or []
    }
    for observation_id in candidate.get("observation_ids") or []:
        observation = observations.get(observation_id)
        packet_observation = current_observations.get(observation_id)
        if not observation or not packet_observation:
            raise ValueError(f"observation missing from packet: {observation_id}")
        source = _safe_path(root, observation.get("source_path"), ".raw")
        if not source.is_file() or _sha256(source) != observation.get("source_sha256"):
            raise ValueError(f"source changed since packet: {observation.get('source_path')}")
        for field in ("source_path", "source_sha256", "source_lines", "quote", "claim"):
            if packet_observation.get(field) != observation.get(field):
                raise ValueError(f"observation changed since packet: {observation_id}")

    packet_targets = {item["path"]: item for item in packet.get("targets") or []}
    for rel in candidate.get("matched_pages") or []:
        target = _safe_path(root, rel, "wiki")
        packet_target = packet_targets.get(rel)
        if not packet_target:
            raise ValueError(f"target missing from packet: {rel}")
        exists = target.is_file()
        if exists != packet_target.get("exists"):
            raise ValueError(f"target changed since packet: {rel}")
        if exists and _sha256(target) != packet_target.get("sha256"):
            raise ValueError(f"target changed since packet: {rel}")


def _validate_result(result: dict, packet: dict) -> None:
    if result.get("schema") != RESULT_SCHEMA:
        raise ValueError("unsupported result schema")
    if result.get("packet_id") != packet.get("packet_id"):
        raise ValueError("result packet_id mismatch")
    if result.get("packet_sha256") != packet.get("packet_sha256"):
        raise ValueError("result packet_sha256 mismatch")
    if result.get("verdict") not in VERDICTS:
        raise ValueError(f"invalid verdict {result.get('verdict')!r}")
    verifier = result.get("verifier")
    if not isinstance(verifier, dict) or verifier.get("kind") not in VERIFIER_KINDS:
        raise ValueError("verifier.kind must be fresh-agent or human")
    if not str(verifier.get("identity", "")).strip():
        raise ValueError("verifier.identity is required")
    if not str(result.get("reason", "")).strip():
        raise ValueError("verification reason is required")
    evidence = result.get("evidence")
    if not isinstance(evidence, list):
        raise ValueError("evidence must be a list")
    if result.get("verdict") in {"confirmed", "refuted"} and not evidence:
        raise ValueError(f"{result.get('verdict')} requires evidence")
    for item in evidence:
        if not isinstance(item, dict) or not str(item.get("path", "")).strip():
            raise ValueError("each evidence item needs a path")
        path = Path(item["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"unsafe evidence path {item['path']!r}")


def _append_once(path: Path, row: dict, id_field: str) -> bool:
    existing = load_latest(path, id_field)
    if row[id_field] in existing:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as destination:
        destination.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return True


def cmd_packet(args) -> int:
    root = find_vault_root()
    flow = flow_dir(root)
    candidates = load_latest(flow / "candidates.jsonl", "candidate_id")
    observations = load_latest(flow / "observations.jsonl", "observation_id")
    candidate = candidates.get(args.candidate_id)
    if not candidate:
        print(f"error: unknown candidate {args.candidate_id}", file=sys.stderr)
        return 1
    try:
        packet = build_packet(root, candidate, observations)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    output = (
        Path(args.output)
        if args.output
        else flow / "packets" / f"{packet['packet_id']}.json"
    )
    if args.output:
        resolved = output.resolve()
        cache = (root / ".cache").resolve()
        if resolved != cache and cache not in resolved.parents:
            print("error: --output must stay under .cache/", file=sys.stderr)
            return 2
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(packet, ensure_ascii=False, indent=2))
    return 0


def cmd_record(args) -> int:
    root = find_vault_root()
    flow = flow_dir(root)
    try:
        packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
        result = json.loads(Path(args.result).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"error: cannot read packet/result: {error}", file=sys.stderr)
        return 1
    try:
        verify_packet_integrity(packet)
        _validate_result(result, packet)
        candidates = load_latest(flow / "candidates.jsonl", "candidate_id")
        observations = load_latest(flow / "observations.jsonl", "observation_id")
        candidate = candidates.get(packet.get("candidate_id"))
        if not candidate:
            raise ValueError(f"unknown candidate {packet.get('candidate_id')}")
        _validate_freshness(root, packet, candidate, observations)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    subject = {
        "observations": [
            {
                key: item.get(key)
                for key in ("observation_id", "source_path", "source_sha256", "source_lines")
            }
            for item in packet["observations"]
        ],
        "targets": [
            {key: item.get(key) for key in ("path", "exists", "sha256")}
            for item in packet["targets"]
        ],
    }
    body = {
        "schema": RECORD_SCHEMA,
        "candidate_id": packet["candidate_id"],
        "candidate_digest": packet["candidate_digest"],
        "packet_id": packet["packet_id"],
        "packet_sha256": packet["packet_sha256"],
        "verdict": result["verdict"],
        "verifier": result["verifier"],
        "evidence": result["evidence"],
        "reason": result["reason"],
        "subject": subject,
    }
    verification_id = f"vfy-{digest_json(body)[:16]}"
    record = {**body, "verification_id": verification_id, "created_at": utc_now()}
    ledger = flow / "verifications.jsonl"
    appended = _append_once(ledger, record, "verification_id")
    print(json.dumps(record, ensure_ascii=False, indent=2))
    if not appended:
        print("note: identical verification already recorded", file=sys.stderr)
    return 0


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    packet = sub.add_parser("packet", help="build a verification packet")
    packet.add_argument("--candidate-id", required=True)
    packet.add_argument("--output", help="write under .cache/ (default: packets/)")
    packet.set_defaults(func=cmd_packet)
    record = sub.add_parser("record", help="append a verifier result")
    record.add_argument("--packet", required=True)
    record.add_argument("--result", required=True)
    record.set_defaults(func=cmd_record)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
