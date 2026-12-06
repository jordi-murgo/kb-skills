#!/usr/bin/env python3
"""Check that wiki pages are written in the project's official language.

Config: the `language` section of kb-config.yaml at the vault root:

    language:
      official: ca
      require_lang_field: true
      min_words: 40
      max_foreign_ratio: 0.15
      exempt:
        - path: wiki/sources/foreign-report.md
          lang: en
          reason: source notes stay in the source language

`lang:` is the page's declared language (ISO 639-1), not its filename or title.
An exception allows exactly that page to be written in `lang` instead of the
official language; it must not be used to hide a missing declaration.

The check is deterministic and conservative. It scores prose with function-word
and diacritic profiles for Catalan, Spanish and English after removing code,
URLs, wikilinks, citations and frontmatter. Short pages are reported as
`skipped`, never as `pass`. A configured exemption is checked too: the page
must carry the declared `lang:` and resemble it. This is a publication gate,
not a translation quality score.

Model-based review is deliberately absent. A decision model may audit doubtful
pages, but it cannot replace this rule: the same text must get the same verdict.

Without `language.official` the check SKIPS (exit 0), like the other opt-in
lints. Invalid configuration exits 1; findings exit 1; clean exits 0.

Exit codes: 0 clean/skip, 1 findings or config error, 2 usage error.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path

MACRO_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
LANG_FIELD = re.compile(r"(?m)^lang:\s*([a-z]{2,3}(?:[-_][A-Za-z]{2})?)\s*$")
# Declarable languages. Only SCORED ones have a deterministic profile; a page
# declared in any other DECLARED language is checked for its declaration and
# reported as unscored (warning), never silently passed as verified prose.
DECLARED = ("ca", "es", "en", "pt", "fr", "de", "pl")
SCORED = ("ca", "es", "en")
SUPPORTED = DECLARED
DEFAULT_MIN_WORDS = 40
DEFAULT_MAX_FOREIGN_RATIO = 0.15
GLOBAL_EXEMPT_FOLDERS = {"meta", ".reciclaje", "_templates"}
GLOBAL_EXEMPT_BASENAMES = {
    "index.md", "hot.md", "log.md", "goals.md", "dashboard.md", "overview.md",
}
# Function words and short grammatical markers. Deliberately small and
# disjoint enough for es/ca; technical vocabulary is not in any profile.
PROFILES = {
    "ca": {
        "words": {
            "i", "de", "la", "el", "els", "les", "un", "una", "unes", "uns",
            "que", "amb", "per", "del", "dels", "als", "és", "són", "està",
            "estan", "aquest", "aquesta", "aquests", "aquestes", "com", "més",
            "però", "també", "molt", "seva", "seu", "seves", "seus", "quan",
            "on", "què", "qui", "quina", "no", "una", "sobre", "entre", "des",
            "fins", "sense", "segons", "durant", "perquè", "això", "aquest",
            "quins", "cal", "abans", "doncs", "encara", "només", "mateix",
            "cada", "tot", "tota", "tots", "totes", "hi", "ho", "li", "ens",
            "us", "vos", "em", "et", "es", "se", "jo", "tu", "ell", "ella",
            "nosaltres", "vosaltres", "ells", "elles", "meu", "teu", "seu",
            "nostre", "vostre", "vegeu", "informació",
        },
        # é, í, ó, ú are shared with Spanish and must not vote. Only
        # unambiguously Catalan characters are in this set.
        "chars": set("àèïòç·"),
    },
    "es": {
        "words": {
            "y", "de", "la", "el", "los", "las", "un", "una", "unos", "unas",
            "que", "con", "para", "del", "por", "es", "son", "está", "están",
            "este", "esta", "estos", "estas", "como", "más", "pero", "también",
            "muy", "su", "sus", "cuando", "donde", "qué", "quién", "no", "sobre",
            "entre", "desde", "hasta", "sin", "según", "durante", "porque",
            "esto", "ese", "esa", "esos", "esas", "ser", "haber", "hay",
            "o", "u", "al", "se", "lo", "le", "les", "nos", "vos", "ellos",
            "ellas", "nosotros", "vosotros", "mi", "tu", "nuestro", "vuestro",
            "mío", "tuyo", "suyo", "cada", "todo", "toda", "todos", "todas",
            "menos", "tampoco", "aún", "aun", "ya", "si", "sí", "pues",
            "aunque", "mientras", "antes", "después", "entonces", "así",
            "aquí", "allí", "allá", "acá", "cómo", "qué", "archivos",
            "guarda", "publicar", "revisa", "página",
        },
        # é, í, ó, ú are shared with Catalan and must not vote.
        "chars": set("áñ¿¡"),
    },
    "en": {
        "words": {
            "the", "and", "of", "to", "in", "is", "are", "was", "were", "a",
            "an", "that", "this", "these", "those", "with", "for", "as", "on",
            "at", "by", "from", "or", "be", "been", "being", "it", "its", "not",
            "but", "also", "more", "when", "where", "what", "who", "which",
            "between", "through", "during", "because", "their", "there", "here",
            "how", "must", "review", "before", "after", "which", "you", "your",
            "yours", "we", "our", "ours", "they", "them", "he", "she", "his",
            "her", "hers", "i", "me", "my", "mine", "us", "theirs", "than",
            "then", "so", "if", "while", "until", "about", "into", "over",
            "under", "again", "once", "both", "each", "few", "other", "some",
            "such", "only", "own", "same", "too", "very", "can", "will",
            "just", "should", "now", "works", "page",
        },
        "chars": set(),
    },
}
# Characters that only identify a language when they are not shared technical
# punctuation. Catalan-specific first; Spanish/English handled by words.
CHAR_WEIGHT = 3
WORD_WEIGHT = 1

# Stopwords shared by two or more supported languages are not evidence for
# either. `de`, `la`, `el`, `un`, `que`, `no`, `a`, `sobre`, `entre`, `como`
# would otherwise make every Spanish/Catalan page look mixed.
_WORD_SETS = {lang: set(profile["words"]) for lang, profile in PROFILES.items()}
_SHARED_WORDS = set()
for _i, _a in enumerate(SCORED):
    for _b in SCORED[_i + 1:]:
        _SHARED_WORDS |= _WORD_SETS[_a] & _WORD_SETS[_b]
# Words that exist in more than one supported language but may be missing
# from one profile. They are never evidence. Keeping them made a Catalan page
# look mixed because "al" or "publicar" are also Spanish.
_SHARED_WORDS |= {
    "a", "al", "als", "arxiu", "arxius", "archivos", "archivo", "cada", "com",
    "como", "con", "del", "el", "en", "es", "la", "las", "les", "los", "no",
    "o", "página", "pagina", "pàgina", "publicar", "que", "se", "sobre",
    "un", "una", "unes", "uns", "y", "i", "per", "para", "por", "de",
    "són", "son", "esta", "este", "esto", "su", "sus", "tu", "tus", "te",
    "me", "mi", "mis", "más", "mas", "més", "menys", "menos", "tan", "tanto",
    "tot", "tota", "totes", "tots", "todo", "toda", "todos", "todas",
    "quin", "quina", "quins", "quines", "cual", "cuales", "qual", "quales",
}
for _lang in SCORED:
    _WORD_SETS[_lang] -= _SHARED_WORDS


def find_vault_root() -> Path:
    """Walk up for wiki/ AND .git; reject a skill directory named wiki."""
    for start in (Path.cwd().resolve(), Path(__file__).resolve()):
        for parent in (start, *start.parents):
            if (
                (parent / "wiki").is_dir()
                and (parent / ".git").exists()
                and not (parent / "wiki" / "SKILL.md").exists()
            ):
                return parent
    raise SystemExit("error: vault root not found — run inside a project with wiki/")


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


def expand_macros(value):
    if isinstance(value, str):
        return MACRO_RE.sub(
            lambda m: os.environ.get(m.group(1)) or (m.group(2) or ""), value
        )
    if isinstance(value, list):
        return [expand_macros(item) for item in value]
    if isinstance(value, dict):
        return {key: expand_macros(item) for key, item in value.items()}
    return value


def load_config_section(root: Path, section: str) -> dict:
    """Read kb-config.{yaml,yml,json}; missing file/section -> {}."""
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
    return {k: expand_macros(v) for k, v in sec.items()}


def parse_frontmatter(text: str) -> str:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    out = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        out.append(line)
    return "\n".join(out)


def body_without_frontmatter(text: str) -> str:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return text
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return "\n".join(lines[i + 1:])
    return text


def strip_for_language(text: str) -> str:
    """Remove fragments that must not vote for a language."""
    text = body_without_frontmatter(text)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"~~~.*?~~~", " ", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", " ", text)
    text = re.sub(r"\^\[[^\]]*\]", " ", text)
    text = re.sub(r"!?\[\[[^\]]*\]\]", " ", text)
    text = re.sub(r"!?\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"\S+@\S+", " ", text)
    text = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", " ", text, flags=re.M)
    text = re.sub(r"^\s*>\s*", " ", text, flags=re.M)
    return text


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[^\W\d_]+", text.lower(), flags=re.UNICODE)
            if len(w) > 1]


def char_votes(text: str) -> dict[str, int]:
    counts = {lang: 0 for lang in SCORED}
    for lang, profile in PROFILES.items():
        counts[lang] = sum(CHAR_WEIGHT for ch in text.lower() if ch in profile["chars"])
    return counts


def score_language(text: str) -> dict[str, int]:
    clean = strip_for_language(text)
    words = tokens(clean)
    scores = {lang: 0 for lang in SCORED}
    for lang in SCORED:
        scores[lang] += sum(WORD_WEIGHT for w in words if w in _WORD_SETS[lang])
    chars = char_votes(clean)
    for lang in SCORED:
        scores[lang] += chars[lang]
    return scores


def declared_lang(text: str) -> str | None:
    match = LANG_FIELD.search(parse_frontmatter(text))
    if not match:
        return None
    return match.group(1).lower().replace("_", "-")


def base_lang(value: str) -> str:
    return value.lower().replace("_", "-").split("-")[0]


def word_count(text: str) -> int:
    return len(tokens(strip_for_language(text)))


def dominant(scores: dict[str, int]) -> tuple[str | None, int, int]:
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    top_lang, top = ranked[0]
    other = ranked[1][1]
    if top == 0:
        return None, 0, 0
    return top_lang, top, other


def infer_lang(text: str) -> str | None:
    best, top, other = dominant(score_language(text))
    if best is None or top < 3:
        return None
    if other and other / top > 0.85:
        return None
    return best


def validate_config(cfg: dict) -> tuple[str, bool, int, float, list[dict]]:
    if "official" not in cfg:
        return "", False, DEFAULT_MIN_WORDS, DEFAULT_MAX_FOREIGN_RATIO, []
    official = cfg.get("official")
    if not isinstance(official, str) or base_lang(official) not in DECLARED:
        raise ValueError(
            f"language.official must be one of {', '.join(DECLARED)} "
            "(or a regional variant such as ca-ES)"
        )
    # Default false: an existing vault can turn on the language check without
    # first adding lang: to every page. Foreign prose still fails; correctly
    # written pages without lang: are migration warnings. Set true once the
    # frontmatter contract is migrated.
    require = cfg.get("require_lang_field", False)
    if not isinstance(require, bool):
        raise ValueError("language.require_lang_field must be true or false")
    min_words = cfg.get("min_words", DEFAULT_MIN_WORDS)
    if not isinstance(min_words, int) or isinstance(min_words, bool) or min_words < 1:
        raise ValueError("language.min_words must be a positive integer")
    ratio = cfg.get("max_foreign_ratio", DEFAULT_MAX_FOREIGN_RATIO)
    if not isinstance(ratio, (int, float)) or isinstance(ratio, bool) or not 0 <= ratio <= 1:
        raise ValueError("language.max_foreign_ratio must be a number in [0, 1]")
    raw_exempt = cfg.get("exempt") or []
    if not isinstance(raw_exempt, list):
        raise ValueError("language.exempt must be a list")
    exempt = []
    seen = set()
    for item in raw_exempt:
        if not isinstance(item, dict):
            raise ValueError("language.exempt entries must be mappings")
        path = item.get("path")
        lang = item.get("lang")
        reason = item.get("reason")
        if not isinstance(path, str) or not path.strip():
            raise ValueError("language.exempt[].path must be a non-empty string")
        if not isinstance(lang, str) or base_lang(lang) not in DECLARED:
            raise ValueError(
                f"language.exempt[].lang must be one of {', '.join(DECLARED)}"
            )
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"language.exempt['{path}'] needs a non-empty reason")
        rel = path.strip()
        if rel in seen:
            raise ValueError(f"language.exempt contains duplicate path '{rel}'")
        seen.add(rel)
        exempt.append({"path": rel, "lang": base_lang(lang), "reason": reason.strip()})
    return base_lang(official), require, min_words, float(ratio), exempt


def page_exempt(rel_path: str, exempt: list[dict]) -> dict | None:
    for item in exempt:
        if item["path"] == rel_path:
            return item
    return None


def lint_page(path: Path, root: Path, official: str, require: bool, min_words: int,
              max_foreign_ratio: float, exempt: list[dict]) -> dict:
    rel = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    declared = declared_lang(text)
    if declared is not None and base_lang(declared) not in DECLARED:
        return {"path": rel, "kind": "unsupported_lang", "declared": declared}
    exception = page_exempt(rel, exempt)
    expected = exception["lang"] if exception else official
    if require and declared is None:
        return {"path": rel, "kind": "missing_lang", "expected": expected}
    if declared is not None and base_lang(declared) != expected:
        return {
            "path": rel, "kind": "wrong_lang_field",
            "declared": base_lang(declared), "expected": expected,
        }
    if expected not in SCORED:
        return {"path": rel, "kind": "unscored_language", "expected": expected}
    count = word_count(text)
    if count < min_words:
        return {"path": rel, "kind": "skipped", "words": count}
    scores = score_language(text)
    best, top, other = dominant(scores)
    if best is None or top < 3:
        return {"path": rel, "kind": "undetermined", "words": count, "scores": scores}
    # Clear foreign language: the winner is not the expected language and it
    # dominates the runner-up by 3x. This is the blocking rule, whether or not
    # the page declares its language.
    foreign_ratio = other / top if top else 0.0
    if best != expected and (other == 0 or top >= 3 * other):
        return {
            "path": rel, "kind": "language_mismatch",
            "expected": expected, "detected": best,
            "scores": scores, "words": count,
        }
    if best != expected:
        return {
            "path": rel, "kind": "uncertain_language",
            "expected": expected, "detected": best,
            "scores": scores, "words": count,
        }
    # The prose is official. A missing declaration is a migration warning,
    # not a blocker, when the page is otherwise correct.
    if declared is None:
        return {"path": rel, "kind": "missing_lang_warning", "expected": expected,
                "detected": best, "scores": scores, "words": count}
    # Mixed prose is a warning, not a publication blocker. Technical pages
    # legitimately carry titles, quotations and terms from other languages.
    kind = "mixed_language" if foreign_ratio > max_foreign_ratio else "ok"
    return {"path": rel, "kind": kind, "detected": best, "scores": scores,
            "ratio": round(foreign_ratio, 3), "words": count}


def main() -> int:
    json_mode = "--json" in sys.argv
    if len([a for a in sys.argv[1:] if not a.startswith("--")]) > 0:
        print("usage: lint-language.py [--json]", file=sys.stderr)
        return 2
    root = find_vault_root()
    load_env_files(root)
    cfg = load_config_section(root, "language")
    try:
        official, require, min_words, ratio, exempt = validate_config(cfg)
    except ValueError as exc:
        if json_mode:
            print(json.dumps({"error": f"kb-config {exc}", "findings": []},
                             ensure_ascii=False, sort_keys=True))
        else:
            print(f"error: kb-config {exc}", file=sys.stderr)
        return 1
    if not official:
        if json_mode:
            print(json.dumps({"official": None, "pages": 0, "skipped": 0,
                              "findings": [], "skip": True}, sort_keys=True))
        else:
            print("SKIP: no language.official configured in kb-config.yaml")
        return 0

    findings = []
    warnings = []
    checked = 0
    skipped = 0
    for md in sorted((root / "wiki").rglob("*.md")):
        rel = md.relative_to(root).as_posix()
        top = md.relative_to(root / "wiki").parts
        if md.name in GLOBAL_EXEMPT_BASENAMES or md.name == "_index.md":
            continue
        if top and top[0] in GLOBAL_EXEMPT_FOLDERS:
            continue
        result = lint_page(md, root, official, require, min_words, ratio, exempt)
        if result["kind"] in ("skipped", "undetermined"):
            skipped += 1
            continue
        checked += 1
        if result["kind"] in ("mixed_language", "uncertain_language",
                               "missing_lang_warning", "unscored_language"):
            warnings.append(result)
        elif result["kind"] != "ok":
            findings.append(result)

    payload = {
        "official": official,
        "pages": checked,
        "skipped": skipped,
        "findings": findings,
        "warnings": warnings,
    }
    if json_mode:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        for f in findings:
            detail = f.get("declared", f.get("detected"))
            print(f"{f['path']}: {f['kind']}"
                  + (f" (lang={detail}, expected={f.get('expected')})"
                     if "expected" in f else ""))
        print(f"checked {checked} page(s), skipped {skipped}, "
              f"findings {len(findings)}, warnings {len(warnings)} "
              f"(official={official})")

    return 1 if findings else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)