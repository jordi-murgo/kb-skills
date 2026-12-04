"""Tests for kb-setup/scripts/init-project.py (driven through its CLI)."""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KB_SETUP = Path(__file__).resolve().parents[1]
REPO = KB_SETUP.parent
SCRIPT = KB_SETUP / "scripts" / "init-project.py"
BEGIN = "<!-- kb-skills:wiki-maintenance:start -->"
END = "<!-- kb-skills:wiki-maintenance:end -->"

ANSWERS = {
    "project": {"name": "acme", "keywords": ["acme", "billing platform"]},
    "jira": {"enabled": True, "base_url": "https://acme.atlassian.net", "project_key": "ACME"},
    "m365": {"enabled": False},
    "wiki_publish": {"enabled": True, "target": "gitlab",
                     "repo": "git@gitlab.com:acme/kb.wiki.git"},
    "embeddings": True,
    "code_search": {"source_dirs": ["projects"]},
    "repos": {"svc": "git@github.com:acme/svc.git"},
}


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                          cwd=cwd, capture_output=True, text=True)


def snapshot(root: Path):
    out = {}
    for p in sorted(root.rglob("*")):
        if ".git" in p.relative_to(root).parts[:1]:
            continue
        rel = str(p.relative_to(root))
        if p.is_symlink():
            out[rel] = "link:" + str(p.readlink())
        elif p.is_file():
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            out[rel] = "dir"
    return out


