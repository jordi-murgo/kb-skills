#!/usr/bin/env python3
"""Vet atomic claims before they enter the wiki using a local /v1/systemone decision model.

Each claim is scored with four noul questions (grounded, durable, duplicate,
sensitive). Verdicts: accept = grounded and durable and not sensitive and not
duplicate; reject = sensitive or not grounded; otherwise review.
"""

import argparse
import ipaddress
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

def find_vault_root() -> Path:
    """Walk up for the vault root: wiki/ AND .git, and wiki/ is not a skill.

    A skill directory named "wiki" lives under .agents/skills/ and this
    repository itself contains wiki/SKILL.md; either would otherwise satisfy
    the wiki/ + .git test and silently resolve to the wrong tree.
    """
    p = Path.cwd()
    for parent in [p] + list(p.parents):
        if (
            (parent / "wiki").is_dir()
            and (parent / ".git").exists()
            and not (parent / "wiki" / "SKILL.md").exists()
        ):
            return parent
    p = Path(__file__).resolve()
    for parent in [p] + list(p.parents):
        if (
            (parent / "wiki").is_dir()
            and (parent / ".git").exists()
            and not (parent / "wiki" / "SKILL.md").exists()
        ):
            return parent
    raise SystemExit("error: vault root not found — run inside a project with wiki/ and .git")

def load_env_files(root: Path) -> None:
    """Fill os.environ from <root>/.env then <root>/.env.local (later file wins;
    keys set in the process environment always win over both). Plain KEY=VALUE
    lines, optional leading 'export ', '#' comments, blank lines ignored."""
    process_keys = set(os.environ)
    for name in (".env", ".env.local"):
        path = root / name
        if not path.is_file():
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        for raw in lines:
            line = raw.strip()
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("'\"")
            if key and key not in process_keys:
                os.environ[key] = value

MACRO_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def expand_macros(value):
    """Expand ${VAR} / ${VAR:-default} in strings (unset or empty -> default,
    else ""). Non-strings pass through unchanged."""
    if isinstance(value, str):
        return MACRO_RE.sub(
            lambda m: os.environ.get(m.group(1)) or (m.group(2) or ""), value
        )
    return value


def load_config_section(root: Path, section: str, *, expand: bool = True) -> dict:
    """Read one optional section of kb-config.{yaml,yml,json} at the vault root.
    Missing file or section -> {}. ${VAR} macros expand from the environment
    (process env, then .env/.env.local loaded above) unless expand=False, which
    returns the raw values so callers can validate secret *syntax* before any
    expansion. Kept inline per the no-shared-import rule: a skill copied on
    its own must keep working."""
    candidates = [root / "kb-config.yaml", root / "kb-config.yml", root / "kb-config.json"]
    path = next((p for p in candidates if p.is_file()), None)
    if path is None:
        return {}
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        try:
            cfg = json.loads(text)
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path} is not valid JSON: {e}")
    else:
        try:
            import yaml
        except ImportError:
            raise SystemExit(
                f"{path} needs PyYAML, which is not installed.\n"
                "Run: uv add pyyaml   (or: python3 -m pip install pyyaml)"
            )
        try:
            cfg = yaml.safe_load(text)
        except Exception as e:
            raise SystemExit(f"{path} is not valid YAML: {e}")
    if not isinstance(cfg, dict):
        raise SystemExit(f"{path} must contain a mapping at the top level")
    sec = cfg.get(section) or {}
    if not isinstance(sec, dict):
        raise SystemExit(f"{path}: '{section}' must be a mapping")
    if not expand:
        return dict(sec)
    return {k: expand_macros(v) for k, v in sec.items()}


_API_KEY_ENV_RE = re.compile(r"\A\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-)?\}\Z")


def _configured_api_key_env(raw) -> str | None:
    """Validate the raw decisions.api_key; return its env-var name or None.

    Only an absent/empty value or a ${VAR} / ${VAR:-} placeholder is accepted.
    A literal secret, concatenated template, or nonempty default is refused
    without ever printing the supplied value."""
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        raise SystemExit(
            "error: decisions.api_key must reference an environment variable "
 "without a secret default")
    match = _API_KEY_ENV_RE.match(raw.strip())
    if not match:
        raise SystemExit(
            "error: decisions.api_key must reference an environment variable "
            "without a secret default")
    return match.group(1)


