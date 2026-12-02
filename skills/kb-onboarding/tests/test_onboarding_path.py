#!/usr/bin/env python3
"""Tests for onboarding-path.py: role scope, eligibility, order, gaps, freshness.

Every case builds a throwaway vault (wiki/ + .git + kb-config.yaml) under the
system temp directory and drives the script through its CLI. The freshness
gate is proven by fault injection (AGENTS.md rule 3): it must fail on a
deleted, demoted or newer cited page before it is trusted to pass.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "onboarding-path.py"

CONFIG = """\
onboarding:
  roles:
    dev:
      paths:
        - concepts
      tags:
        - dev
    ops:
      tags:
        - ops
"""

WIKILINK_RE = re.compile(r"\[\[([^\]|#]*)")


class VaultCase(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp(prefix="kb-onboarding-test-"))
        (self.vault / ".git").mkdir()
        (self.vault / "wiki").mkdir()
        self.config(CONFIG)

    def tearDown(self):
        shutil.rmtree(self.vault, ignore_errors=True)

    # -- fixture helpers ----------------------------------------------------

    def config(self, text: str):
        (self.vault / "kb-config.yaml").write_text(text, encoding="utf-8")

    def page(self, rel: str, body: str = "", maturity: str = "mature",
             verification: str = "supported", tags=("topic",),
             updated: str = "2026-11-01", extra: str = ""):
        path = self.vault / "wiki" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        tag_lines = "".join(f"  - {t}\n" for t in tags)
        path.write_text(
            "---\n"
            "type: concept\n"
            f'title: "{path.stem}"\n'
            "created: 2026-10-01\n"
            f"updated: {updated}\n"
            f"tags:\n{tag_lines}"
            f"maturity: {maturity}\n"
            f"verification: {verification}\n"
            f"{extra}"
            "---\n"
            f"{body}\n",
            encoding="utf-8",
        )
        return path

    def run_script(self, *args, cwd=None, script=SCRIPT):
        return subprocess.run(
            [sys.executable, str(script), *args],
            cwd=cwd or self.vault, capture_output=True, text=True, timeout=60,
        )

    def path_json(self, role="dev"):
        result = self.run_script("path", role, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def step_pages(self, payload):
        return [s["page"] for s in payload["steps"]]

    def gap(self, payload, key):
        for g in payload["gaps"]:
            if g.get("page") == key or g.get("target") == key:
                return g
        self.fail(f"no gap for {key}: {payload['gaps']}")

    def write_path_page(self, role="dev", updated="2026-12-02"):
        draft = self.run_script("path", role, "--markdown")
        self.assertEqual(draft.returncode, 0, draft.stderr)
        target = self.vault / "wiki" / "onboarding" / f"{role}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "---\n"
            "type: meta\n"
            f'title: "Onboarding path: {role}"\n'
            "created: 2026-12-01\n"
            f"updated: {updated}\n"
            "tags:\n  - onboarding\n"
            "maturity: developing\n"
            "verification: unreviewed\n"
            "---\n" + draft.stdout,
            encoding="utf-8",
        )
        return target

    def snapshot(self):
        state = {}
        for p in sorted(self.vault.rglob("*")):
            rel = str(p.relative_to(self.vault))
            if p.is_file():
                state[rel] = (hashlib.sha256(p.read_bytes()).hexdigest(),
                              p.stat().st_mtime_ns)
            else:
                state[rel] = "dir"
        return state


class EligibilityTest(VaultCase):
    """S2 + S4: only consolidated pages are steps; the rest are gaps."""

    def test_only_supported_developing_or_better_pages_become_steps(self):
        self.page("concepts/dev-page.md", maturity="developing")
        self.page("concepts/mat-page.md", maturity="mature")
        self.page("concepts/ever-page.md", maturity="evergreen")
        self.page("concepts/seed-page.md", maturity="seed")
        self.page("concepts/unrev-page.md", verification="unreviewed")
        self.page("concepts/disp-page.md", verification="disputed")
        payload = self.path_json()
        self.assertEqual(
            sorted(self.step_pages(payload)),
            ["concepts/dev-page.md", "concepts/ever-page.md", "concepts/mat-page.md"],
        )
        self.assertIn("seed", self.gap(payload, "concepts/seed-page.md")["reasons"])
        self.assertIn("unreviewed", self.gap(payload, "concepts/unrev-page.md")["reasons"])
        self.assertIn("disputed", self.gap(payload, "concepts/disp-page.md")["reasons"])
        for kind in {g["kind"] for g in payload["gaps"]}:
            self.assertEqual(kind, "not_eligible")

    def test_provisional_ledger_and_raw_are_never_cited(self):
        self.page("concepts/a.md", body="See [[.raw/notes/source]] and [[b]].")
        self.page("concepts/b.md")
        raw = self.vault / ".raw" / "notes"
        raw.mkdir(parents=True)
        (raw / "source.md").write_text(
            "---\ntype: concept\ntags:\n  - dev\nmaturity: mature\n"
            "verification: supported\n---\nraw text\n", encoding="utf-8")
        flow = self.vault / ".cache" / "knowledge-flow"
        flow.mkdir(parents=True)
        (flow / "observations.jsonl").write_text(
            json.dumps({"id": "o1", "page": "concepts/ghost.md", "tags": ["dev"],
                        "claim": "provisional"}) + "\n", encoding="utf-8")
        payload = self.path_json()
        self.assertEqual(sorted(self.step_pages(payload)),
                         ["concepts/a.md", "concepts/b.md"])
        self.assertEqual(payload["gaps"], [])
        draft = self.run_script("path", "dev", "--markdown").stdout
        for text in (json.dumps(payload), draft):
            self.assertNotIn(".raw", text)
            self.assertNotIn("observations", text)
            self.assertNotIn("ghost", text)

    def test_person_entities_are_never_listed(self):
        self.page("concepts/a.md")
        self.page("concepts/jane-doe.md", extra="entity_kind: person\n")
        payload = self.path_json()
        text = json.dumps(payload) + self.run_script("path", "dev", "--markdown").stdout
        self.assertNotIn("jane", text)
        self.assertEqual(self.step_pages(payload), ["concepts/a.md"])


class OrderTest(VaultCase):
    """S3: prerequisites first; documented tie and cycle rules."""

    def test_prerequisites_come_first(self):
        self.page("concepts/a.md", body="Builds on [[b]].")
        self.page("concepts/b.md", body="Needs [[c|the basics]].")
        self.page("concepts/c.md")
        payload = self.path_json()
        self.assertEqual(self.step_pages(payload),
                         ["concepts/c.md", "concepts/b.md", "concepts/a.md"])
        self.assertEqual(payload["steps"][2]["after"], ["concepts/b.md"])

    def test_ties_break_by_wiki_relative_path(self):
        self.page("concepts/zeta.md")
        self.page("concepts/alpha.md")
        self.page("concepts/mid.md")
        payload = self.path_json()
        self.assertEqual(self.step_pages(payload),
                         ["concepts/alpha.md", "concepts/mid.md", "concepts/zeta.md"])

    def test_cycle_is_broken_by_fewest_unplaced_prerequisites_then_path(self):
        self.page("concepts/p.md", body="[[q]]")
        self.page("concepts/q.md", body="[[p#Intro]]")
        self.page("concepts/r.md")
        first = self.path_json()
        self.assertEqual(self.step_pages(first),
                         ["concepts/r.md", "concepts/p.md", "concepts/q.md"])
        p_step = first["steps"][1]
        self.assertTrue(p_step["cycle"])
        self.assertEqual(p_step["deferred"], ["concepts/q.md"])
        self.assertFalse(first["steps"][2]["cycle"])
        self.assertEqual(first, self.path_json(), "order must be deterministic")

    def test_cycle_break_never_places_a_step_before_its_prerequisite(self):
        # `decisions/` sorts before `concepts/` and every one of these three pages
        # waits on exactly one unplaced page, so the old "fewest unplaced
        # prerequisites, then path" rule picked the decision and placed it before
        # the page it links to. Only a member of the cycle may be picked.
        self.page("concepts/standalone.md")  # keeps the configured path present
        self.page("decisions/adopt-a.md", body="[[b]]", tags=("dev",))
        self.page("product/b.md", body="[[c]]", tags=("dev",))
        self.page("product/c.md", body="[[b]]", tags=("dev",))
        payload = self.path_json()
        steps = payload["steps"][1:]
        pages = [s["page"] for s in steps]
        self.assertEqual(pages, ["product/b.md", "decisions/adopt-a.md", "product/c.md"])
        # the cycle is broken inside itself, never by hoisting its waiter
        self.assertTrue(steps[0]["cycle"])
        self.assertEqual(steps[0]["deferred"], ["product/c.md"])
        self.assertFalse(steps[1]["cycle"])
        self.assertEqual(steps[1]["after"], ["product/b.md"])
        self.assertFalse(steps[2]["cycle"])
        self.assertEqual(steps[2]["after"], ["product/b.md"])


class GapTest(VaultCase):
    """S4: missing link targets are gaps; links resolve case-sensitively."""

    def test_missing_link_targets_are_gaps_with_their_linkers(self):
        self.page("concepts/a.md", body="[[Nope]] and [[Nope#h|alias]] and [[b]]")
        self.page("concepts/b.md", maturity="seed", body="[[Also Missing]]")
        payload = self.path_json()
        nope = self.gap(payload, "Nope")
        self.assertEqual(nope["kind"], "missing_page")
        self.assertEqual(nope["linked_from"], ["concepts/a.md"])
        self.assertEqual(self.gap(payload, "Also Missing")["linked_from"],
                         ["concepts/b.md"])
        self.assertEqual(self.gap(payload, "concepts/b.md")["linked_from"],
                         ["concepts/a.md"])
        self.assertEqual(self.step_pages(payload), ["concepts/a.md"])

    def test_wikilinks_resolve_case_sensitively_by_filename(self):
        self.page("concepts/Alpha.md")
        self.page("concepts/b.md", body="[[Alpha]] [[alpha]] [[concepts/Alpha]]")
        payload = self.path_json()
        self.assertEqual(self.step_pages(payload),
                         ["concepts/Alpha.md", "concepts/b.md"])
        self.assertEqual([g.get("target") for g in payload["gaps"]], ["alpha"])

    def test_markdown_draft_links_steps_only(self):
        self.page("concepts/a.md", body="[[b]] [[Nope]]")
        self.page("concepts/b.md", maturity="seed")
        draft = self.run_script("path", "dev", "--markdown")
        self.assertEqual(draft.returncode, 0, draft.stderr)
        links = {m.strip() for m in WIKILINK_RE.findall(draft.stdout)}
        self.assertEqual(links, {"a"})
        self.assertIn("concepts/b.md", draft.stdout)
        self.assertIn("Nope", draft.stdout)


class DraftTest(VaultCase):
    """--markdown prints a complete page: frontmatter an agent can copy verbatim."""

    @staticmethod
    def frontmatter_of(text):
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if not m:
            raise AssertionError("draft carries no frontmatter")
        fm = {}
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith((" ", "-")):
                key, _, value = line.partition(":")
                fm[key.strip()] = value.strip()
        return fm, text[m.end():]

    def page_of_type(self, rel, type_):
        path = self.vault / "wiki" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\ntype: {type_}\ntitle: \"{path.stem}\"\ncreated: 2026-10-01\n"
            "updated: 2026-11-01\ntags:\n  - dev\nmaturity: mature\n"
            "verification: supported\n---\n", encoding="utf-8")

    def test_draft_carries_valid_frontmatter(self):
        self.page("concepts/a.md")
        self.page_of_type("meta/conventions.md", "meta")
        draft = self.run_script("path", "dev", "--markdown")
        self.assertEqual(draft.returncode, 0, draft.stderr)
        fm, body = self.frontmatter_of(draft.stdout)
        today = datetime.now(timezone.utc).date().isoformat()
        self.assertEqual(fm["type"], "meta")
        self.assertEqual(fm["title"], '"Onboarding path: dev"')
        self.assertEqual((fm["created"], fm["updated"]), (today, today))
        self.assertEqual(fm["maturity"], "developing")
        self.assertEqual(fm["verification"], "unreviewed")
        self.assertIn("  - onboarding\n  - dev\n", draft.stdout)
        self.assertTrue(body.lstrip("\n").startswith("# Onboarding path: dev"))
        self.assertEqual(draft.stdout, self.run_script("path", "dev", "--markdown").stdout,
                         "draft must be deterministic")

    def test_draft_type_never_invented(self):
        self.page("concepts/a.md")  # only 'concept' pages exist: fall back to it
        draft = self.run_script("path", "dev", "--markdown")
        fm, _ = self.frontmatter_of(draft.stdout)
        self.assertEqual(fm["type"], "concept")


class RoleConfigTest(VaultCase):
    """S5: roles come from kb-config.yaml only."""

    def test_scope_by_paths_or_tags(self):
        self.page("concepts/a.md")
        self.page("decisions/tagged.md", tags=("dev",))
        self.page("decisions/other.md", tags=("ops",))
        dev = self.path_json("dev")
        self.assertEqual(sorted(self.step_pages(dev)),
                         ["concepts/a.md", "decisions/tagged.md"])
        ops = self.path_json("ops")
        self.assertEqual(self.step_pages(ops), ["decisions/other.md"])

    def test_roles_lists_configured_roles(self):
        result = self.run_script("roles")
        self.assertEqual(result.returncode, 0, result.stderr)
        roles = json.loads(result.stdout)
        self.assertEqual([r["role"] for r in roles], ["dev", "ops"])
        self.assertEqual(roles[0]["paths"], ["concepts"])
        self.assertEqual(roles[1]["tags"], ["ops"])

    def test_missing_role_names_the_key(self):
        result = self.run_script("path", "qa")
        self.assertEqual(result.returncode, 2)
        self.assertIn("key `onboarding.roles.qa`", result.stderr)

    def test_missing_section_names_the_key(self):
        self.config("project:\n  name: x\n")
        for args in (("roles",), ("path", "dev")):
            result = self.run_script(*args)
            self.assertEqual(result.returncode, 2, args)
            self.assertIn("key `onboarding`", result.stderr)

    def test_missing_config_file_names_the_key(self):
        (self.vault / "kb-config.yaml").unlink()
        result = self.run_script("path", "dev")
        self.assertEqual(result.returncode, 2)
        self.assertIn("key `onboarding", result.stderr)

    def test_configured_path_that_does_not_exist_names_the_key(self):
        self.config("onboarding:\n  roles:\n    dev:\n      paths: [nowhere]\n")
        result = self.run_script("path", "dev")
        self.assertEqual(result.returncode, 2)
        self.assertIn("key `onboarding.roles.dev.paths`", result.stderr)


class FreshnessGateTest(VaultCase):
    """S6: `check` fails on each stale condition and passes when fresh."""

    def setUp(self):
        super().setUp()
        self.page("concepts/a.md", body="[[b]]")
        self.page("concepts/b.md", updated="2026-12-02T10:00:00Z")
        self.target = self.write_path_page(updated="2026-12-02")

    def check(self, *role):
        return self.run_script("check", *role)

    def test_fresh_path_passes(self):
        result = self.check("dev")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.check().returncode, 0)

    def test_deleted_page_fails(self):
        (self.vault / "wiki" / "concepts" / "b.md").unlink()
        result = self.check("dev")
        self.assertEqual(result.returncode, 1)
        self.assertIn("[[b]]", result.stdout)
        self.assertIn("does not exist", result.stdout)

    def test_page_no_longer_eligible_fails(self):
        self.page("concepts/b.md", verification="disputed", updated="2026-11-01")
        result = self.check("dev")
        self.assertEqual(result.returncode, 1)
        self.assertIn("disputed", result.stdout)

    def test_page_updated_after_the_path_fails(self):
        self.page("concepts/a.md", body="[[b]]", updated="2026-12-03")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("[[a]]", result.stdout)
        self.assertIn("2026-12-03", result.stdout)

    def test_missing_path_page_fails(self):
        self.target.unlink()
        self.assertEqual(self.check("dev").returncode, 1)


class SafetyTest(VaultCase):
    """S7 + S9: read-only, and refuses anything that is not a vault."""

    def test_script_writes_nothing(self):
        self.page("concepts/a.md", body="[[b]] [[Nope]]")
        self.page("concepts/b.md", maturity="seed")
        (self.vault / ".raw").mkdir()
        (self.vault / ".raw" / "x.md").write_text("raw\n", encoding="utf-8")
        self.write_path_page()
        before = self.snapshot()
        for args in (("roles",), ("path", "dev"), ("path", "dev", "--markdown"),
                     ("check",), ("check", "dev")):
            self.run_script(*args)
        self.assertEqual(self.snapshot(), before)

    def _isolated_script(self):
        holder = Path(tempfile.mkdtemp(prefix="kb-onboarding-script-"))
        self.addCleanup(shutil.rmtree, holder, True)
        copy = holder / "onboarding-path.py"
        shutil.copy2(SCRIPT, copy)
        return copy

    def test_refuses_a_skill_directory_named_wiki(self):
        (self.vault / "wiki" / "SKILL.md").write_text("---\nname: wiki\n---\n")
        result = self.run_script("roles", script=self._isolated_script())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("vault root not found", result.stderr)

    def test_refuses_outside_a_git_and_wiki_vault(self):
        shutil.rmtree(self.vault / ".git")
        result = self.run_script("roles", script=self._isolated_script())
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("vault root not found", result.stderr)

    def test_resolves_the_vault_from_a_subdirectory(self):
        self.page("concepts/a.md")
        result = self.run_script("path", "dev", cwd=self.vault / "wiki" / "concepts")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["steps"][0]["page"], "concepts/a.md")


if __name__ == "__main__":
    unittest.main()
