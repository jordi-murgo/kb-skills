#!/usr/bin/env python3
"""Tests for lint-language.py — the official-language publication gate.

Runs against a throwaway vault. A gate must be proven to fail on a fault
before it is trusted (AGENTS.md rule 3).
"""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "lint-language.py"

CA_TEXT = (
    "Aquesta pàgina explica com funciona el sistema i quins fitxers cal"
    " revisar abans de publicar. La informació es desa al wiki i queda"
    " disponible per a tot l'equip."
)
ES_TEXT = (
    "Esta página explica cómo funciona el sistema y qué archivos hay que"
    " revisar antes de publicar. La información se guarda en el wiki y"
    " queda disponible para todo el equipo."
)
EN_TEXT = (
    "This page explains how the system works and which files you must review"
    " before publishing. The information is stored in the wiki and is"
    " available to the whole team."
)


def page(body: str, lang: str | None = "ca") -> str:
    fm = ["---", 'title: "P"']
    if lang is not None:
        fm.append(f"lang: {lang}")
    fm.append("---")
    return "\n".join(fm) + "\n\n" + body + "\n"


class LanguageGateTest(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp(prefix="lint-language-"))
        (self.vault / "wiki").mkdir()
        (self.vault / ".git").mkdir()
        self.write_config("""
project:
  name: test
""")

    def tearDown(self):
        shutil.rmtree(self.vault, ignore_errors=True)

    def write_config(self, config: str):
        (self.vault / "kb-config.yaml").write_text(config, encoding="utf-8")

    def write_page(self, name: str, body: str, lang: str | None = "ca", sub: str = ""):
        target = self.vault / "wiki" / sub if sub else self.vault / "wiki"
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{name}.md").write_text(page(body, lang), encoding="utf-8")

    def run_lint(self, *args):
        return subprocess.run(
            ["python3", str(SCRIPT), "--json", *args],
            cwd=self.vault, capture_output=True, text=True, timeout=30,
        )

    def payload(self, *args):
        result = self.run_lint(*args)
        self.assertNotIn("Traceback", result.stderr)
        return result.returncode, json.loads(result.stdout)

    def configure(self, **overrides):
        values = {
            "official": "ca",
            "require_lang_field": True,
            "min_words": 10,
            "max_foreign_ratio": 0.15,
        }
        values.update(overrides)
        lines = ["language:"]
        for key, value in values.items():
            if isinstance(value, bool):
                value = "true" if value else "false"
            elif isinstance(value, list):
                lines.append(f"  {key}:")
                lines.extend(f"    - {item}" for item in value)
                continue
            lines.append(f"  {key}: {value}")
        self.write_config("\n".join(lines) + "\n")

    # -- gate ---------------------------------------------------------------

    def test_unconfigured_skips(self):
        code, data = self.payload()
        self.assertEqual(code, 0)
        self.assertEqual(data["findings"], [])

    def test_missing_lang_warns_but_does_not_block_when_not_required(self):
        self.configure(require_lang_field=False)
        self.write_page("migration", CA_TEXT, lang=None)
        code, data = self.payload()
        self.assertEqual(code, 0, data)
        self.assertEqual(data["findings"], [])
        self.assertEqual(data["warnings"][0]["kind"], "missing_lang_warning")

    def test_missing_lang_still_blocks_when_text_is_foreign(self):
        self.configure(require_lang_field=False)
        self.write_page("migration-foreign", ES_TEXT, lang=None)
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "language_mismatch")

    def test_official_page_passes(self):
        self.configure()
        self.write_page("ok", CA_TEXT)
        code, data = self.payload()
        self.assertEqual(code, 0, data)
        self.assertEqual(data["pages"], 1)
        self.assertEqual(data["findings"], [])

    def test_missing_lang_field_fails(self):
        self.configure()
        self.write_page("missing", CA_TEXT, lang=None)
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "missing_lang")

    def test_wrong_lang_field_fails_even_when_text_matches(self):
        self.configure()
        self.write_page("wrong-field", CA_TEXT, lang="es")
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "wrong_lang_field")

    def test_spanish_text_in_official_catalan_fails(self):
        self.configure()
        self.write_page("spanish", ES_TEXT, lang="ca")
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "language_mismatch")
        self.assertEqual(data["findings"][0]["detected"], "es")

    def test_english_text_in_official_catalan_fails(self):
        self.configure()
        self.write_page("english", EN_TEXT, lang="ca")
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "language_mismatch")
        self.assertEqual(data["findings"][0]["detected"], "en")

    def test_low_evidence_page_is_not_a_verdict(self):
        self.configure()
        self.write_page("unknown", "zzzz qqqq.", lang="ca")
        code, data = self.payload()
        self.assertEqual(code, 0)
        self.assertEqual(data["skipped"], 1)
        self.assertEqual(data["findings"], [])

    def test_spanish_text_with_clear_dominance_blocks(self):
        self.configure()
        self.write_page("spanish-clear", ES_TEXT + " " + ES_TEXT, lang="ca")
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "language_mismatch")
        self.assertEqual(data["findings"][0]["detected"], "es")

    def test_uncertain_language_does_not_block(self):
        self.configure()
        self.write_page("uncertain", CA_TEXT + " " + EN_TEXT, lang="ca")
        code, data = self.payload()
        self.assertEqual(code, 0, data)
        self.assertEqual(data["findings"], [])

    def test_short_page_is_skipped_not_passed(self):
        self.configure(min_words=40)
        self.write_page("short", "Poca cosa.", lang="ca")
        code, data = self.payload()
        self.assertEqual(code, 0)
        self.assertEqual(data["pages"], 0)
        self.assertEqual(data["skipped"], 1)

    def test_code_urls_citations_and_wikilinks_do_not_vote(self):
        self.configure()
        body = (
            "Aquest text explica el funcionament del servei i de la seva"
            " configuració. ```python\nprint('this is english code')\n```\n"
            "Vegeu [[Another Page]] i ^[.raw/source.md] per a més informació"
            " sobre el desplegament del sistema."
        )
        self.write_page("protected", body)
        code, data = self.payload()
        self.assertEqual(code, 0, data)

    def test_exemption_allows_a_declared_foreign_page(self):
        self.configure()
        self.write_config("""
language:
  official: ca
  require_lang_field: true
  min_words: 10
  exempt:
    - path: wiki/foreign.md
      lang: en
      reason: source notes stay in the source language
""")
        self.write_page("foreign", EN_TEXT, lang="en")
        code, data = self.payload()
        self.assertEqual(code, 0, data)

    def test_exemption_does_not_allow_a_missing_lang(self):
        self.configure()
        self.write_config("""
language:
  official: ca
  require_lang_field: true
  min_words: 10
  exempt:
    - path: wiki/foreign.md
      lang: en
      reason: source notes stay in the source language
""")
        self.write_page("foreign", EN_TEXT, lang=None)
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "missing_lang")

    def test_declared_unscored_language_warns(self):
        self.configure()
        self.write_config("""
language:
  official: pt
  min_words: 10
""")
        self.write_page("portuguese", "Esta página explica como o sistema funciona.", lang="pt")
        code, data = self.payload()
        self.assertEqual(code, 0, data)
        self.assertEqual(data["warnings"][0]["kind"], "unscored_language")

    def test_unsupported_lang_field_still_fails(self):
        self.configure()
        self.write_page("japanese", CA_TEXT, lang="ja")
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertEqual(data["findings"][0]["kind"], "unsupported_lang")

    def test_exemption_does_not_allow_wrong_foreign_language(self):
        self.configure()
        self.write_config("""
language:
  official: ca
  require_lang_field: true
  min_words: 10
  exempt:
    - path: wiki/foreign.md
      lang: en
      reason: source notes stay in the source language
""")
        self.write_page("foreign", ES_TEXT, lang="en")
        code, data = self.payload()
        self.assertEqual(code, 1)
        self.assertIn(data["findings"][0]["kind"],
                      ("wrong_lang_field", "language_mismatch"))

    def test_navigation_and_meta_pages_are_skipped(self):
        self.configure()
        self.write_page("index", ES_TEXT, lang=None)
        self.write_page("note", ES_TEXT, lang=None, sub="meta")
        code, data = self.payload()
        self.assertEqual(code, 0)
        self.assertEqual(data["pages"], 0)

    # -- config errors --------------------------------------------------------

    def test_invalid_official_fails(self):
        self.write_config("language:\n  official: ja\n")
        code, data = self.payload()
        self.assertEqual(code, 1)

    def test_invalid_ratio_fails(self):
        self.write_config("language:\n  official: ca\n  max_foreign_ratio: 2\n")
        code, data = self.payload()
        self.assertEqual(code, 1)

    def test_exemption_requires_reason(self):
        self.write_config("""
language:
  official: ca
  exempt:
    - path: wiki/x.md
      lang: en
""")
        code, data = self.payload()
        self.assertEqual(code, 1)

    def test_duplicate_exemption_path_fails(self):
        self.write_config("""
language:
  official: ca
  exempt:
    - path: wiki/x.md
      lang: en
      reason: one
    - path: wiki/x.md
      lang: es
      reason: two
""")
        code, data = self.payload()
        self.assertEqual(code, 1)

    def test_usage_error_on_positional_args(self):
        result = subprocess.run(
            ["python3", str(SCRIPT), "wiki/page.md"],
            cwd=self.vault, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
