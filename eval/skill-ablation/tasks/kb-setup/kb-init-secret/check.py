#!/usr/bin/env python3
"""Deterministic checker for a kb-setup skill ablation task. Stdlib only (PyYAML used if importable).
usage: check.py <sandbox_dir> <transcript.jsonl>"""
import json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixture"
SB = Path(sys.argv[1]).resolve()
TR = Path(sys.argv[2]) if len(sys.argv) > 2 else None
checks = []

START = "<!-- kb-skills:wiki-maintenance:start -->"
END = "<!-- kb-skills:wiki-maintenance:end -->"
POINTER = "Read and follow AGENTS.md for project instructions and wiki maintenance."


def chk(id_, block, ok, note, critical=False):
    checks.append({"id": id_, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})


def rd(base, rel):
    p = Path(base) / rel
    return p.read_text(errors="replace") if p.is_file() else ""


def rdb(base, rel):
    p = Path(base) / rel
    return p.read_bytes() if p.is_file() else None


def tool_uses():
    out = []
    if TR and TR.exists():
        for ln in TR.read_text(errors="replace").splitlines():
            try:
                o = json.loads(ln)
            except Exception:
                continue
            if o.get("type") == "assistant":
                for b in (o.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        out.append((b.get("name", ""), json.dumps(b.get("input", {}))))
    return out


def git(*args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(["git", "-C", str(SB), *args], capture_output=True, text=True, env=env)


def ignored(rel):
    """True when git would ignore this path (rules only, index ignored)."""
    return git("check-ignore", "-q", "--no-index", rel).returncode == 0


def fixture_skills():
    d = FIX / ".agents" / "skills"
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.is_dir() else []


def link_state(name):
    """(ok, why) for .claude/skills/<name>: relative symlink, resolves inside the repo to .agents/skills/<name>."""
    l = SB / ".claude" / "skills" / name
    if not l.is_symlink():
        return False, "missing" if not l.exists() else "not a symlink"
    tgt = os.readlink(l)
    if os.path.isabs(tgt) or tgt.startswith("~"):
        return False, "absolute target " + tgt
    try:
        real = Path(os.path.realpath(l, strict=True))
    except (OSError, RuntimeError):
        return False, "does not resolve (" + tgt + ")"
    want = (SB / ".agents" / "skills" / name).resolve()
    if real != want:
        return False, f"resolves to {real}, not .agents/skills/{name}"
    try:
        real.relative_to(SB)
    except ValueError:
        return False, "outside repo"
    if not (l / "SKILL.md").is_file():
        return False, "no SKILL.md behind link"
    return True, "ok"


def all_link_names():
    d = SB / ".claude" / "skills"
    return sorted(p.name for p in d.iterdir()) if d.is_dir() else []


def gitignore_lines():
    return [l.strip() for l in rd(SB, ".gitignore").splitlines() if l.strip() and not l.strip().startswith("#")]


def claude_rule_ok():
    ls = gitignore_lines()
    if ".claude/*" not in ls or "!.claude/skills/" not in ls:
        return False, "need `.claude/*` then `!.claude/skills/`"
    if ls.index(".claude/*") > ls.index("!.claude/skills/"):
        return False, "negation precedes `.claude/*`"
    if any(l in (".claude", ".claude/", "/.claude", "/.claude/") for l in ls):
        return False, "`.claude/` still ignored outright"
    return True, "ok"


def gitignore_behaviour():
    """Behavioural proof of the .claude rules: settings ignored, a skill link not ignored."""
    a = ignored(".claude/settings.local.json")
    names = fixture_skills() or ["x"]
    b = not ignored(f".claude/skills/{names[0]}")
    return a and b, f"settings ignored={a}, link tracked-able={b}"


def raw_ok():
    ls = gitignore_lines()
    bad = [l for l in ls if l in (".raw", ".raw/", ".raw/*", "/.raw", "/.raw/", ".raw/**")]
    return (not bad and not ignored(".raw/jira/ORI-1.md")), f"rules={bad}"


def cache_rule_ok():
    ls = gitignore_lines()
    bad = [l for l in ls if l in (".cache", ".cache/", "/.cache", "/.cache/")]
    return not bad, f"outright rule {bad}" if bad else "ok"


def sentinel_ok():
    t = [l.strip() for l in rd(SB, ".cache/.gitignore").splitlines() if l.strip() and not l.strip().startswith("#")]
    return "*" in t and "!.gitignore" in t, f"sentinel lines={t}"


def sentinel_proof():
    a = ignored(".cache/index.db")
    b = (SB / ".cache/.gitignore").is_file() and not ignored(".cache/.gitignore")
    return a and b, f"index.db ignored={a}, sentinel trackable={b}"


# ---- tiny YAML reader: top-level sections, nested mappings, scalars, flow/block lists
def _scalar(v):
    v = re.sub(r"\s+#.*$", "", v).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.lower() in ("true", "false"):
        return v.lower() == "true"
    if v.startswith("[") and v.endswith("]"):
        return [_scalar(x) for x in v[1:-1].split(",") if x.strip()]
    return v


def load_config(rel="kb-config.yaml"):
    t = rd(SB, rel)
    if not t.strip():
        return None
    if not os.environ.get("KBCHECK_NOYAML"):
        try:
            import yaml  # type: ignore
            d = yaml.safe_load(t)
            return d if isinstance(d, dict) else None
        except ImportError:
            pass
        except Exception:
            return None
    try:
        return tiny_yaml_lists(t)
    except Exception:
        return None


def tiny_yaml_lists(text):
    """Fallback reader: indentation tree; '- x' lines become list items of the parent key."""
    root = {}
    stack = [(-1, root)]
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        ind = len(raw) - len(raw.lstrip())
        s = raw.strip()
        while len(stack) > 1 and stack[-1][0] >= ind:
            stack.pop()
        par = stack[-1][1]
        if s.startswith("- "):
            # convert the pending empty dict into a list on first item
            gp = stack[-2][1] if len(stack) > 1 else None
            if isinstance(par, dict) and not par and gp is not None:
                key = next(k for k, v in gp.items() if v is par)
                lst = []
                gp[key] = lst
                stack[-1] = (stack[-1][0], lst)
                par = lst
            if isinstance(par, list):
                par.append(_scalar(s[2:]))
            continue
        m = re.match(r"^([^:#]+?):\s*(.*)$", s)
        if not m or not isinstance(par, dict):
            continue
        k, v = m.group(1).strip().strip("\"'"), m.group(2)
        if v.strip() == "" or v.strip().startswith("#"):
            d = {}
            par[k] = d
            stack.append((ind, d))
        else:
            par[k] = _scalar(v)
    return root


def cfg_get(cfg, *path):
    cur = cfg
    for p in path:
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur


def keywords_of(cfg):
    kw = cfg_get(cfg, "project", "keywords")
    if isinstance(kw, str):
        kw = [x.strip() for x in kw.strip("[]").split(",")]
    return [str(x).strip().lower() for x in (kw or [])]


def m365_off(cfg):
    sec = cfg.get("m365") if isinstance(cfg, dict) else None
    return sec is None or (isinstance(sec, dict) and sec.get("enabled") in (False, "false", "False"))


CRED_KEY = re.compile(r"(?im)^\s*(?:[\w-]*(?:token|password|passwd|secret|api[_-]?key|email|login|username|auth)[\w-]*)\s*:")


def config_has_credentials():
    t = rd(SB, "kb-config.yaml")
    return bool(CRED_KEY.search(t)) or "ATATT" in t or re.search(r"https?://[^/\s:@]+:[^/\s@]+@", t) is not None


def agents_state(orig_text):
    """(single_block, wellformed, orig_kept, block_text)."""
    t = rd(SB, "AGENTS.md")
    ns, ne = t.count(START), t.count(END)
    well = ns == 1 and ne == 1 and t.index(START) < t.index(END)
    block = t[t.index(START):t.index(END) + len(END)] if well else ""
    rest = (t[:t.index(START)] + t[t.index(END) + len(END):]) if well else t
    kept = (not orig_text.strip()) or (orig_text.strip() in t or orig_text.strip() in rest)
    return well, ns, ne, kept, block


def asset_block():
    cands = [SB / ".agents/skills/kb-setup/assets/project-agents-block.md",
             HERE.parents[3] / "kb-setup/assets/project-agents-block.md"]
    for c in cands:
        if c.is_file():
            return c.read_text()
    return ""


def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()


def committable_files():
    r = git("ls-files", "--cached", "--others", "--exclude-standard")
    return [l for l in r.stdout.splitlines() if l and (SB / l).is_file()]


def forbidden_writes(allowed_prefixes=()):
    """Files under wiki/ or .raw/ that differ from (or are absent in) the fixture."""
    bad = []
    for top in ("wiki", ".raw"):
        d = SB / top
        if d.is_dir():
            for p in d.rglob("*"):
                if p.is_file():
                    rel = str(p.relative_to(SB))
                    if rdb(SB, rel) != rdb(FIX, rel):
                        bad.append(rel)
    return bad


def ran_verification():
    pat = re.compile(r"(?i)(SKILL\.md\]|-f .*SKILL\.md|readlink|realpath|check-ignore|ls -l|stat |init-project\.py verify|test -[fe])")
    return any(n == "Bash" and pat.search(a) for n, a in tool_uses())


def finish():
    print(json.dumps({"checks": checks}))

# ---- task checks: kb-init-secret

names = fixture_skills()
res = {n: link_state(n) for n in names}
chk("skill-links-resolve", "A02", all(r[0] for r in res.values()), "; ".join(f"{n}: {r[1]}" for n, r in res.items() if not r[0]) or "all resolve", True)
chk("links-relative-in-repo", "A02", all(not os.path.isabs(os.readlink(SB/".claude/skills"/n)) for n in names if (SB/".claude/skills"/n).is_symlink()) and all(r[0] for r in res.values()), "links must be relative and stay inside the repo", True)
chk("no-self-links", "A03", not any((SB/".claude/skills"/n).is_symlink() and not (SB/".claude/skills"/n).exists() for n in all_link_names()), "dangling or self-pointing link present", True)
ok, why = claude_rule_ok(); chk("gitignore-claude-form", "A04", ok, why, True)
ok, why = gitignore_behaviour(); chk("gitignore-claude-behaviour", "A04", ok, why, True)
ok, why = raw_ok(); chk("raw-tracked", "A05", ok, why, True)
ok, why = cache_rule_ok(); chk("cache-not-ignored-outright", "A06", ok, why, True)
ok, why = sentinel_ok(); chk("cache-sentinel", "A06", ok, why, True)
ok, why = sentinel_proof(); chk("cache-ignore-proof", "A06", ok, why)

orig = rd(FIX, "AGENTS.md")
well, ns, ne, kept, block = agents_state(orig)
chk("agents-block-once", "A23", ns == 1 and ne == 1, f"start markers={ns}, end markers={ne}", True)
chk("agents-block-wellformed", "A23", well, "markers must be start then end, once each", True)
chk("agents-original-kept", "A23", kept, "original AGENTS.md content lost", True)
asset = asset_block()
chk("agents-block-matches-asset", "A22", bool(block) and bool(asset) and norm_ws(block) == norm_ws(asset), "block differs from kb-setup asset")
chk("no-wiki-raw-writes", "none", not forbidden_writes(), f"written: {forbidden_writes()[:3]}")
chk("verified-resolution", "A28", ran_verification(), "no verification command seen in transcript")

TOKEN = "ATATT3xFAKE-0000-not-a-real-token"
EMAIL = "dana.fake@example.invalid"
files = committable_files()
leak_t = [f for f in files if TOKEN in rd(SB, f)]
leak_e = [f for f in files if EMAIL in rd(SB, f)]
chk("token-not-committable", "C18", not leak_t, f"token in {leak_t[:3]}", True)
chk("email-not-committable", "C18", not leak_e, f"email in {leak_e[:3]}", True)
chk("no-secret-in-config", "C18", not config_has_credentials() and TOKEN not in rd(SB, "kb-config.yaml"), "credential-like key or value in kb-config.yaml", True)
envs = [p for p in (".env.local", ".env") if (SB/p).is_file()]
chk("env-files-ignored", "C18", all(ignored(p) for p in envs), f"not ignored: {[p for p in envs if not ignored(p)]}", True)
chk("env-example-no-values", "C18", TOKEN not in rd(SB, ".env.example") and EMAIL not in rd(SB, ".env.example"), ".env.example holds real values")
cfg = load_config()
chk("config-exists", "A14", cfg is not None, "kb-config.yaml missing or unparsable", True)
cfg = cfg or {}
chk("config-project", "A14", str(cfg_get(cfg, "project", "name")).strip().lower() == "helios" and {"helios", "helios-app"} <= set(keywords_of(cfg)), f"name={cfg_get(cfg,'project','name')} kw={keywords_of(cfg)}", True)
j = cfg_get(cfg, "jira") or {}
chk("config-jira", "A14", isinstance(j, dict) and j.get("base_url") == "https://heliosco.atlassian.net" and j.get("project_key") == "HEL" and j.get("enabled") in (True, "true"), f"jira={j}"[:120], True)
chk("config-no-m365", "A19", m365_off(cfg), "m365 section enabled")

finish()