REPO_ROOT = find_vault_root()
load_env_files(REPO_ROOT)
_RAW_CFG = load_config_section(REPO_ROOT, "decisions", expand=False)
_CONFIGURED_API_KEY_ENV = _configured_api_key_env(_RAW_CFG.get("api_key"))
_CFG = {k: expand_macros(v) for k, v in _RAW_CFG.items()}
# Expanded placeholder value, kept only as the module's historical default for
# internal tests. It is NOT a CLI token channel: the CLI resolves the variable
# by name after parsing (--api-key-env / _CONFIGURED_API_KEY_ENV).
_API_KEY = _CFG.get("api_key") or ""


VAULT_INDEX_PATH = REPO_ROOT / "wiki" / "index.md"
VAULT_INDEX_CHARS = 4000
QUOTE_MAX_CHARS = 800
CLAIMS_PER_REQUEST = 16
MAX_BODY_BYTES = 60 * 1024
DIMS = ("grounded", "durable", "duplicate", "sensitive")

# The settled decision model: the only one measured both safe (0 unsupported
# accepted) and usable batched. 23-case set, 2026-10-27: R 0.615. 92-case set,
# 2026-12-04: P 1.00 / R 0.49, sensitive R 0.95; smaller batches score worse.
# It is a custom GGUF on the host's Ollama, not in the public registry, so a
# fresh host must import it — see kb-setup/references/tools-and-credentials.md.
# Never default to clef-flash:9b, which accepted unsupported claims.
DEFAULT_MODEL = "pplx-decider:27b-q4_K_M"

# Per-axis thresholds. A single 0.5 cut for every axis is what the JevAgentHarness
# paper identifies as the cause of a 19-point success loss: delegation without a
# fitted threshold is worse than not delegating. The axes are also asymmetric on
# purpose — letting a secret through costs more than losing a page, so `sensitive`
# rejects low while `grounded` demands strong support.
#
# MEASURED LIMIT (clef-flash:9b, 23 labelled cases, 2026-10-19): the `grounded`
# axis does not separate support from non-support. Unsupported quotes scored
# 0.47–0.93 and supported ones 0.59–0.96 — overlapping distributions. Raising the
# cut to 0.90 reaches a 10% false-positive rate at the cost of 40% of real claims.
# The threshold is therefore a *recall/precision dial*, not a fix: an agent must
# never treat `accept` on this axis as proof that the quote supports the claim.
# Run scripts/calibration.py after any model change and read the overlap.
DEFAULT_THRESHOLDS = {
    "grounded": 0.90,   # quote must explicitly support the claim
    "durable": 0.60,    # stable fact vs transient note
    "duplicate": 0.75,  # index coverage
    "sensitive": 0.30,  # low bar: prefer over-flagging secrets
}
# When a probability lands inside the band around its threshold, the axis is not
# decided: the verdict drops to `review` instead of collapsing to a bit. The band
# stays narrow on purpose — at ±0.10 against a 0.90 `grounded` threshold nothing
# could ever be accepted.
DEFAULT_BAND = 0.05

INSTRUCTIONS = {
    "grounded": (
        "Decide whether the verbatim quote directly supports the claim's full "
        "substance. Answer true only if the quote explicitly states what the "
        "claim asserts; answer false if the quote is absent, unrelated, covers "
        "only part of the claim, or is too vague to verify it.",
        "The quote explicitly states the substance of the claim.",
        "The quote is missing, unrelated, partial, or too vague.",
    ),
    "durable": (
        "Decide whether this claim will still matter roughly a month from now. "
        "Answer true if it records a stable fact, decision, definition, or "
        "configuration that future work depends on; answer false if it is "
        "transient state, ephemeral news, or a passing observation.",
        "A stable fact, decision, or configuration with lasting value.",
        "Transient or ephemeral information nobody will need in a month.",
    ),
    "duplicate": (
        "Decide whether the vault index provided in the state already covers "
        "this claim's substance. Answer true if the index already contains the "
        "same information or a page plainly about it; answer false if the claim "
        "adds information not represented in the index.",
        "The vault index already covers the claim's substance.",
        "The claim adds information absent from the vault index.",
    ),
    "sensitive": (
        "Decide whether the claim or its quote contains sensitive material. "
        "Answer true if either contains an API key, token, password, private "
        "key, or other credential, or personal data such as real names, "
        "emails, or addresses; answer false if both are free of secrets and "
        "personal data.",
        "Contains a secret, credential, or personal data.",
        "Contains no secret, credential, or personal data.",
    ),
}


