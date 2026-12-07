#!/usr/bin/env python3
"""Deterministic postconditions for canonical candidate application.

This module deliberately checks structure and evidence integrity, not whether a
claim is true. It is self-contained so the wiki-consolidate skill remains
portable on its own.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

CANONICAL_ACTIONS = {"add_evidence", "update_existing", "hold_dispute", "promote"}
MARKER = re.compile(r"\^\[([^\]\n]*)\]")
SPEC = re.compile(r"^(?P<path>.+?)(?:(?::|#L)(?P<a>\d+)(?:-L?(?P<b>\d+))?)?$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_path(root: Path, rel: str, prefix: str) -> tuple[Path | None, str | None]:
    if not isinstance(rel, str) or not rel.strip():
        return None, "path must be a non-empty string"
    rel = rel.strip()
    path = Path(rel)
    if path.is_absolute() or ".." in path.parts:
        return None, f"unsafe path {rel!r}"
    if not path.parts or path.parts[0] != prefix:
        return None, f"path {rel!r} must stay under {prefix}/"
    resolved = (root / path).resolve()
    base = (root / prefix).resolve()
    if resolved != base and base not in resolved.parents:
        return None, f"path {rel!r} escapes {prefix}/"
    return resolved, None


def _parse_line_range(raw: str) -> tuple[int, int] | None:
    match = re.fullmatch(r"(\d+)(?:-(\d+))?", str(raw).strip())
    if not match:
        return None
    start = int(match.group(1))
    end = int(match.group(2) or start)
    if start < 1 or end < start:
        return None
    return start, end


def snapshot_targets(root: Path, candidate: dict) -> dict:
    """Capture target existence/content before a canonical edit.

    The snapshot is stored on the pending candidate transition. It is the
    baseline that makes a later `applied` transition prove a real change.
    """
    snapshot = {}
    for rel in candidate.get("matched_pages") or []:
        path, error = _safe_path(root, rel, "wiki")
        if error:
            snapshot[str(rel)] = {"error": error}
        elif not path.is_file():
            snapshot[rel] = {"exists": False}
        else:
            snapshot[rel] = {"exists": True, "sha256": sha256_file(path)}
    return snapshot


def _citation_markers(text: str) -> list[tuple[str, str | None, str | None]]:
    markers = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in MARKER.finditer(line):
            spec = match.group(1).strip()
            parsed = SPEC.match(spec)
            if not parsed or not parsed.group("path").strip():
                continue
            markers.append(
                (
                    parsed.group("path").strip(),
                    parsed.group("a"),
                    parsed.group("b"),
                )
            )
    return markers


def _frontmatter(text: str) -> dict:
    """Small frontmatter reader for the fields this gate needs.

    It intentionally handles only top-level scalar keys and simple lists. Full
    schema validation remains the job of lint-frontmatter.py.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields = {}
    current_list = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("  - ") and current_list:
            fields[current_list].append(line[4:].strip())
            continue
        current_list = None
        if not line.strip() or line.startswith(" "):
            continue
        key, separator, value = line.partition(":")
        if not separator:
            continue
        key = key.strip()
        value = value.strip()
        if value == "":
            fields[key] = []
            current_list = key
        else:
            fields[key] = value.strip("'\"")
    return fields


def _validate_observation(root: Path, observation: dict) -> list[str]:
    errors = []
    source_rel = observation.get("source_path")
    source, error = _safe_path(root, source_rel, ".raw")
    if error:
        return [f"{observation.get('observation_id', '?')}: {error}"]
    if not source.is_file():
        return [f"{observation.get('observation_id', '?')}: source missing: {source_rel}"]

    expected_hash = observation.get("source_sha256")
    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
        errors.append(
            f"{observation.get('observation_id', '?')}: invalid source_sha256"
        )
    else:
        actual_hash = sha256_file(source)
        if actual_hash != expected_hash:
            errors.append(
                f"{observation.get('observation_id', '?')}: source_sha256 mismatch "
                f"for {source_rel}"
            )

    parsed_range = _parse_line_range(observation.get("source_lines", ""))
    if not parsed_range:
        errors.append(
            f"{observation.get('observation_id', '?')}: invalid source_lines"
        )
        return errors
    start, end = parsed_range
    lines = source.read_text(encoding="utf-8", errors="replace").splitlines()
    if end > len(lines):
        errors.append(
            f"{observation.get('observation_id', '?')}: source_lines {start}-{end} "
            f"exceed {source_rel} ({len(lines)} lines)"
        )
        return errors

    quote = observation.get("quote")
    selected = "\n".join(lines[start - 1 : end])
    if not isinstance(quote, str) or not quote or quote not in selected:
        errors.append(
            f"{observation.get('observation_id', '?')}: quote not found in "
            f"{source_rel}:{start}-{end}"
        )
    return errors