class Base(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.root = Path(self._td.name) / "proj"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        for name in ("alpha", "beta"):
            d = self.root / ".agents" / "skills" / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {name}\n---\n")
        self.answers = Path(self._td.name) / "answers.json"
        self.write_answers(ANSWERS)

    def write_answers(self, data):
        self.answers.write_text(json.dumps(data))

    def init(self, *extra):
        return run("init", "--answers", self.answers, "--root", self.root, *extra)


class InitTests(Base):
    def test_dry_run_writes_nothing(self):
        before = snapshot(self.root)
        r = self.init("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(snapshot(self.root), before)
        self.assertIn("created", r.stdout)

    def test_init_creates_everything(self):
        r = self.init()
        self.assertEqual(r.returncode, 0, r.stderr)
        for n in ("alpha", "beta"):
            link = self.root / ".claude" / "skills" / n
            self.assertTrue(link.is_symlink())
            self.assertEqual(str(link.readlink()), f"../../.agents/skills/{n}")
            self.assertTrue((link / "SKILL.md").is_file())
        gi = (self.root / ".gitignore").read_text().splitlines()
        self.assertIn(".claude/*", gi)
        self.assertIn("!.claude/skills/", gi)
        self.assertNotIn(".cache/", gi)
        self.assertNotIn(".raw/", gi)
        self.assertEqual((self.root / ".cache/.gitignore").read_text().splitlines()[-2:],
                         ["*", "!.gitignore"])
        self.assertTrue((self.root / ".env.example").is_file())
        self.assertEqual((self.root / "AGENTS.md").read_text().count(BEGIN), 1)
        cfg = (self.root / "kb-config.yaml").read_text()
        self.assertNotIn("{{", cfg)
        self.assertIn("jira:", cfg)
        self.assertNotIn("m365:", cfg)  # disabled sections are omitted
        self.assertFalse((self.root / "wiki").exists())
        self.assertFalse((self.root / ".raw").exists())

    def test_second_run_is_unchanged(self):
        self.init()
        before = snapshot(self.root)
        r = self.init()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(snapshot(self.root), before)
        statuses = [l.split("]")[0].lstrip("[") for l in r.stdout.splitlines() if l.startswith("[")]
        self.assertTrue(statuses)
        self.assertTrue(set(statuses) <= {"unchanged", "skipped"}, r.stdout)
        self.assertNotIn("[created]", r.stdout)
        self.assertNotIn("[updated]", r.stdout)

    def test_existing_config_untouched(self):
        (self.root / "kb-config.yaml").write_text("project:\n  name: mine\n")
        r = self.init()
        self.assertEqual((self.root / "kb-config.yaml").read_text(), "project:\n  name: mine\n")
        self.assertIn("[skipped] kb-config", r.stdout)

    def test_agents_block_inserted_once_and_content_preserved(self):
        (self.root / "AGENTS.md").write_text("# Mine\n\nKeep this rule.\n")
        self.init()
        self.init()
        text = (self.root / "AGENTS.md").read_text()
        self.assertTrue(text.startswith("# Mine\n\nKeep this rule.\n"))
        self.assertEqual(text.count(BEGIN), 1)
        self.assertEqual(text.count(END), 1)

    def test_agents_block_replaced_only_inside_markers(self):
        (self.root / "AGENTS.md").write_text(
            f"top\n\n{BEGIN}\nstale\n{END}\n\nbottom\n")
        self.init()
        text = (self.root / "AGENTS.md").read_text()
        self.assertNotIn("stale", text)
        self.assertTrue(text.startswith("top\n\n"))
        self.assertTrue(text.endswith("\n\nbottom\n"))
        self.assertEqual(text.count(BEGIN), 1)

    def test_malformed_markers_stop(self):
        original = f"x\n{BEGIN}\nhalf\n"
        (self.root / "AGENTS.md").write_text(original)
        r = self.init()
        self.assertEqual(r.returncode, 1)
        self.assertEqual((self.root / "AGENTS.md").read_text(), original)

    def test_legacy_ignore_rules_are_rewritten(self):
        (self.root / ".gitignore").write_text("node_modules/\n.claude/\n.cache/\n")
        self.init()
        gi = (self.root / ".gitignore").read_text().splitlines()
        self.assertNotIn(".cache/", gi)
        self.assertNotIn(".claude/", gi)
        self.assertIn("node_modules/", gi)
        self.assertIn(".cache/*", gi)
        self.assertIn("!.cache/.gitignore", gi)

    def test_broken_existing_link_is_repaired(self):
        link = self.root / ".claude" / "skills" / "alpha"
        link.parent.mkdir(parents=True)
        link.symlink_to("alpha")  # self-pointing trap
        r = self.init()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((link / "SKILL.md").is_file())


class RefusalTests(Base):
    def assert_refused(self, data, needle=None):
        self.write_answers(data)
        before = snapshot(self.root)
        r = self.init()
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(snapshot(self.root), before)
        if needle:
            self.assertIn(needle, r.stderr)

    def with_(self, **over):
        d = json.loads(json.dumps(ANSWERS))
        d.update(over)
        return d

    def test_credential_keys_refused(self):
        d = self.with_()
        d["jira"]["api_token"] = "x"
        self.assert_refused(d, "credential")

    def test_credential_values_refused(self):
        d = self.with_()
        d["wiki_publish"]["repo"] = "https://user:hunter2@gitlab.com/acme/kb.wiki.git"
        self.assert_refused(d, "credential")
        d = self.with_()
        d["project"]["keywords"] = ["ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"]
        self.assert_refused(d, "credential")

    def test_path_traversal_refused(self):
        for bad in ("/etc", "~/x", "../up", "a/../../b"):
            d = self.with_(code_search={"source_dirs": [bad]})
            self.assert_refused(d, "relative")

    def test_unknown_key_refused(self):
        self.assert_refused(self.with_(bogus={}), "unknown")

    def test_missing_required_refused(self):
        d = self.with_()
        del d["jira"]["project_key"]
        self.assert_refused(d, "project_key")

    def test_upstream_repo_refused(self):
        up = Path(self._td.name) / "upstream"
        for n in ("one", "two", "three"):
            (up / n).mkdir(parents=True)
            (up / n / "SKILL.md").write_text("x")
        subprocess.run(["git", "init", "-q"], cwd=up, check=True)
        r = run("init", "--answers", self.answers, "--root", up)
        self.assertEqual(r.returncode, 2)
        self.assertIn("upstream", r.stderr)
        self.assertFalse((up / "kb-config.yaml").exists())

    def test_upstream_repo_with_wiki_skill_dir_refused(self):
        # the real upstream repo has a wiki/ directory: it is the `wiki` SKILL, not a vault
        up = Path(self._td.name) / "upstream-wiki"
        for n in ("one", "two", "wiki"):
            (up / n).mkdir(parents=True)
            (up / n / "SKILL.md").write_text("x")
        subprocess.run(["git", "init", "-q"], cwd=up, check=True)
        r = run("init", "--answers", self.answers, "--root", up)
        self.assertEqual(r.returncode, 2)
        self.assertIn("upstream", r.stderr)
        self.assertFalse((up / "kb-config.yaml").exists())

    def test_upstream_repo_with_skills_dir_layout_refused(self):
        # upstream layout: every skill lives under skills/, none at the root
        up = Path(self._td.name) / "upstream-nested"
        for n in ("one", "two", "wiki"):
            (up / "skills" / n).mkdir(parents=True)
            (up / "skills" / n / "SKILL.md").write_text("x")
        subprocess.run(["git", "init", "-q"], cwd=up, check=True)
        r = run("init", "--answers", self.answers, "--root", up)
        self.assertEqual(r.returncode, 2)
        self.assertIn("upstream", r.stderr)
        self.assertFalse((up / "kb-config.yaml").exists())

    def test_real_vault_with_wiki_dir_is_accepted(self):
        proj = Path(self._td.name) / "vault"
        (proj / "wiki").mkdir(parents=True)
        (proj / "wiki" / "index.md").write_text("# index\n")
        for n in ("one", "two"):
            (proj / ".agents" / "skills" / n).mkdir(parents=True)
            (proj / ".agents" / "skills" / n / "SKILL.md").write_text("x")
        subprocess.run(["git", "init", "-q"], cwd=proj, check=True)
        r = run("init", "--answers", self.answers, "--root", proj, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_no_git_root_refused(self):
        bare = Path(self._td.name) / "nogit"
        bare.mkdir()
        r = run("init", "--answers", self.answers, "--root", bare)
        self.assertEqual(r.returncode, 2)

    def test_root_resolves_from_cwd(self):
        sub = self.root / "deep" / "er"
        sub.mkdir(parents=True)
        r = run("init", "--answers", self.answers, "--dry-run", cwd=sub)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(str(self.root.resolve()), r.stdout)


class QuestionsTests(unittest.TestCase):
    def test_questions_template_is_valid_json_and_round_trips(self):
        r = run("questions")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        for key in ("project", "jira", "m365", "wiki_publish"):
            self.assertIn(key, data)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            ans = root.parent / (root.name + "-answers.json")
            data["project"]["name"] = "demo"
            ans.write_text(json.dumps(data))
            self.addCleanup(ans.unlink)
            r = run("init", "--answers", ans, "--root", root, "--dry-run")
            self.assertEqual(r.returncode, 0, r.stderr)


class DoctorTests(Base):
    """doctor reports presence, never values, and fails only on required items."""

    def test_missing_jira_credentials_fail_and_never_print_values(self):
        self.init()  # ANSWERS enables jira
        env = {k: v for k, v in os.environ.items()
               if k not in ("ATLASSIAN_EMAIL", "ATLASSIAN_API_KEY")}
        r = subprocess.run([sys.executable, str(SCRIPT), "doctor", "--root", str(self.root)],
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("MISS ATLASSIAN_EMAIL", r.stdout)
        self.assertIn("MISS ATLASSIAN_API_KEY", r.stdout)

    def test_credentials_in_env_local_pass_and_value_is_not_printed(self):
        self.init()
        (self.root / ".env.local").write_text(
            "ATLASSIAN_EMAIL=someone@example.com\nATLASSIAN_API_KEY=canary-secret-value\n")
        r = run("doctor", "--root", self.root)
        self.assertNotIn("canary-secret-value", r.stdout + r.stderr)
        self.assertIn("ATLASSIAN_API_KEY", r.stdout)
        self.assertNotIn("MISS ATLASSIAN_API_KEY", r.stdout)

    def test_optional_tool_missing_does_not_fail(self):
        # ANSWERS enables neither m365 nor gmail nor doc-pipeline, so a missing
        # gws/pwsh/markit is optional and must not flip the exit code.
        self.init()
        r = run("doctor", "--root", self.root, "--json")
        data = json.loads(r.stdout)
        gws = [c for c in data["checks"] if c["name"] == "gws"][0]
        self.assertFalse(gws["required"])

    def test_json_shape(self):
        self.init()
        r = run("doctor", "--root", self.root, "--json")
        data = json.loads(r.stdout)
        self.assertEqual(set(data), {"root", "ok", "checks"})
        self.assertTrue(all({"kind", "name", "ok", "detail"} <= set(c) for c in data["checks"]))

    def test_every_row_carries_an_actionable_hint(self):
        # A missing tool or credential must say how to fix it, or the user is
        # left guessing the package name (the `markit` trap) or the token page.
        self.init()
        r = run("doctor", "--root", self.root, "--json")
        rows = json.loads(r.stdout)["checks"]
        tools = [c for c in rows if c["kind"] == "tool"]
        self.assertTrue(all(c.get("install") for c in tools),
                        [c["name"] for c in tools if not c.get("install")])
        self.assertIn("@shiftlabs/markit", [c for c in tools if c["name"] == "markit"][0]["install"])

    def test_missing_credential_prints_how_to_obtain_it(self):
        self.init()
        env = {k: v for k, v in os.environ.items()
               if k not in ("ATLASSIAN_EMAIL", "ATLASSIAN_API_KEY")}
        r = subprocess.run([sys.executable, str(SCRIPT), "doctor", "--root", str(self.root)],
                           capture_output=True, text=True, env=env)
        self.assertIn("how:", r.stdout)
        self.assertIn("id.atlassian.com/manage-profile/security/api-tokens", r.stdout)

    def test_every_platform_covers_every_tool_and_credential(self):
        # A missing hint is a dead end for the user, and this repo runs on more
        # than one OS: assert the tables are complete rather than trusting them.
        spec = importlib.util.spec_from_file_location("init_project_under_test", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        names = [tool[0] for tool in module.TOOLS] + ["ATLASSIAN_EMAIL", "ATLASSIAN_API_KEY"]
        for platform in ("macos", "linux", "windows"):
            for name in names:
                with self.subTest(platform=platform, item=name):
                    self.assertTrue(module.HINTS[platform].get(name))

    def test_hint_follows_the_running_platform(self):
        spec = importlib.util.spec_from_file_location("init_project_under_test", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.HINTS[module._platform()]["markit"],
                         module._tool_hint("markit"))
        self.assertIn("@shiftlabs/markit", module._tool_hint("markit"))


class VerifyTests(Base):
    def test_good_tree_passes(self):
        self.init()
        r = run("verify", "--root", self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_broken_symlink_fails(self):
        self.init()
        link = self.root / ".claude" / "skills" / "alpha"
        link.unlink()
        link.symlink_to("alpha")
        r = run("verify", "--root", self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAIL", r.stdout)

    def test_unignored_settings_fails(self):
        self.init()
        (self.root / ".gitignore").write_text("")
        r = run("verify", "--root", self.root)
        self.assertEqual(r.returncode, 1)

    def test_ignored_raw_fails(self):
        self.init()
        with open(self.root / ".gitignore", "a") as f:
            f.write(".raw/\n")
        self.assertEqual(run("verify", "--root", self.root).returncode, 1)

    def test_missing_required_config_key_fails(self):
        self.init()
        (self.root / "kb-config.yaml").write_text("jira:\n  enabled: true\n")
        self.assertEqual(run("verify", "--root", self.root).returncode, 1)


class ConsumerTests(Base):
    def test_generated_config_accepted_by_jira_loader(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML not installed")
        path = REPO / "kb-jira-sync" / "scripts" / "import-jira.py"
        self.init()
        (self.root / "wiki").mkdir()  # the loader's root walk needs wiki/ + .git
        cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, cwd)
        spec = importlib.util.spec_from_file_location("import_jira", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        jira = mod.load_config(self.root, "jira")
        self.assertEqual(jira["project_key"], "ACME")
        self.assertEqual(jira["base_url"], "https://acme.atlassian.net")
        emb = mod.load_config(self.root, "embeddings")
        self.assertEqual(emb["source_dirs"], ["wiki"])


class TemplateTests(unittest.TestCase):
    """Upstream-facing guards. REPO is skills/; UPSTREAM is the kb-skills root
    (absent when this skill was copied into a project on its own)."""

    UPSTREAM = KB_SETUP.parents[1]
    UNSAFE_DEFAULT = ("${WIKI_VET_MODEL:-clef-flash", 'or "clef-flash', "=clef-flash:9b")
    CONFIG_SURFACES = (
        "kb-config.example.yaml", ".env.example",
        "skills/kb-setup/assets/env.example", "skills/kb-setup/references/kb-config-schema.md",
        "skills/kb-setup/scripts/init-project.py",
        "skills/wiki-vetting/scripts/wiki-vet.py", "skills/wiki-vetting/scripts/calibration.py",
    )

    def _in_upstream(self):
        if not (self.UPSTREAM / "kb-config.example.yaml").is_file():
            self.skipTest("standalone copy: upstream kb-skills root not present")

    def test_env_asset_matches_upstream_example(self):
        self._in_upstream()
        upstream = self.UPSTREAM / ".env.example"
        self.assertTrue(upstream.is_file(), "upstream .env.example missing")
        self.assertEqual((KB_SETUP / "assets" / "env.example").read_text(),
                         upstream.read_text())

    def test_no_config_surface_defaults_to_clef_flash(self):
        # clef-flash:9b accepted 2/10 unsupported claims on the labelled set; a
        # default pointing at it hands every new vault the unsafe model.
        self._in_upstream()
        for rel in self.CONFIG_SURFACES:
            text = (self.UPSTREAM / rel).read_text(encoding="utf-8")
            for pattern in self.UNSAFE_DEFAULT:
                with self.subTest(surface=rel, pattern=pattern):
                    self.assertNotIn(pattern, text)

    def test_questions_and_generated_config_use_the_calibrated_model(self):
        r = run("questions")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("pplx-decider:27b-q4_K_M", json.loads(r.stdout)["decisions"]["model"])


class DecisionDefaultTests(Base):
    def test_generated_config_carries_the_calibrated_default(self):
        self.write_answers({**ANSWERS, "decisions": True})
        self.init()
        config = (self.root / "kb-config.yaml").read_text()
        self.assertIn("${WIKI_VET_MODEL:-pplx-decider:27b-q4_K_M}", config)
        self.assertNotIn("clef-flash", config)


if __name__ == "__main__":
    unittest.main()