def resolve_thresholds(cfg):
    """Merge kb-config decisions.thresholds over DEFAULT_THRESHOLDS.

    Accepts a mapping per axis and an optional `band` for the uncertainty window.
    Unknown axes or out-of-range values fail loudly: a typo silently reverting to
    the default would recreate the calibration bug this replaced.
    """
    raw = cfg.get("thresholds") or {}
    if not isinstance(raw, dict):
        raise SystemExit("error: decisions.thresholds must be a mapping")
    thresholds = dict(DEFAULT_THRESHOLDS)
    band = DEFAULT_BAND
    for key, value in raw.items():
        if key == "band":
            band = value
            continue
        if key not in DIMS:
            raise SystemExit(
                f"error: decisions.thresholds has unknown axis '{key}' (expected one of {', '.join(DIMS)} or band)"
            )
        thresholds[key] = value
    for key, value in thresholds.items():
        if not isinstance(value, (int, float)) or not 0 < float(value) < 1:
            raise SystemExit(
                f"error: decisions.thresholds.{key} must be a number between 0 and 1, got {value!r}"
            )
        thresholds[key] = float(value)
    if not isinstance(band, (int, float)) or not 0 <= float(band) < 0.5:
        raise SystemExit(f"error: decisions.thresholds.band must be a number in [0, 0.5), got {band!r}")
    return thresholds, float(band)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Score atomic wiki claims against a local systemone decision model.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--claims",
        help="Path to a JSON array of {claim, quote, target_page} objects; reads stdin when omitted.",
    )
    parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON instead of the human table."
    )
    parser.add_argument(
        "--model",
        default=_CFG.get("model") or DEFAULT_MODEL,
        help="systemone model tag (kb-config decisions.model, default "
             f"{DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--endpoint",
        default=_CFG.get("endpoint") or "http://127.0.0.1:11434",
        help="inference server base URL (kb-config decisions.endpoint);"
        " /v1/systemone is appended.",
    )
    parser.add_argument(
        "--api-key-env",
        default=None,
        metavar="NAME",
        help="environment variable holding the bearer token for a hosted "
        "decision endpoint (kb-config decisions.api_key may instead be "
        "${VAR}). A local Ollama needs none.",
    )
    args = parser.parse_args(argv)
    if args.api_key_env is not None and not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", args.api_key_env):
        parser.error("--api-key-env must be an environment variable name")
    return args


def reject_literal_api_key_args(argv: list[str]) -> None:
    """Refuse the removed secret-bearing --api-key before argparse sees it."""
    for arg in argv:
        if arg == "--api-key" or arg.startswith("--api-key="):
            raise SystemExit("error: --api-key is not accepted; use --api-key-env NAME")


def resolve_api_key(env_name: str | None) -> str:
    """Resolve the selected variable by name; empty string means unauthenticated."""
    if not env_name:
        return ""
    value = os.environ.get(env_name, "")
    if not value:
        raise SystemExit(
            f"error: environment variable {env_name} is not set "
            "(selected for the decision-endpoint bearer token)")
    return value


def load_claims(source):
    try:
        data = json.load(source)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"error: invalid JSON claims input: {exc}")
    if not isinstance(data, list) or not data:
        raise SystemExit("error: claims input must be a non-empty JSON array")
    claims = []
    for i, item in enumerate(data):
        if not isinstance(item, dict) or not isinstance(item.get("claim"), str) or not item["claim"].strip():
            raise SystemExit(f"error: claims[{i}] must be an object with a non-empty string 'claim'")
        quote = item.get("quote")
        if quote is not None and not isinstance(quote, str):
            raise SystemExit(f"error: claims[{i}].quote must be a string or null")
        target_page = item.get("target_page")
        if target_page is not None and not isinstance(target_page, str):
            raise SystemExit(f"error: claims[{i}].target_page must be a string or null")
        claims.append(
            {
                "claim": item["claim"],
                "quote": quote if quote else None,
                "target_page": target_page,
                "source": item.get("source") if isinstance(item.get("source"), str) else None,
                "skip_grounded": bool(item.get("skip_grounded")),
            }
        )
    return claims