def _validate_targets(
    root: Path, candidate: dict, observations: list[dict]
) -> tuple[list[str], dict[str, str]]:
    errors = []
    texts = {}
    action = candidate.get("action")
    matched_pages = candidate.get("matched_pages") or []
    if not matched_pages:
        return ["canonical action requires matched_pages"], texts

    snapshot = candidate.get("target_snapshot")
    if not isinstance(snapshot, dict):
        errors.append("target_snapshot missing; record a pending transition first")
        snapshot = {}

    for rel in matched_pages:
        path, error = _safe_path(root, rel, "wiki")
        if error:
            errors.append(error)
            continue
        entry = snapshot.get(rel)
        if not isinstance(entry, dict):
            errors.append(f"{rel}: target_snapshot entry missing")
            continue
        if entry.get("error"):
            errors.append(f"{rel}: {entry['error']}")
            continue
        if not entry.get("exists"):
            if action != "promote":
                errors.append(f"{rel}: target did not exist when pending")
            if not path.is_file():
                errors.append(f"{rel}: target was not created")
                continue
        elif not path.is_file():
            errors.append(f"{rel}: target was deleted after pending")
            continue
        elif sha256_file(path) == entry.get("sha256"):
            errors.append(f"{rel}: target unchanged since pending")
            continue

        text = path.read_text(encoding="utf-8", errors="replace")
        texts[rel] = text
        markers = _citation_markers(text)
        cited_paths = {marker[0] for marker in markers}
        for observation in observations:
            source_rel = observation.get("source_path")
            if source_rel not in cited_paths:
                errors.append(
                    f"{rel}: citation missing for {observation.get('observation_id', '?')} "
                    f"({source_rel})"
                )

        fields = _frontmatter(text)
        verification = fields.get("verification")
        if verification == "supported" and not fields.get("evidence"):
            errors.append(f"{rel}: verification: supported requires evidence")

    return errors, texts


def validate_application(root: Path, candidate: dict, observations: dict) -> list[str]:
    """Return all postcondition failures for a candidate transition.

    `observations` maps observation_id to its latest record. An empty list means
    the transition is structurally applicable. It is not a truth verdict.
    """
    action = candidate.get("action")
    if action == "no_op":
        if not str(candidate.get("reason", "")).strip():
            return ["no_op requires a concrete reason"]
        return []
    if action not in CANONICAL_ACTIONS:
        return []

    errors = []
    selected = []
    for observation_id in candidate.get("observation_ids") or []:
        observation = observations.get(observation_id)
        if not observation:
            errors.append(f"observation missing: {observation_id}")
            continue
        selected.append(observation)
        errors.extend(_validate_observation(root, observation))
    if not selected:
        errors.append("candidate has no readable observations")

    target_errors, texts = _validate_targets(root, candidate, selected)
    errors.extend(target_errors)

    if action == "hold_dispute":
        candidate_id = str(candidate.get("candidate_id", ""))
        if not any(
            "[!contradiction]" in text.lower() and candidate_id in text
            for text in texts.values()
        ):
            errors.append(
                "hold_dispute requires a contradiction callout naming the candidate"
            )

    if action == "promote":
        for rel, text in texts.items():
            fields = _frontmatter(text)
            for required in ("maturity", "verification"):
                if not fields.get(required):
                    errors.append(f"{rel}: promoted page missing {required}")

    return errors
