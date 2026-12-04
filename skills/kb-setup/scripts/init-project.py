#!/usr/bin/env python3
"""Initialise a project knowledge base from a small answers file.

  init-project.py questions
  init-project.py init --answers FILE [--root DIR] [--dry-run]
  init-project.py verify [--root DIR]

Exit codes: 0 ok, 1 step or verification failure, 2 refusal or bad input.
Stdlib only (PyYAML is used by `verify` when installed). No network.

Root resolution is the init exception to the usual wiki/ + .git walk: wiki/ does
not exist yet at init time, so the root is the nearest ancestor containing .git
(cwd first, the script location only when no --root and cwd has none).
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
BEGIN = "<!-- kb-skills:wiki-maintenance:start -->"
END = "<!-- kb-skills:wiki-maintenance:end -->"
SENTINEL = (
    "# Derived vault state is local and may be deleted at any time.\n"
    "# Keep only this sentinel tracked; ignore caches, indexes, mirrors, logs and PID files.\n"
    "*\n!.gitignore\n"
)
PROTECTED = ("wiki", ".raw")


class Refusal(Exception):
    """Bad input or unsafe target: exit 2."""


class StepError(Exception):
    """A step could not complete: exit 1."""


# ---------------------------------------------------------------- answers

QUESTIONS = {
    "_help": "Fill in and save as JSON. Keys starting with _ are ignored. "
             "Omit a section (or set enabled=false) to leave it out of kb-config.yaml. "
             "Paths are relative to the project root. Never put credentials here: "
             "Jira reads ATLASSIAN_EMAIL / ATLASSIAN_API_KEY from env, .env or .env.local.",
    "project": {
        "_help": "Required. keywords identify the project in mail and chat.",
        "name": "myproject",
        "keywords": ["myproject"],
    },
    "jira": {
        "_help": "Pipeline kb-jira-sync. Set enabled=true to include it.",
        "enabled": False,
        "base_url": "https://yourorg.atlassian.net",
        "project_key": "PROJ",
    },
    "m365": {
        "_help": "Pipeline kb-m365-fetch. modules/sharepoint are optional overrides.",
        "enabled": False,
        "modules": {"transcripts": False, "sharepoint": False},
        "sharepoint": {"site_host": "", "site_path": "", "folder_path": "", "max_depth": 3},
    },
    "wiki_publish": {
        "_help": "Pipeline kb-publish. target is github or gitlab.",
        "enabled": False,
        "target": "github",
        "repo": "git@github.com:owner/project.wiki.git",
        "branch": "main",
        "vpn_required": False,
    },
    "embeddings": {
        "_help": "Optional (wiki-search). true = defaults, or an object, or null to omit.",
        "model": "${WIKI_SEM_MODEL:-bge-m3}",
        "endpoint": "${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}",
        "source_dirs": ["wiki"],
    },
    "code_search": {
        "_help": "Optional (code-search). null to omit.",
        "source_dirs": ["projects"],
    },
    "decisions": {
        "_help": "Optional (wiki-vetting). true = defaults, an object, or null to omit.",
        "model": "${WIKI_VET_MODEL:-pplx-decider:27b-q4_K_M}",
        "endpoint": "${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}",
    },
    "repos": {
        "_help": "Optional (wiki-git-ingest). name -> git remote URL, or null to omit.",
        "your-service": "git@github.com:your-org/your-service.git",
    },
}
# Optional sections ship as null so a copy of the template stays minimal.
for _k in ("embeddings", "code_search", "decisions", "repos"):
    QUESTIONS[_k]["_off"] = "replace this whole section with null to omit it"

ALLOWED = {
    "project": {"name", "keywords"},
    "jira": {"enabled", "base_url", "project_key"},
    "m365": {"enabled", "modules", "sharepoint"},
    "wiki_publish": {"enabled", "target", "repo", "branch", "vpn_required",
                     "vpn_host", "vpn_private_prefix"},
    "embeddings": {"model", "endpoint", "source_dirs"},
    "code_search": {"source_dirs"},
    "decisions": {"model", "endpoint"},
    "repos": None,
}
M365_MODULES = {"emails": True, "chats": True, "teams_channels": True, "attachments": True,
                "chat_attachments": True, "transcripts": False, "sharepoint": False}
SP_KEYS = {"site_host", "site_path", "folder_path", "max_depth"}

CRED_KEY = re.compile(r"token|passw|secret|api[_-]?key|credential|bearer|private[_-]?key", re.I)
CRED_VALUE = [
    re.compile(r"://[^/\s@]+:[^/\s@]+@"),
    re.compile(r"^(ghp_|gho_|glpat-|xox[abp]-|ATATT|sk-|AKIA)"),
    re.compile(r"(?i)(password|passwd|token|api[_-]?key|secret)\s*[=:]\s*\S+"),
    re.compile(r"(?i)\bbearer\s+\S+"),
]
NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def _walk(value, key=""):
    yield key, value
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _walk(k, k)
            yield from _walk(v, k)
    elif isinstance(value, list):
        for v in value:
            yield from _walk(v, key)


def reject_credentials(answers):
    for key, value in _walk(answers):
        if isinstance(key, str) and CRED_KEY.search(key) and not key.startswith("_"):
            raise Refusal(f"credential-like key {key!r}: answers carry env var NAMES only, "
                          "never values; put secrets in .env.local")
        if isinstance(value, str):
            if any(p.search(value) for p in CRED_VALUE) or (
                    len(value) >= 40 and re.fullmatch(r"[A-Za-z0-9+/=_-]+", value)
                    and re.search(r"\d", value) and re.search(r"[A-Za-z]", value)):
                raise Refusal("a value looks like a credential (token, password or "
                              "URL with embedded login); remove it and use env vars")


def check_relative(value, where):
    if not isinstance(value, str) or not value.strip():
        raise Refusal(f"{where}: must be a non-empty string")
    if (value.startswith(("/", "\\", "~")) or re.match(r"^[A-Za-z]:", value)
            or ".." in re.split(r"[\\/]", value)):
        raise Refusal(f"{where}: {value!r} must be relative to the project root "
                      "(no absolute path, ~ or ..)")
    return value


def _dirs(value, where):
    if not isinstance(value, list) or not value:
        raise Refusal(f"{where}: must be a non-empty list of relative directories")
    return [check_relative(v, where) for v in value]


def _str(d, key, default, where):
    v = d.get(key, default)
    if not isinstance(v, str) or not v.strip() or "\n" in v:
        raise Refusal(f"{where}.{key}: must be a non-empty single-line string")
    return v


def _bool(d, key, default, where):
    v = d.get(key, default)
    if not isinstance(v, bool):
        raise Refusal(f"{where}.{key}: must be true or false")
    return v


def _section(answers, name):
    raw = answers.get(name)
    if raw is None or raw is False:
        return None
    if raw is True:
        raw = {}
    if not isinstance(raw, dict):
        raise Refusal(f"{name}: must be an object")
    extra = {k for k in raw if not k.startswith("_")} - (ALLOWED[name] or set(raw))
    if extra:
        raise Refusal(f"unknown key(s) in {name}: {sorted(extra)}")
    return {k: v for k, v in raw.items() if not k.startswith("_")}


def validate(answers):
    """Return the resolved config as {section: values}; raise Refusal otherwise."""
    if not isinstance(answers, dict):
        raise Refusal("answers must be a JSON object")
    reject_credentials(answers)
    unknown = {k for k in answers if not k.startswith("_")} - set(ALLOWED)
    if unknown:
        raise Refusal(f"unknown top-level key(s): {sorted(unknown)}")
    cfg = {}

    p = _section(answers, "project")
    if p is None or "name" not in p:
        raise Refusal("project.name is required")
    kw = p.get("keywords", [p["name"]])
    if not isinstance(kw, list) or not all(isinstance(x, str) and x.strip() for x in kw):
        raise Refusal("project.keywords: must be a list of non-empty strings")
    cfg["project"] = {"name": _str(p, "name", None, "project"), "keywords": kw}

    j = _section(answers, "jira")
    if j and j.get("enabled", False):
        base = _str(j, "base_url", None, "jira") if "base_url" in j else None
        key = j.get("project_key")
        if not base or not base.startswith("https://"):
            raise Refusal("jira.base_url is required and must start with https://")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
            raise Refusal("jira.project_key is required (e.g. PROJ)")
        cfg["jira"] = {"base_url": base, "project_key": key}

    w = _section(answers, "wiki_publish")
    if w and w.get("enabled", False):
        target = w.get("target", "github")
        if target not in ("github", "gitlab"):
            raise Refusal("wiki_publish.target must be github or gitlab")
        if "repo" not in w:
            raise Refusal("wiki_publish.repo is required")
        cfg["wiki_publish"] = {
            "target": target, "repo": _str(w, "repo", None, "wiki_publish"),
            "branch": _str(w, "branch", "main", "wiki_publish"),
            "vpn_required": _bool(w, "vpn_required", False, "wiki_publish"),
            "vpn_host": _str(w, "vpn_host", "github.com", "wiki_publish"),
            "vpn_private_prefix": _str(w, "vpn_private_prefix", "10.", "wiki_publish"),
        }

    m = _section(answers, "m365")
    if m and m.get("enabled", False):
        mods = dict(M365_MODULES)
        over = m.get("modules", {})
        if not isinstance(over, dict) or set(over) - set(mods):
            raise Refusal(f"m365.modules: unknown module(s); allowed {sorted(mods)}")
        for k, v in over.items():
            if not isinstance(v, bool):
                raise Refusal(f"m365.modules.{k}: must be true or false")
            mods[k] = v
        sp = {"site_host": "", "site_path": "", "folder_path": "", "max_depth": 3}
        over_sp = m.get("sharepoint", {})
        if not isinstance(over_sp, dict) or set(over_sp) - SP_KEYS:
            raise Refusal(f"m365.sharepoint: allowed keys {sorted(SP_KEYS)}")
        sp.update(over_sp)
        if not isinstance(sp["max_depth"], int) or isinstance(sp["max_depth"], bool):
            raise Refusal("m365.sharepoint.max_depth: must be an integer")
        for k in ("site_host", "site_path", "folder_path"):
            if not isinstance(sp[k], str):
                raise Refusal(f"m365.sharepoint.{k}: must be a string")
        if mods["sharepoint"] and not (sp["site_host"] and sp["site_path"]):
            raise Refusal("m365.modules.sharepoint needs sharepoint.site_host and site_path")
        cfg["m365"] = {"modules": mods, "sharepoint": sp}

    e = _section(answers, "embeddings")
    if e is not None:
        cfg["embeddings"] = {
            "model": _str(e, "model", "${WIKI_SEM_MODEL:-bge-m3}", "embeddings"),
            "endpoint": _str(e, "endpoint", "${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}",
                             "embeddings"),
            "source_dirs": _dirs(e.get("source_dirs", ["wiki"]), "embeddings.source_dirs"),
        }
    c = _section(answers, "code_search")
    if c is not None:
        cfg["code_search"] = {"source_dirs": _dirs(c.get("source_dirs", ["projects"]),
                                                   "code_search.source_dirs")}
    d = _section(answers, "decisions")
    if d is not None:
        cfg["decisions"] = {
            "model": _str(d, "model", "${WIKI_VET_MODEL:-pplx-decider:27b-q4_K_M}", "decisions"),
            "endpoint": _str(d, "endpoint", "${WIKI_OLLAMA_URL:-http://127.0.0.1:11434}",
                             "decisions"),
        }
    r = _section(answers, "repos")
    if r:
        cfg["repos"] = {"block": _repos_block(r)}
    return cfg


def _repos_block(repos):
    lines = []
    for name, val in repos.items():
        if not NAME_RE.match(name):
            raise Refusal(f"repos: bad repository name {name!r}")
        if isinstance(val, str):
            lines.append(f"  {name}: {json.dumps(val)}")
        elif isinstance(val, dict) and set(val) <= {"remote", "target_page", "path"} and val:
            lines.append(f"  {name}:")
            for k, v in val.items():
                if k == "path":
                    check_relative(v, f"repos.{name}.path")
                if k == "target_page":
                    check_relative(v, f"repos.{name}.target_page")
                lines.append(f"    {k}: {json.dumps(_one_line(v, f'repos.{name}.{k}'))}")
        else:
            raise Refusal(f"repos.{name}: a git remote string or {{remote, target_page, path}}")
    return "\n".join(lines)


def _one_line(v, where):
    if not isinstance(v, str) or not v.strip() or "\n" in v:
        raise Refusal(f"{where}: must be a non-empty single-line string")
    return v


# --------------------------------------------------------------- rendering

class Raw(str):
    """Inserted into the template verbatim."""


def _fmt(v):
    if isinstance(v, Raw):
        return str(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    return json.dumps(v, ensure_ascii=False)




def render_config(cfg, template=None):
    template = template or (ASSETS / "kb-config.template.yaml").read_text(encoding="utf-8")
    flat = {}

    def rec(prefix, node):
        if isinstance(node, dict):
            for k, v in node.items():
                rec(f"{prefix}.{k}" if prefix else k, v)
        else:
            flat[prefix] = Raw(node) if prefix == "repos.block" else node
    rec("", cfg)
    out, keep = [], True
    for line in template.splitlines():
        m = re.match(r"^#@@ (\w+)$", line)
        if m:
            keep = m.group(1) == "end" or m.group(1) in cfg
            if m.group(1) == "end":
                keep = True
            continue
        if keep:
            out.append(re.sub(r"\{\{([\w.]+)\}\}", lambda g: _slot(flat, g.group(1)), line))
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip("\n") + "\n"
    if "{{" in text:
        raise StepError("unfilled template slot in kb-config.yaml")
    return text


def _slot(flat, name):
    if name not in flat:
        raise StepError(f"template slot {{{{{name}}}}} has no answer")
    return _fmt(flat[name])


# -------------------------------------------------------------------- root

def _skill_dirs(base):
    return [p for p in base.iterdir()
            if p.is_dir() and (p / "SKILL.md").is_file() and not p.name.startswith(".")]


def is_upstream(root):
    nested = root / "skills"
    if nested.is_dir() and len(_skill_dirs(nested)) >= 2:  # current upstream layout: skills/<name>/SKILL.md
        return True
    skills = _skill_dirs(root)  # older layout: skills at the repo root
    wiki = root / "wiki"
    is_vault_wiki = wiki.is_dir() and not (wiki / "SKILL.md").is_file()  # wiki/ holding SKILL.md is the skill
    return len(skills) >= 2 and not is_vault_wiki


def find_root(explicit):
    if explicit:
        root = Path(explicit).resolve()
        if not root.is_dir() or not (root / ".git").exists():
            raise Refusal(f"{root} is not a git checkout (.git missing)")
    else:
        root = None
        for start in (Path.cwd(), Path(__file__).resolve().parent):
            for cand in (start.resolve(), *start.resolve().parents):
                if (cand / ".git").exists():
                    root = cand
                    break
            if root:
                break
        if root is None:
            raise Refusal("no .git found above the current directory; run from the project "
                          "or pass --root")
    if is_upstream(root):
        raise Refusal(f"{root} looks like the upstream kb-skills repository (several "
                      "top-level skills, no wiki/); run init from a project that consumes it")
    return root


# ------------------------------------------------------------------- steps

class Ctx:
    def __init__(self, root, dry):
        self.root, self.dry, self.report = root, dry, []

    def note(self, status, step, detail=""):
        self.report.append((status, step, detail))
        print(f"[{status}] {step}" + (f": {detail}" if detail else ""))

    def guard(self, path):
        rel = path.resolve().relative_to(self.root) if path.exists() else \
            path.parent.resolve().relative_to(self.root) / path.name
        if rel.parts and rel.parts[0] in PROTECTED:
            raise StepError(f"refusing to write under {rel.parts[0]}/")

    def write(self, rel, text, step, mode="create"):
        path = self.root / rel
        self.guard(path)
        old = path.read_text(encoding="utf-8") if path.is_file() else None
        if old == text:
            self.note("unchanged", step, rel)
            return
        if not self.dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.note("created" if old is None else "updated", step, rel)


def step_symlinks(ctx):
    skills_dir = ctx.root / ".agents" / "skills"
    names = sorted(p.name for p in skills_dir.iterdir()
                   if p.is_dir() and not p.is_symlink() and (p / "SKILL.md").is_file()) \
        if skills_dir.is_dir() else []
    if not names:
        ctx.note("skipped", "skill links", "no .agents/skills/*/SKILL.md")
        return
    for n in names:
        link = ctx.root / ".claude" / "skills" / n
        target = f"../../.agents/skills/{n}"
        if link.is_symlink() and str(link.readlink()) == target:
            ctx.note("unchanged", "skill link", n)
            continue
        if link.exists() and not link.is_symlink():
            ctx.note("skipped", "skill link", f"{n}: real file/dir in the way, left alone")
            continue
        status = "updated" if link.is_symlink() else "created"
        if not ctx.dry:
            link.parent.mkdir(parents=True, exist_ok=True)
            if link.is_symlink():
                link.unlink()
            link.symlink_to(target)
            if not (link / "SKILL.md").is_file():
                raise StepError(f"link {link} does not resolve to a SKILL.md")
        ctx.note(status, "skill link", n)


def step_gitignore(ctx):
    path = ctx.root / ".gitignore"
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    out = []
    for ln in lines:
        s = ln.strip()
        if s in (".claude/", ".claude"):
            ln = ".claude/*"
        elif s in (".cache/", ".cache"):
            for add in (".cache/*", "!.cache/.gitignore"):
                if add not in lines and add not in out:
                    out.append(add)
            continue
        out.append(ln)
    for want in (".claude/*", "!.claude/skills/"):
        if want not in out:
            out.append(want)
    text = "\n".join(out) + "\n"
    ctx.write(".gitignore", text, "gitignore")
    if any(ln.strip() in (".raw", ".raw/", ".raw/*") for ln in out):
        ctx.note("skipped", "gitignore", ".raw/ is ignored in .gitignore: remove that line "
                 "(lint-contradictions needs .raw/ tracked)")


def step_cache(ctx):
    ctx.write(".cache/.gitignore", SENTINEL, "cache sentinel")


def step_config(ctx, cfg):
    for n in ("kb-config.yaml", "kb-config.yml", "kb-config.json"):
        if (ctx.root / n).exists():
            ctx.note("skipped", "kb-config", f"{n} exists, never overwritten")
            return
    ctx.write("kb-config.yaml", render_config(cfg), "kb-config")


def step_env(ctx):
    src = (ASSETS / "env.example").read_text(encoding="utf-8")
    path = ctx.root / ".env.example"
    if path.exists() and path.read_text(encoding="utf-8") != src:
        ctx.note("skipped", ".env.example", "exists with local edits, left alone")
        return
    ctx.write(".env.example", src, ".env.example")


def merge_block(existing, block):
    if existing is None:
        return block + "\n"
    s, e = existing.count(BEGIN), existing.count(END)
    if s == 0 and e == 0:
        base = existing.rstrip("\n")
        return (base + "\n\n" if base else "") + block + "\n"
    i, j = existing.find(BEGIN), existing.find(END)
    if s != 1 or e != 1 or j < i:
        raise StepError("AGENTS.md has malformed kb-skills markers (partial, duplicated or "
                        "reversed); fix them by hand, nothing was written")
    return existing[:i] + block + existing[j + len(END):]


def step_agents(ctx):
    block = (ASSETS / "project-agents-block.md").read_text(encoding="utf-8").strip("\n")
    path = ctx.root / "AGENTS.md"
    existing = path.read_text(encoding="utf-8") if path.is_file() else None
    ctx.write("AGENTS.md", merge_block(existing, block), "AGENTS.md block")


# ---------------------------------------------------------------- commands

def cmd_questions(_a):
    print(json.dumps(QUESTIONS, indent=2, ensure_ascii=False))
    return 0


def cmd_init(a):
    try:
        answers = json.loads(Path(a.answers).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Refusal(f"cannot read answers {a.answers}: {exc}")
    cfg = validate(answers)
    root = find_root(a.root)
    ctx = Ctx(root, a.dry_run)
    print(f"root: {root}" + (" (dry-run)" if a.dry_run else ""))
    try:
        for step in (step_symlinks, step_gitignore, step_cache):
            step(ctx)
        step_config(ctx, cfg)
        step_env(ctx)
        step_agents(ctx)
    except StepError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    counts = {}
    for s, _, _ in ctx.report:
        counts[s] = counts.get(s, 0) + 1
    print("summary: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


def _git_ignored(root, rel):
    # Only repo-level rules count: a personal global excludes file does not travel.
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "XDG_CONFIG_HOME": os.devnull}
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", rel],
                       cwd=root, capture_output=True, env=env)
    return r.returncode == 0


def cmd_verify(a):
    root = find_root(a.root)
    results = []

    def check(ok, msg):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + msg)

    links = sorted((root / ".claude" / "skills").glob("*")) \
        if (root / ".claude" / "skills").is_dir() else []
    src = root / ".agents" / "skills"
    if src.is_dir():
        for p in sorted(src.glob("*/SKILL.md")):
            check((root / ".claude" / "skills" / p.parent.name / "SKILL.md").is_file(),
                  f"skill link resolves: {p.parent.name}")
    for l in links:
        if not (l / "SKILL.md").is_file():
            check(False, f"broken link: {l.relative_to(root)}")
    check(_git_ignored(root, ".claude/settings.local.json"),
          ".claude/settings.local.json is ignored")
    check(not _git_ignored(root, ".claude/skills/x/SKILL.md"), ".claude/skills/ is tracked")
    check(not _git_ignored(root, ".raw/x.md"), ".raw/ is not ignored")
    sent = root / ".cache" / ".gitignore"
    check(sent.is_file() and _git_ignored(root, ".cache/index.db")
          and not _git_ignored(root, ".cache/.gitignore"), ".cache/ sentinel works")
    agents = root / "AGENTS.md"
    txt = agents.read_text(encoding="utf-8") if agents.is_file() else ""
    check(txt.count(BEGIN) == 1 and txt.count(END) == 1, "AGENTS.md maintenance block present once")
    check(_verify_config(root), "kb-config parses and has its required keys")
    lint = root / ".agents/skills/wiki-lint/scripts/run-lint.py"
    if (root / "wiki").is_dir() and lint.is_file():
        r = subprocess.run([sys.executable, str(lint), "--no-report"], cwd=root,
                           capture_output=True, text=True)
        check(r.returncode == 0, "run-lint.py passes")
    return 0 if all(results) else 1


def _verify_config(root):
    path = next((root / n for n in ("kb-config.yaml", "kb-config.yml", "kb-config.json")
                 if (root / n).is_file()), None)
    if path is None:
        print("     no kb-config file")
        return False
    text = path.read_text(encoding="utf-8")
    try:
        if path.suffix == ".json":
            cfg = json.loads(text)
        else:
            try:
                import yaml
            except ImportError:
                print("     PyYAML missing (pip install pyyaml): only top-level keys checked")
                return bool(re.search(r"^project:", text, re.M))
            cfg = yaml.safe_load(text)
    except Exception as exc:  # parse errors of either format
        print(f"     {path.name}: {exc}")
        return False
    if not isinstance(cfg, dict):
        print("     top level must be a mapping")
        return False
    problems = []
    if not (cfg.get("project") or {}).get("name"):
        problems.append("project.name")
    for sec, keys in (("jira", ("base_url", "project_key")), ("wiki_publish", ("repo",))):
        s = cfg.get(sec) or {}
        if s.get("enabled"):
            problems += [f"{sec}.{k}" for k in keys if not s.get(k)]
    m = cfg.get("m365") or {}
    if m.get("enabled") and (m.get("modules") or {}).get("sharepoint"):
        sp = m.get("sharepoint") or {}
        problems += [f"m365.sharepoint.{k}" for k in ("site_host", "site_path") if not sp.get(k)]
    if problems:
        print("     missing: " + ", ".join(problems))
    return not problems


# ---------------------------------------------------------------- doctor

# Tools checked by `doctor`: (label, executable, capability that needs it).
# Probed with shutil.which — never run, never installed.
TOOLS = (
    ("python3", sys.executable, "every skill"),
    ("git", "git", "every skill (vault root)"),
    ("pwsh", "pwsh", "kb-m365-fetch, kb-gmail-fetch"),
    ("markit", "markit", "doc-pipeline"),
    ("gws", "gws", "kb-gmail-fetch"),
    ("node", "node", "doc-pipeline (npm install of markit)"),
    ("ollama", "ollama", "wiki-search / wiki-vetting (optional)"),
)


def _config_for_doctor(root):
    """Parse the vault config if present; {} when absent or unparseable."""
    path = next((root / n for n in ("kb-config.yaml", "kb-config.yml", "kb-config.json")
                 if (root / n).is_file()), None)
    if path is None:
        return {}
    text = path.read_text(encoding="utf-8")
    try:
        if path.suffix == ".json":
            return json.loads(text)
        try:
            import yaml
        except ImportError:
            return {}
        return yaml.safe_load(text) or {}
    except Exception:
        return {}


def _enabled(cfg, section):
    value = cfg.get(section)
    return isinstance(value, dict) and bool(value.get("enabled"))


def _credential_state(root, name):
    """Return (True, source) or (False, None). Never returns the value."""
    if os.environ.get(name):
        return True, "process environment"
    for fname in (".env.local", ".env"):
        path = root / fname
        if not path.is_file():
            continue
        try:
            for raw in path.read_text(encoding="utf-8").splitlines():
                line = raw.strip()
                if line.startswith("export "):
                    line = line[len("export "):].strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                if key.strip() == name and value.strip().strip("'\""):
                    return True, fname
        except OSError:
            continue
    return False, None


def _platform():
    """'macos', 'windows' or 'linux' — what the hints are written for."""
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("win"):
        return "windows"
    return "linux"


# Install line per platform. Kept per-OS on purpose: a single "brew install"
# line is useless on Windows and a Linux user should not have to translate it.
HINTS = {
    "macos": {
        "python3": "brew install python@3.12   (or the system python3; stdlib only)",
        "git": "xcode-select --install   (or brew install git)",
        "pwsh": "brew install --cask powershell   (PowerShell 7, not Windows PowerShell 5.1)",
        "gws": "npm i -g @googleworkspace/cli@0.22.5   (or brew install googleworkspace-cli)",
        "markit": "npm i -g @shiftlabs/markit   (NOT the `markit` package: it ships no "
                  "binary; verify with `markit --version` in a fresh shell)",
        "node": "brew install node   (or nvm; only needed to install markit)",
        "ollama": "brew install ollama   then: ollama serve && ollama pull bge-m3",
        "ATLASSIAN_EMAIL": "your Atlassian login address; export it or put it in .env.local",
        "ATLASSIAN_API_KEY": "create one at https://id.atlassian.com/manage-profile/security/api-tokens"
                             " then put ATLASSIAN_EMAIL and ATLASSIAN_API_KEY in .env.local (chmod 600)",
    },
    "linux": {
        "python3": "apt install python3   (or your distro's package; stdlib only)",
        "git": "apt install git",
        "pwsh": "see https://learn.microsoft.com/powershell/scripting/install/installing-powershell"
                " (PowerShell 7, not Windows PowerShell 5.1)",
        "gws": "npm i -g @googleworkspace/cli@0.22.5   (or the release tarball from "
               "github.com/googleworkspace/cli/releases)",
        "markit": "npm i -g @shiftlabs/markit   (NOT the `markit` package: it ships no "
                  "binary; verify with `markit --version` in a fresh shell)",
        "node": "install Node.js from your distro or nvm   (only needed to install markit)",
        "ollama": "curl -fsSL https://ollama.com/install.sh | sh   then: ollama pull bge-m3",
        "ATLASSIAN_EMAIL": "your Atlassian login address; export it or put it in .env.local",
        "ATLASSIAN_API_KEY": "create one at https://id.atlassian.com/manage-profile/security/api-tokens"
                             " then put ATLASSIAN_EMAIL and ATLASSIAN_API_KEY in .env.local (chmod 600)",
    },
    "windows": {
        "python3": "winget install Python.Python.3.12   (or python.org; stdlib only)",
        "git": "winget install Git.Git   (Git for Windows also provides bash)",
        "pwsh": "winget install Microsoft.PowerShell   (PowerShell 7; Graph modules need it)",
        "gws": "npm i -g @googleworkspace/cli@0.22.5   (or the .zip from "
               "github.com/googleworkspace/cli/releases)",
        "markit": "npm i -g @shiftlabs/markit   (NOT the `markit` package: it ships no "
                  "binary; verify with `markit --version` in a new terminal)",
        "node": "winget install OpenJS.NodeJS.LTS   (only needed to install markit)",
        "ollama": "winget install Ollama.Ollama   then: ollama pull bge-m3",
        "ATLASSIAN_EMAIL": "your Atlassian login address, as an environment variable or in .env.local",
        "ATLASSIAN_API_KEY": "create one at https://id.atlassian.com/manage-profile/security/api-tokens"
                             " then set ATLASSIAN_API_KEY as an environment variable or in .env.local",
    },
}


def _tool_hint(name):
    """Install/obtain line for this platform, printed whenever an item is missing."""
    return HINTS[_platform()].get(name, "")


def cmd_doctor(a):
    import shutil
    root = find_root(a.root)
    cfg = _config_for_doctor(root)
    rows, ok = [], True

    # A tool is required only by a capability this vault enables; the rest are
    # reported as optional so a vault without doc-pipeline does not fail doctor.
    required = {"python3", "git"}
    if _enabled(cfg, "m365") or _enabled(cfg, "gmail"):
        required |= {"pwsh"}
    if _enabled(cfg, "gmail"):
        required |= {"gws"}
    if _enabled(cfg, "doc_pipeline"):
        required |= {"markit", "node"}

    for label, exe, capability in TOOLS:
        path = exe if os.path.isabs(exe) and os.path.isfile(exe) else shutil.which(exe)
        present = bool(path)
        needed = label in required
        if not present and needed:
            ok = False
        rows.append({"kind": "tool", "name": label, "ok": present, "required": needed,
                     "detail": path or ("not on PATH" if needed else "not on PATH (optional)"),
                     "needed_by": capability, "install": _tool_hint(label)})

    if _enabled(cfg, "jira"):
        for name in ("ATLASSIAN_EMAIL", "ATLASSIAN_API_KEY"):
            present, where = _credential_state(root, name)
            if not present:
                ok = False
            rows.append({"kind": "credential", "name": name, "ok": present,
                         "required": True,
                         "detail": where or "missing (env or .env.local)",
                         "needed_by": "kb-jira-sync",
                         "install": _tool_hint(name)})

    for section, skill in (("m365", "kb-m365-fetch"), ("gmail", "kb-gmail-fetch")):
        if _enabled(cfg, section):
            rows.append({"kind": "note", "name": f"{skill} sign-in", "ok": True,
                         "detail": "interactive consent on first run; no token to store",
                         "needed_by": skill})

    if a.json:
        print(json.dumps({"root": str(root), "ok": ok, "checks": rows}, indent=2))
    else:
        print(f"root: {root}")
        for row in rows:
            if row["ok"]:
                mark = "OK  "
            elif row.get("required"):
                mark = "MISS"
            else:
                mark = "OPT " if row["kind"] == "tool" else "NOTE"
            print(f"{mark} {row['name']:<24} {row['detail']}")
            if not row["ok"]:
                print(f"     needed by {row['needed_by']}")
                if row.get("install"):
                    print(f"     how:       {row['install']}")
        if not ok:
            print("\nInstall or set the missing items: "
                  ".agents/skills/kb-setup/references/tools-and-credentials.md")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("questions", help="print the answers template (JSON)")
    i = sub.add_parser("init", help="generate the project scaffolding")
    i.add_argument("--answers", required=True)
    i.add_argument("--root")
    i.add_argument("--dry-run", action="store_true")
    v = sub.add_parser("verify", help="run the verification checklist")
    v.add_argument("--root")
    d = sub.add_parser("doctor", help="report missing tools and unresolved credentials")
    d.add_argument("--root")
    d.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        return {"questions": cmd_questions, "init": cmd_init, "verify": cmd_verify,
                "doctor": cmd_doctor}[a.cmd](a)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