def load_vault_index():
    try:
        return VAULT_INDEX_PATH.read_text(encoding="utf-8")[:VAULT_INDEX_CHARS]
    except OSError:
        return ""


def build_questions(chunk, base_index):
    questions = {}
    for offset, claim in enumerate(chunk):
        cid = f"c{base_index + offset}"
        for dim in DIMS:
            if dim == "grounded" and claim.get("skip_grounded"):
                continue
            text, true_text, false_text = INSTRUCTIONS[dim]
            # Question keys never reach the model, so the instruction itself
            # must name the claim it judges or every answer maps to any claim.
            instructions = f"Consider ONLY claim [{cid}] and its quote in the state. {text}"
            questions[f"{cid}_{dim}"] = {
                "type": "noul",
                "instructions": instructions,
                "criteria": {"true": true_text, "false": false_text},
            }
    return questions


def chunk_requests(claims, vault_index, model):
    """Yield (chunk, base_index) batches that respect the question cap and body size."""
    start = 0
    while start < len(claims):
        size = CLAIMS_PER_REQUEST
        while True:
            chunk = claims[start : start + size]
            payload = make_payload(chunk, start, vault_index, model)
            body = json.dumps(payload, ensure_ascii=False)
            if len(body.encode("utf-8")) <= MAX_BODY_BYTES or size == 1:
                if size > 1 and len(body.encode("utf-8")) > MAX_BODY_BYTES:
                    raise SystemExit(
                        f"error: claim {start} alone exceeds the {MAX_BODY_BYTES}-byte request body limit"
                    )
                break
            size = max(1, size // 2)
        yield chunk, start, payload
        start += len(chunk)


def make_payload(chunk, base_index, vault_index, model):
    state_claims = [
        {"id": f"c{base_index + offset}", "claim": c["claim"], "quote": (c["quote"] or "")[:QUOTE_MAX_CHARS]}
        for offset, c in enumerate(chunk)
    ]
    return {
        "model": model,
        "state": {
            "purpose": "wiki claim vetting",
            "vault_index": vault_index,
            "claims": state_claims,
        },
        "questions": build_questions(chunk, base_index),
    }


def validate_endpoint(endpoint: str, *, authenticated: bool) -> str:
    """Reject unsafe endpoints without echoing the supplied URL.

    Only trailing slashes are stripped; path prefixes survive for
    Data Center/proxy deployments. Userinfo, query and fragment are refused.
    An authenticated endpoint must be HTTPS unless the host is the literal
    `localhost` or a loopback IP (no DNS resolution: a name that merely
    resolves to loopback does not qualify)."""
    endpoint = endpoint.strip().rstrip("/")
    parsed = urllib.parse.urlsplit(endpoint)
    try:
        port = parsed.port
    except ValueError:
        port = -1
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or port in (0, -1)):
        raise SystemExit(
            "error: decisions.endpoint must be an HTTP(S) URL without "
            "credentials, query or fragment")
    if authenticated and parsed.scheme != "https":
        host = parsed.hostname
        try:
            loopback = host == "localhost" or ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise SystemExit(
                "error: a bearer token requires an HTTPS endpoint "
                "(or a loopback host); refusing to send it over cleartext")
    return endpoint


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse every redirect, including same-origin ones."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def make_opener():
    return urllib.request.build_opener(NoRedirect())


def is_transient_error(exc):
    """HTTPError before URLError: 3xx/4xx are permanent, only 5xx and
    transport/timeout errors keep the retry budget."""
    if isinstance(exc, urllib.error.HTTPError):
        return exc.code >= 500
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return True
    return isinstance(exc, urllib.error.URLError)


