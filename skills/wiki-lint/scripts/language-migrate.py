#!/usr/bin/env python3
"""Suggest/migrate `lang:` for legacy wiki pages with a decision model.

This is a migration helper, not a lint check and not a publication gate.
It scans pages that lack `lang:` and asks a System One `choice` question with
one candidate per language (ca, es, en, pt, fr, de, pl, unknown). A result is
only *usable* when it clears both:

- confidence >= `--min-confidence` (default 0.80)
- probability margin over the runner-up >= `--min-margin` (default 0.20)

Low-confidence, mixed and short results stay `review`; the tool never guesses.
It writes a report to `.cache/language-migration.json` and, with `--write`,
adds `lang:` only to pages whose result is usable. It never changes an existing
`lang:`, never writes `wiki/**` unless `--write` is passed, and never deletes
content.

Usage:
  python3 language-migrate.py                 # dry-run report
  python3 language-migrate.py --write         # apply high-confidence lang:
  python3 language-migrate.py --limit 20 --json

Config: `language` plus `decisions` sections of kb-config.yaml.
`--model`, `--endpoint`, `--api-key-env` override config. A bearer token is
sent only to HTTPS/loopback and never printed. Model calls see page text, so
use a local endpoint for confidential vaults.

Exit codes: 0 report completed, 1 errors/ambiguous results, 2 usage/input.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

LANGUAGES = ("ca", "es", "en", "pt", "fr", "de", "pl")
# The gate scores ca/es/en deterministically; pt/fr/de/pl have no profile, so a
# migration result in one of those is written but the language gate can only
# verify the declaration, not the prose. The report says so per row.
UNKNOWN = "unknown"
DEFAULT_MIN_CONFIDENCE = 0.80
DEFAULT_MIN_MARGIN = 0.20
DEFAULT_MIN_WORDS = 12
DEFAULT_MAX_CHARS = 6000
GLOBAL_EXEMPT_FOLDERS = {"meta", ".reciclaje", "_templates"}
GLOBAL_EXEMPT_BASENAMES = {
    "index.md", "hot.md", "log.md", "goals.md", "dashboard.md", "overview.md",
}
LANG_FIELD = re.compile(r"(?m)^lang:\s*([a-z]{2,3}(?:[-_][A-Za-z]{2})?)\s*$")


def find_vault_root() -> Path:
    for start in (Path.cwd().resolve(), Path(__file__).resolve()):
        for parent in (start, *start.parents):
            if (
                (parent / "wiki").is_dir()
                and (parent / ".git").exists()
                and not (parent / "wiki" / "SKILL.md").exists()
            ):
                return parent
    raise SystemExit("error: vault root not found — run inside a project with wiki/ and .git")


def load_env_files(root: Path) -> None:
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
                line = line[7:].strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip("'\"")
            if key and key not in process_keys:
                os.environ[key] = value


MACRO_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def expand_macros(value):
    if isinstance(value, str):
        return MACRO_RE.sub(
            lambda m: os.environ.get(m.group(1)) or (m.group(2) or ""), value
        )
    if isinstance(value, list):
        return [expand_macros(v) for v in value]
    if isinstance(value, dict):
        return {k: expand_macros(v) for k, v in value.items()}
    return value


def load_config_section(root: Path, section: str) -> dict:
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
    return expand_macros(sec)


def validate_endpoint(endpoint: str, *, authenticated: bool) -> str:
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
            "credentials, query or fragment"
        )
    if authenticated and parsed.scheme != "https":
        host = parsed.hostname
        try:
            loopback = host == "localhost" or ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            raise SystemExit(
                "error: a bearer token requires an HTTPS endpoint (or loopback)"
            )
    return endpoint


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", re.S)


def split_frontmatter(text: str) -> tuple[str, str, str]:
    """Return (frontmatter, delimiter newline, body) with the body untouched.

    Sliced from the raw text instead of rejoining split lines: rejoining drops
    the trailing newline, and `lstrip` once dropped the blank line after the
    frontmatter on every written page.
    """
    match = FRONTMATTER_RE.match(text)
    if not match:
        return "", "", text
    return match.group(1), match.group(2), text[match.end():]


def language_text(text: str, max_chars: int) -> str:
    """Frontmatter-free prose with code/URLs/links removed for the model."""
    body = split_frontmatter(text)[2]
    body = re.sub(r"```.*?```", " ", body, flags=re.S)
    body = re.sub(r"~~~.*?~~~", " ", body, flags=re.S)
    body = re.sub(r"`[^`\n]*`", " ", body)
    body = re.sub(r"\^\[[^\]]*\]", " ", body)
    body = re.sub(r"!?\[\[[^\]]*\]\]", " ", body)
    body = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", body)
    body = re.sub(r"https?://\S+", " ", body)
    body = re.sub(r"\S+@\S+", " ", body)
    body = re.sub(r"^#+\s+", " ", body, flags=re.M)
    body = re.sub(r"\s+", " ", body).strip()
    return body[:max_chars]


def choice_payload(model: str, text: str) -> dict:
    return {
        "model": model,
        "state": {"purpose": "wiki language migration", "text": text},
        "questions": {
            "language": {
                "type": "choice",
                "instructions": (
                    "Consider ONLY state.text. Which language is it written in? "
                    "Return one ISO 639-1 code from the criteria. Choose unknown "
                    "when the text is too short, mostly technical identifiers, "
                    "or too mixed to identify confidently."
                ),
                "criteria": {code: code for code in (*LANGUAGES, UNKNOWN)},
            }
        },
    }


def classify(endpoint: str, model: str, text: str, api_key: str) -> dict:
    endpoint = validate_endpoint(endpoint, authenticated=bool(api_key))
    if not endpoint.endswith("/v1/systemone"):
        endpoint = endpoint.rstrip("/") + "/v1/systemone"
    payload = choice_payload(model, text)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise SystemExit(
                f"error: model {model!r} is not served by this endpoint "
                "(Ollama answers 404 for an unknown model tag)"
            ) from None
        raise SystemExit(f"error: systemone call failed: HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
        raise SystemExit("error: systemone call failed (transport or invalid response)") from None
    answer = (result.get("answers") or {}).get("language")
    if not isinstance(answer, dict) or not isinstance(answer.get("probabilities"), dict):
        raise SystemExit("error: response missing a usable choice answer")
    probabilities = {
        code: float(value) for code, value in answer["probabilities"].items()
        if code in (*LANGUAGES, UNKNOWN) and isinstance(value, (int, float))
    }
    if not probabilities:
        raise SystemExit("error: response has no usable language probabilities")
    ranked = sorted(probabilities.items(), key=lambda item: (-item[1], item[0]))
    choice = answer.get("choice")
    if choice not in probabilities:
        choice = ranked[0][0]
    confidence = float(answer.get("confidence") or 0.0)
    margin = ranked[0][1] - (ranked[1][1] if len(ranked) > 1 else 0.0)
    return {
        "choice": choice,
        "confidence": round(confidence, 4),
        "margin": round(margin, 4),
        "ranked": ranked[:3],
        "probabilities": probabilities,
    }


def add_lang(text: str, lang: str) -> str:
    """Insert `lang:` after the title line, preserving the rest byte for byte."""
    frontmatter, delimiter, body = split_frontmatter(text)
    if not frontmatter:
        return text
    if LANG_FIELD.search(frontmatter):
        return text
    lines = frontmatter.split("\n")
    insert_at = len(lines)
    for i, line in enumerate(lines):
        if line.startswith("title:"):
            insert_at = i + 1
            break
    lines.insert(insert_at, f"lang: {lang}")
    return "---\n" + "\n".join(lines) + "\n---" + delimiter + body


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true",
                        help="apply high-confidence lang: fields; default is dry-run")
    parser.add_argument("--limit", type=int, default=None,
                        help="stop after N candidate pages")
    parser.add_argument("--min-confidence", type=float, default=DEFAULT_MIN_CONFIDENCE)
    parser.add_argument("--min-margin", type=float, default=DEFAULT_MIN_MARGIN)
    parser.add_argument("--min-words", type=int, default=DEFAULT_MIN_WORDS)
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    parser.add_argument("--model", default=None)
    parser.add_argument("--endpoint", default=None)
    parser.add_argument("--api-key-env", default=None,
                        help="environment variable holding the bearer token")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.min_confidence <= 1 or not 0 <= args.min_margin <= 1:
        parser.error("--min-confidence and --min-margin must be in [0, 1]")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.min_words < 1 or args.max_chars < 200:
        parser.error("--min-words must be positive and --max-chars >= 200")

    root = find_vault_root()
    load_env_files(root)
    decisions = load_config_section(root, "decisions")
    language = load_config_section(root, "language")
    model = args.model or decisions.get("model") or "pplx-decider:27b-q4_K_M"
    endpoint = args.endpoint or decisions.get("endpoint") or "http://127.0.0.1:11434"
    api_key_env = args.api_key_env
    if api_key_env:
        api_key = os.environ.get(api_key_env, "")
        if not api_key:
            raise SystemExit(f"error: environment variable {api_key_env} is not set")
    else:
        api_key = ""
    official = language.get("official") or ""

    candidates = []
    for md in sorted((root / "wiki").rglob("*.md")):
        if md.name in GLOBAL_EXEMPT_BASENAMES or md.name == "_index.md":
            continue
        parts = md.relative_to(root / "wiki").parts
        if parts and parts[0] in GLOBAL_EXEMPT_FOLDERS:
            continue
        text = md.read_text(encoding="utf-8", errors="replace")
        if LANG_FIELD.search(text.split("---", 2)[1] if text.startswith("---") else ""):
            continue
        clean = language_text(text, args.max_chars)
        words = len(re.findall(r"[^\W\d_]+", clean.lower(), flags=re.UNICODE))
        if words < args.min_words:
            continue
        candidates.append((md, text, clean))
    if args.limit is not None:
        candidates = candidates[: args.limit]

    results = []
    writeable = []
    errors = []
    for md, text, clean in candidates:
        rel = md.relative_to(root).as_posix()
        try:
            answer = classify(endpoint, model, clean, api_key)
        except SystemExit as exc:
            errors.append({"path": rel, "error": str(exc)})
            continue
        usable = (
            answer["choice"] in LANGUAGES
            and answer["choice"] != UNKNOWN
            and answer["confidence"] >= args.min_confidence
            and answer["margin"] >= args.min_margin
        )
        result = {
            "path": rel,
            "choice": answer["choice"],
            "confidence": answer["confidence"],
            "margin": answer["margin"],
            "runner_up": answer["ranked"][1] if len(answer["ranked"]) > 1 else None,
            "usable": usable,
            "official_match": bool(official) and answer["choice"] == official,
            "official": official or None,
            "gate_scored": answer["choice"] in ("ca", "es", "en"),
        }
        results.append(result)
        if usable:
            writeable.append((md, text, answer["choice"]))

    written = []
    if args.write:
        for md, text, lang in writeable:
            updated = add_lang(text, lang)
            if updated == text:
                continue
            md.write_text(updated, encoding="utf-8")
            written.append(md.relative_to(root).as_posix())
        results_by_path = {r["path"]: r for r in results}
        for rel in written:
            results_by_path[rel]["written"] = True

    report = {
        "model": model,
        "official": official or None,
        "candidates": len(candidates),
        "usable": len(writeable),
        "review": len(candidates) - len(writeable) - len(errors),
        "errors": errors,
        "written": written,
        "results": results,
    }
    cache = root / ".cache" / "language-migration.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    else:
        for result in results:
            flag = "WRITE" if result.get("written") else ("ok" if result["usable"] else "review")
            print(f"{result['path']}: {flag} {result['choice']} "
                  f"conf={result['confidence']:.3f} margin={result['margin']:.3f} "
                  f"runner_up={result['runner_up']}")
        for error in errors:
            print(f"{error['path']}: ERROR {error['error']}")
        print(f"candidates={len(candidates)} usable={len(writeable)} "
              f"review={report['review']} errors={len(errors)} "
              f"written={len(written)} report={cache}")
    if errors:
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)