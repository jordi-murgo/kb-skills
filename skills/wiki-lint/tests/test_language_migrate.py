#!/usr/bin/env python3
"""Tests for language-migrate.py — the legacy-page language annotator.

Model calls are stubbed; the tests pin down the safety properties:
- dry-run writes nothing in wiki/,
- --write adds only high-confidence `lang:` and never changes existing ones,
- low confidence, low margin and `unknown` go to review,
- existing `lang:` pages are not candidates.
"""

import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "language-migrate.py"
spec = importlib.util.spec_from_file_location("language_migrate", SCRIPT)
lm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lm)

CA = "Aquesta pàgina explica com funciona el sistema i quins fitxers cal revisar."
ES = "Esta página explica cómo funciona el sistema y qué archivos hay que revisar."
EN = "This page explains how the system works and which files you must review."


def answer(choice, confidence, margin, runner="es"):
    return {"choice": choice, "confidence": confidence, "margin": margin,
            "ranked": [(choice, confidence), (runner, confidence - margin)]}


class LanguageMigrateTest(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp(prefix="language-migrate-"))
        (self.vault / "wiki").mkdir()
        (self.vault / ".git").mkdir()
        (self.vault / "kb-config.yaml").write_text("language:\n  official: ca\n")
        self._cwd = Path.cwd()
        os.chdir(self.vault)

    def tearDown(self):
        os.chdir(self._cwd)
        shutil.rmtree(self.vault, ignore_errors=True)

    def page(self, name, body, lang=None):
        fm = ["---", 'title: "P"']
        if lang:
            fm.append(f"lang: {lang}")
        fm.append("---")
        path = self.vault / "wiki" / f"{name}.md"
        path.write_text("\n".join(fm) + "\n\n" + body + "\n", encoding="utf-8")
        return path

    def run_migration(self, write=False, answers=None):
        original = lm.classify
        calls = []

        def fake(endpoint, model, text, api_key):
            calls.append(text)
            return answers[len(calls) - 1]

        lm.classify = fake
        old_argv = list(lm.sys.argv)
        lm.sys.argv = ["language-migrate.py", "--json"] + (["--write"] if write else [])
        try:
            code = lm.main()
        finally:
            lm.classify = original
            lm.sys.argv = old_argv
        report = json.loads((self.vault / ".cache" / "language-migration.json").read_text())
        return code, report, calls

    def test_dry_run_does_not_write_lang_or_report_into_wiki(self):
        path = self.page("legacy", CA)
        before = path.read_text()
        code, report, _ = self.run_migration(answers=[answer("ca", 0.95, 0.8)])
        self.assertEqual(code, 0)
        self.assertEqual(path.read_text(), before)
        self.assertEqual(report["usable"], 1)
        self.assertEqual(report["written"], [])
        self.assertFalse((self.vault / "wiki" / "meta").exists())

    def test_write_adds_lang_after_title(self):
        path = self.page("legacy", CA)
        code, report, _ = self.run_migration(write=True, answers=[answer("ca", 0.95, 0.8)])
        self.assertEqual(code, 0)
        text = path.read_text()
        self.assertIn('title: "P"\nlang: ca\n---', text)
        self.assertEqual(report["written"], ["wiki/legacy.md"])
        self.assertIn(CA, text)
        # The blank line between the closing --- and the body must survive.
        self.assertIn('---\n\n' + CA, text)

    def test_write_preserves_page_bytes_apart_from_lang(self):
        path = self.page("legacy", CA)
        before = path.read_text()
        self.run_migration(write=True, answers=[answer("ca", 0.95, 0.8)])
        after = path.read_text()
        restored = after.replace('lang: ca\n', '', 1)
        self.assertEqual(restored, before)

    def test_existing_lang_is_never_changed(self):
        path = self.page("done", CA, lang="en")
        before = path.read_text()
        code, report, calls = self.run_migration(write=True, answers=[])
        self.assertEqual(code, 0)
        self.assertEqual(path.read_text(), before)
        self.assertEqual(report["candidates"], 0)
        self.assertEqual(calls, [])

    def test_low_confidence_stays_review_and_is_not_written(self):
        path = self.page("mixed", CA + " " + EN)
        before = path.read_text()
        code, report, _ = self.run_migration(write=True, answers=[answer("ca", 0.57, 0.32)])
        self.assertEqual(code, 0)
        self.assertEqual(path.read_text(), before)
        self.assertEqual(report["usable"], 0)
        self.assertEqual(report["review"], 1)
        self.assertFalse(report["results"][0]["usable"])

    def test_low_margin_stays_review(self):
        path = self.page("close", CA)
        code, report, _ = self.run_migration(
            write=True, answers=[answer("ca", 0.95, 0.10)]
        )
        self.assertEqual(path.read_text().count("lang:"), 0)
        self.assertEqual(report["usable"], 0)
        self.assertEqual(report["review"], 1)

    def test_unknown_choice_stays_review(self):
        path = self.page("unknown", CA)
        code, report, _ = self.run_migration(
            write=True, answers=[answer("unknown", 0.99, 0.9)]
        )
        self.assertEqual(path.read_text().count("lang:"), 0)
        self.assertEqual(report["usable"], 0)
        self.assertEqual(report["review"], 1)

    def test_short_pages_are_not_candidates(self):
        self.page("short", "Poca cosa.")
        code, report, calls = self.run_migration(answers=[])
        self.assertEqual(report["candidates"], 0)
        self.assertEqual(calls, [])

    def test_navigation_and_meta_pages_are_skipped(self):
        (self.vault / "wiki" / "meta").mkdir()
        (self.vault / "wiki" / "meta" / "x.md").write_text("---\ntitle: x\n---\n" + ES)
        (self.vault / "wiki" / "index.md").write_text("---\ntitle: x\n---\n" + ES)
        code, report, calls = self.run_migration(answers=[])
        self.assertEqual(report["candidates"], 0)
        self.assertEqual(calls, [])

    def test_no_writes_when_write_flag_has_no_usable_results(self):
        self.page("legacy", CA)
        code, report, _ = self.run_migration(
            write=True, answers=[answer("unknown", 0.99, 0.9)]
        )
        self.assertEqual(report["written"], [])
        self.assertEqual(report["usable"], 0)

    def test_choice_payload_contains_all_supported_languages(self):
        payload = lm.choice_payload("m", "text")
        self.assertEqual(payload["questions"]["language"]["type"], "choice")
        self.assertEqual(set(payload["questions"]["language"]["criteria"]),
                         set(lm.LANGUAGES) | {lm.UNKNOWN})

    def test_invalid_thresholds_fail_before_calls(self):
        old_argv = list(lm.sys.argv)
        lm.sys.argv = ["language-migrate.py", "--min-confidence", "2"]
        try:
            with self.assertRaises(SystemExit):
                lm.main()
        finally:
            lm.sys.argv = old_argv


if __name__ == "__main__":
    unittest.main()