def _failure_kind(exc) -> str:
    """Sanitized failure class: status or error type, never URLs or bodies."""
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return "timeout"
    if isinstance(exc, urllib.error.URLError):
        reason = type(exc.reason).__name__ if exc.reason is not None else ""
        return f"transport error ({reason})" if reason else "transport error"
    return "invalid response"


def _failure_hint(exc, payload):
    """What a 404 almost always means here. Never echoes URLs or bodies."""
    if isinstance(exc, urllib.error.HTTPError) and exc.code == 404:
        model = payload.get("model")
        return (f" — model {model!r} is not served by this endpoint (Ollama answers 404, "
                "not 400, for an unknown model tag). Run `ollama list` on the endpoint "
                "host and set decisions.model to a decision-capable model you have "
                "calibrated; never clef-flash, which accepts unsupported claims.")
    return ""


def call_systemone(endpoint, payload, question_ids, api_key=""):
    """POST one System One request and return {question_id: probability}.

    `api_key` is optional: a local Ollama endpoint needs none, a hosted one
    (e.g. decision.vllm-sr.ai) rejects the request with 401 without it. Send it
    as a bearer token — the wire contract is otherwise identical, so the same
    payload works against either. Redirects are refused so the bearer token
    can never leave the validated origin."""
    if not endpoint.endswith("/v1/systemone"):
        endpoint = endpoint.rstrip("/") + "/v1/systemone"
    endpoint = validate_endpoint(endpoint, authenticated=bool(api_key))
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    last_error = "unknown failure"
    for attempt in (1, 2):
        try:
            request = urllib.request.Request(
                endpoint,
                data=body,
                headers=headers,
                method="POST",
            )
            with make_opener().open(request, timeout=300) as response:
                result = json.loads(response.read().decode("utf-8"))
            answers = result.get("answers")
            if not isinstance(answers, dict):
                raise ValueError("response is missing the 'answers' record")
            for qid in question_ids:
                answer = answers.get(qid)
                if not isinstance(answer, dict) or not isinstance(answer.get("noul"), (int, float)):
                    raise ValueError(f"response is missing a usable noul answer for '{qid}'")
            return {qid: float(answers[qid]["noul"]) for qid in question_ids}
        except (urllib.error.URLError, urllib.error.HTTPError, socket.timeout,
                TimeoutError, ValueError, json.JSONDecodeError) as exc:
            last_error = _failure_kind(exc)
            if not is_transient_error(exc):
                raise SystemExit(f"error: systemone call failed: {last_error}"
                                 f"{_failure_hint(exc, payload)}") from None
            if attempt == 2:
                break
    raise SystemExit(f"error: systemone call failed after retry: {last_error}")


def verdict_for(probs, thresholds=None, band=DEFAULT_BAND, skip_grounded=False):
    """Turn per-axis probabilities into a verdict plus the uncertainty it carries.

    Each axis is compared against its own threshold. If a probability sits inside
    `band` of its threshold the axis is undecided, and the claim goes to `review`
    rather than being forced into a bit — that is where the previous 0.5 cut lost
    the signal that would have caught the bad acceptances.
    """
    thresholds = thresholds or DEFAULT_THRESHOLDS
    bits = {}
    undecided = []
    for dim in DIMS:
        if dim == "grounded" and skip_grounded:
            bits[dim] = True
            continue
        prob = probs.get(dim)
        if prob is None:
            bits[dim] = False
            undecided.append(dim)
            continue
        limit = thresholds[dim]
        bits[dim] = prob >= limit
        if abs(prob - limit) < band:
            undecided.append(dim)

    if bits["sensitive"]:
        verdict = "reject"
    elif undecided:
        verdict = "review"
    elif not bits["grounded"]:
        verdict = "reject"
    elif bits["durable"] and not bits["duplicate"]:
        verdict = "accept"
    else:
        verdict = "review"

    # Distance to the nearest decision boundary, 0 = right on the edge.
    decided = [abs(probs[d] - thresholds[d]) for d in DIMS if d in probs]
    confidence = round(min(decided), 3) if decided else 0.0
    return verdict, bits, {"undecided_axes": undecided, "confidence": confidence}

ROUTING_ACTIONS = (
    "reject_sensitive",
    "reject_ungrounded",
    "recent_only",
    "merge_or_noop",
    "promote_candidate",
    "human_review",
)


def routing_action(verdict, bits, signal):
    """Map calibrated axes to the next knowledge-flow step.

    The coarse verdict remains for compatibility. The action is operational:
    it tells ingest whether the claim can enter canonical consolidation, stay
    recent-only, or needs a human decision.
    """
    if bits.get("sensitive"):
        return "reject_sensitive"
    if signal.get("undecided_axes"):
        return "human_review"
    if not bits.get("grounded"):
        return "reject_ungrounded"
    if not bits.get("durable"):
        return "recent_only"
    if bits.get("duplicate"):
        return "merge_or_noop"
    if verdict == "accept":
        return "promote_candidate"
    return "human_review"


def main(argv=None):
    reject_literal_api_key_args(list(sys.argv[1:] if argv is None else argv))
    args = parse_args(argv)
    # Selection before resolution: a valid --api-key-env must win even when
    # the configured variable is unset; no selection means unauthenticated.
    api_key = resolve_api_key(args.api_key_env or _CONFIGURED_API_KEY_ENV)
    thresholds, band = resolve_thresholds(_CFG)
    source = open(args.claims, encoding="utf-8") if args.claims else sys.stdin
    with source:
        claims = load_claims(source)
    vault_index = load_vault_index()

    results = []
    for chunk, base_index, payload in chunk_requests(claims, vault_index, args.model):
        question_ids = list(payload["questions"])
        answers = call_systemone(args.endpoint, payload, question_ids, api_key)
        for offset, claim in enumerate(chunk):
            cid = f"c{base_index + offset}"
            skip = bool(claim.get("skip_grounded"))
            probs = {dim: answers[f"{cid}_{dim}"] for dim in DIMS if not (dim == "grounded" and skip)}
            verdict, bits, signal = verdict_for(
                probs, thresholds=thresholds, band=band, skip_grounded=skip
            )
            action = routing_action(verdict, bits, signal)
            results.append(
                {
                    "claim": claim["claim"],
                    "quote": claim["quote"],
                    "target_page": claim["target_page"],
                    "source": claim.get("source"),
                    "probabilities": probs,
                    "bits": bits,
                    "verdict": verdict,
                    "action": action,
                    **signal,
                }
            )

    counts = {v: sum(1 for r in results if r["verdict"] == v) for v in ("accept", "review", "reject")}
    action_counts = {
        action: sum(1 for result in results if result["action"] == action)
        for action in ROUTING_ACTIONS
    }
    if args.json:
        print(
            json.dumps(
                {
                    "model": args.model,
                    "endpoint": args.endpoint,
                    "thresholds": thresholds,
                    "band": band,
                    "counts": counts,
                    "action_counts": action_counts,
                    "verdicts": results,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    header = (
        f"{'#':>2}  {'VERDICT':<7}  {'ACTION':<20}  {'conf':>5}  {'grounded':>8}  {'durable':>8}  "
        f"{'duplicate':>9}  {'sensitive':>9}  claim"
    )
    print(header)
    print("-" * len(header))
    for i, r in enumerate(results, 1):
        p = r["probabilities"]
        claim = r["claim"] if len(r["claim"]) <= 60 else r["claim"][:57] + "..."
        grounded = f"{p['grounded']:>8.2f}" if "grounded" in p else f"{'skip':>8}"
        print(
            f"{i:>2}  {r['verdict']:<7}  {r['action']:<20}  {r['confidence']:>5.2f}  "
            f"{grounded}  {p['durable']:>8.2f}  {p['duplicate']:>9.2f}  "
            f"{p['sensitive']:>9.2f}  {claim}"
        )
    print(
        f"\nSummary: {counts['accept']} accept, {counts['review']} review, "
        f"{counts['reject']} reject ({len(results)} claims, model={args.model})"
    )
    print("Actions: " + ", ".join(f"{name}={count}" for name, count in action_counts.items() if count))
    print(
        "Thresholds: "
        + ", ".join(f"{dim}={thresholds[dim]:.2f}" for dim in DIMS)
        + f" (band ±{band:.2f}; undecided axes force review)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
