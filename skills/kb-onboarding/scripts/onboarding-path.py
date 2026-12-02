#!/usr/bin/env python3
"""onboarding-path.py — a role's onboarding reading path from consolidated wiki pages.

Subcommands:
  roles                          configured roles (JSON)
  path ROLE [--json|--markdown]  steps in prerequisite order plus gaps (JSON by
                                 default; --markdown prints a complete draft
                                 page, frontmatter included)
  check [ROLE]                   freshness gate for wiki/onboarding/<ROLE>.md
                                 (every page under wiki/onboarding/ when omitted)

Exit codes: 0 ok / fresh, 1 stale (check only), 2 error (vault, config, usage).
The script never writes files; everything goes to stdout.

Contract
- Roles: kb-config.yaml `onboarding.roles.<role>` with `paths` (wiki-relative
  folders or pages, which must exist) and/or `tags`. A page is in scope when it
  lies under any listed path or carries any listed tag (case-insensitive,
  leading '#' ignored). No built-in roles: a missing section, role or path
  stops with an error naming the key.
- Never in scope: navigation pages (index, hot, log, overview, dashboard,
  goals, _index), wiki/onboarding/, _templates/, .reciclaje/, and person
  entities (`entity_kind: person`). Nothing outside wiki/ is read as a page, so
  .raw/ and the provisional ledger in .cache/knowledge-flow/ are never cited.
- Eligibility: `verification: supported` and `maturity` developing, mature or
  evergreen. Eligible in-scope pages are steps; the others are gaps with their
  reasons. In-scope wikilinks to pages that do not exist are gaps as well.
- Links: [[Name]], [[Name|alias]] and [[Name#heading]] resolve case-sensitively
  by filename stem, by wiki-relative path without .md, or by vault-relative
  path (wiki/...), like wiki-lint. When two pages share a stem, the smaller
  wiki-relative path wins. Links to .raw/ and to attachments (png, pdf, ...)
  are not page links.
- Order: a step comes after the in-scope steps it links to (frontmatter links
  included). Tie rule: among steps whose prerequisites are all placed, the
  smallest wiki-relative path (code-point order) goes first. Cycle rule: when
  every remaining step still waits on another, the cycle is broken from inside
  itself: among the remaining steps whose unplaced prerequisites all belong to
  the same cycle (a sink strongly connected component), the smallest path goes
  next. It is marked `cycle: true` and its unplaced prerequisites are listed in
  `deferred` (`after` lists the prerequisites already placed). A step that only
  waits on a cycle is never hoisted before it.
- Draft (--markdown): a complete page, not just a body. Its frontmatter
  carries an existing vault type (`meta`, else `overview`, else the most
  common type in the vault), today's UTC date as `created` and `updated`,
  `maturity: developing`, `verification: unreviewed`, and the `onboarding`
  and role tags; the body lists the steps and the gaps.
- Freshness (check): every wikilink in the path page is a citation. Exit 1 when
  one does not resolve to an existing page, resolves to a page that is not
  eligible, or resolves to a page whose `updated` is later than the path
  page's `updated` (a bare YYYY-MM-DD counts as the end of that day, UTC).

Vault root: walk up from cwd, then from this file, for wiki/ AND .git, rejecting
a wiki/ that holds SKILL.md (a skill directory, not a vault). Stdlib only; PyYAML
is needed only to read kb-config.yaml. Values support ${VAR} / ${VAR:-default}.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ELIGIBLE_MATURITY = ("developing", "mature", "evergreen")
MATURITY_VALUES = {"seed", *ELIGIBLE_MATURITY}
VERIFICATION_VALUES = {"unreviewed", "supported", "disputed"}
NAV_STEMS = {"hot", "index", "log", "_index", "overview", "dashboard", "goals"}
SKIP_TOP_DIRS = {"_templates", ".reciclaje"}
ONBOARDING_DIR = "onboarding"
ATTACHMENT_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".bmp", ".pdf", ".mp3",
    ".mp4", ".mov", ".wav", ".webm", ".csv", ".xlsx", ".docx", ".pptx",
    ".canvas", ".base", ".excalidraw",
}
WIKILINK_RE = re.compile(r"\[\[([^\]\|#]*)(?:#[^\]\|]*)?(?:\|[^\]]*)?\]\]")
ROLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def die(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


# -- vault root, env and config (inlined from wiki-search: no shared imports) --

def find_vault_root() -> Path:
    """Walk up for the vault root: wiki/ AND .git, and wiki/ is not a skill."""
    for base in (Path.cwd(), Path(__file__).resolve()):
        for parent in [base] + list(base.parents):
            if (
                (parent / "wiki").is_dir()
                and (parent / ".git").exists()
                and not (parent / "wiki" / "SKILL.md").exists()
            ):
                return parent
    die("vault root not found — run inside a project with wiki/ and .git")


def load_env_files(root: Path) -> None:
    """Fill os.environ from <root>/.env then <root>/.env.local (later file wins;
    keys set in the process environment always win over both)."""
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
    """Expand ${VAR} / ${VAR:-default} recursively in config values."""
    if isinstance(value, str):
        return MACRO_RE.sub(
            lambda m: os.environ.get(m.group(1)) or (m.group(2) or ""), value
        )
    if isinstance(value, list):
        return [expand_macros(item) for item in value]
    if isinstance(value, dict):
        return {key: expand_macros(item) for key, item in value.items()}
    return value


def config_path(root: Path) -> Path | None:
    candidates = [root / "kb-config.yaml", root / "kb-config.yml", root / "kb-config.json"]
    return next((p for p in candidates if p.is_file()), None)


def load_config_section(root: Path, section: str) -> dict:
    """Read one optional section of kb-config.{yaml,yml,json} at the vault root.
    Missing file or section -> {}. ${VAR} macros expand from the environment."""
    path = config_path(root)
    if path is None:
        return {}
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        try:
            cfg = json.loads(text)
        except json.JSONDecodeError as e:
            die(f"{path} is not valid JSON: {e}")
    else:
        try:
            import yaml
        except ImportError:
            die(
                f"{path} needs PyYAML, which is not installed.\n"
                "Run: uv add pyyaml   (or: python3 -m pip install pyyaml)"
            )
        try:
            cfg = yaml.safe_load(text)
        except Exception as e:
            die(f"{path} is not valid YAML: {e}")
    if not isinstance(cfg, dict):
        die(f"{path} must contain a mapping at the top level")
    sec = cfg.get(section) or {}
    if not isinstance(sec, dict):
        die(f"{path}: '{section}' must be a mapping")
    return {k: expand_macros(v) for k, v in sec.items()}


# -- roles ---------------------------------------------------------------------

def str_list(value, key: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        die(f"kb-config key `{key}` must be a list of non-empty strings")
    return [v.strip() for v in value]


def load_roles(root: Path) -> dict[str, dict]:
    if config_path(root) is None:
        die("no kb-config.yaml at the vault root; kb-onboarding reads key "
            "`onboarding.roles.<role>` (paths and/or tags)")
    section = load_config_section(root, "onboarding")
    if not section:
        die("kb-config key `onboarding` is missing (expected onboarding.roles.<role> "
            "with paths and/or tags)")
    roles = section.get("roles")
    if not isinstance(roles, dict) or not roles:
        die("kb-config key `onboarding.roles` is missing or empty")
    parsed: dict[str, dict] = {}
    for name in sorted(roles, key=str):
        key = f"onboarding.roles.{name}"
        if not isinstance(name, str) or not ROLE_RE.match(name):
            die(f"kb-config key `{key}`: role names use letters, digits, '-' and '_'")
        spec = roles[name]
        if not isinstance(spec, dict):
            die(f"kb-config key `{key}` must be a mapping with paths and/or tags")
        paths = str_list(spec.get("paths"), f"{key}.paths")
        tags = str_list(spec.get("tags"), f"{key}.tags")
        if not paths and not tags:
            die(f"kb-config key `{key}` needs paths and/or tags")
        for p in paths:
            if os.path.isabs(p) or p.startswith("~") or ".." in Path(p).parts:
                die(f"kb-config key `{key}.paths` must be relative to wiki/, got: {p}")
        parsed[name] = {"paths": paths, "tags": tags}
    return parsed


def role_spec(root: Path, roles: dict[str, dict], role: str) -> dict:
    if role not in roles:
        die(f"kb-config key `onboarding.roles.{role}` is missing "
            f"(configured roles: {', '.join(roles)})")
    spec = roles[role]
    wiki = root / "wiki"
    for p in spec["paths"]:
        target = wiki / p.rstrip("/")
        if not (target.is_dir() or target.is_file() or target.with_name(target.name + ".md").is_file()):
            die(f"kb-config key `onboarding.roles.{role}.paths`: '{p}' not found under wiki/")
    return spec


# -- pages ---------------------------------------------------------------------

def parse_frontmatter(content: str) -> dict[str, str | list[str]]:
    """Parse flat YAML frontmatter into scalar strings and block lists."""
    fm: dict[str, str | list[str]] = {}
    if not content.startswith("---"):
        return fm
    current_key: str | None = None
    for line in content.split("\n")[1:]:
        if line.strip() == "---":
            break
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[:1] in (" ", "\t"):
            stripped = line.strip()
            if current_key is not None and stripped.startswith("-"):
                item = stripped[1:].strip().strip("'\"")
                if item:
                    existing = fm.get(current_key)
                    if isinstance(existing, list):
                        existing.append(item)
                    else:
                        fm[current_key] = [item]
            continue
        if ":" in line and not line.startswith("-"):
            key, _, raw_val = line.partition(":")
            key = key.strip()
            val = raw_val.strip()
            if val and " #" in val and not (val[:1] in ("'", '"') and val[-1:] == val[:1]):
                val = val.split(" #", 1)[0].strip()
            current_key = key
            if not val:
                fm[key] = ""
            elif val.startswith("[") and val.endswith("]"):
                inner = val[1:-1].strip()
                fm[key] = [
                    part.strip().strip("'\"")
                    for part in inner.split(",")
                    if part.strip().strip("'\"")
                ] if inner else []
            else:
                fm[key] = val.strip("'\"")
    return fm


def scalar(fm: dict, key: str) -> str:
    val = fm.get(key)
    return val.strip() if isinstance(val, str) else ""


def link_targets(content: str) -> list[str]:
    """Wikilink targets with alias and heading stripped; .raw/ and attachments
    dropped. Self-links ([[#heading]]) yield nothing."""
    out = []
    for m in WIKILINK_RE.finditer(content):
        target = m.group(1).strip()
        if target.endswith(".md"):
            target = target[:-3]
        if not target or target.startswith(".raw/"):
            continue
        if Path(target).suffix.lower() in ATTACHMENT_SUFFIXES:
            continue
        out.append(target)
    return out


class Vault:
    def __init__(self, root: Path):
        self.root = root
        self.wiki = root / "wiki"
        self.pages: dict[str, dict] = {}
        self.index: dict[str, str] = {}
        for md in sorted(self.wiki.rglob("*.md"), key=lambda p: p.relative_to(self.wiki).as_posix()):
            rel = md.relative_to(self.wiki).as_posix()
            if rel.split("/", 1)[0] in SKIP_TOP_DIRS or not md.is_file():
                continue
            text = md.read_text(encoding="utf-8", errors="replace")
            fm = parse_frontmatter(text)
            self.pages[rel] = {"fm": fm, "links": link_targets(text)}
            no_ext = rel[:-3]
            for key in (Path(rel).stem, no_ext, f"wiki/{no_ext}"):
                self.index.setdefault(key, rel)

    def resolve(self, target: str) -> str | None:
        return self.index.get(target)

    def link_for(self, rel: str) -> str:
        stem = Path(rel).stem
        return stem if self.index.get(stem) == rel else rel[:-3]


def ineligibility(fm: dict) -> list[str]:
    reasons = []
    maturity = scalar(fm, "maturity")
    verification = scalar(fm, "verification")
    if not maturity:
        reasons.append("maturity missing")
    elif maturity not in MATURITY_VALUES:
        reasons.append(f"maturity '{maturity}' invalid")
    elif maturity not in ELIGIBLE_MATURITY:
        reasons.append(maturity)
    if not verification:
        reasons.append("verification missing")
    elif verification not in VERIFICATION_VALUES:
        reasons.append(f"verification '{verification}' invalid")
    elif verification != "supported":
        reasons.append(verification)
    return reasons


def excluded(rel: str, fm: dict) -> bool:
    return (
        Path(rel).stem in NAV_STEMS
        or rel.split("/", 1)[0] == ONBOARDING_DIR
        or scalar(fm, "entity_kind").lower() == "person"
    )


def norm_tag(tag: str) -> str:
    return tag.strip().lstrip("#").casefold()


def in_scope(rel: str, fm: dict, spec: dict) -> bool:
    for p in spec["paths"]:
        p = p.strip("/")
        if p in ("", ".") or rel == p or rel == f"{p}.md" or rel.startswith(f"{p}/"):
            return True
    wanted = {norm_tag(t) for t in spec["tags"]}
    tags = fm.get("tags")
    tags = tags if isinstance(tags, list) else [tags] if isinstance(tags, str) and tags else []
    return any(norm_tag(t) in wanted for t in tags)


# -- path ----------------------------------------------------------------------

def strongly_connected(edges: dict[str, set[str]]) -> list[list[str]]:
    """Tarjan's SCCs, iterative. `edges[p]` are the nodes p points to (its prerequisites)."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    comps: list[list[str]] = []
    counter = 0
    for root in sorted(edges):
        if root in index:
            continue
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack.add(root)
        work = [(root, iter(sorted(edges[root])))]
        while work:
            node, children = work[-1]
            pushed = False
            for child in children:
                if child not in index:
                    index[child] = low[child] = counter
                    counter += 1
                    stack.append(child)
                    on_stack.add(child)
                    work.append((child, iter(sorted(edges.get(child, ())))))
                    pushed = True
                    break
                if child in on_stack:
                    low[node] = min(low[node], index[child])
            if pushed:
                continue
            work.pop()
            if low[node] == index[node]:
                comp = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    comp.append(member)
                    if member == node:
                        break
                comps.append(comp)
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
    return comps


def cycle_break(prereqs: dict[str, set[str]], remaining: set[str]) -> str:
    """The step that breaks the cycle: the smallest path inside a sink component.

    A sink strongly connected component is one whose steps wait only on steps of
    the same component, so every one of them is placeable. A step that merely
    waits on a cycle is not in it and is never picked: breaking the cycle means
    picking a member, which leaves that waiter after its own prerequisite.
    """
    sub = {p: prereqs[p] & remaining for p in remaining}
    comps = strongly_connected(sub)
    comp_of = {p: i for i, comp in enumerate(comps) for p in comp}
    sink = {
        i for i, comp in enumerate(comps)
        if all(comp_of[q] == i for p in comp for q in sub[p])
    }
    return min((p for p in remaining if comp_of[p] in sink), key=lambda p: p)


def order_steps(prereqs: dict[str, set[str]]) -> list[tuple[str, bool, list[str]]]:
    """Topological order with the documented tie and cycle rules."""
    placed: list[tuple[str, bool, list[str]]] = []
    done: set[str] = set()
    remaining = set(prereqs)
    while remaining:
        ready = sorted(p for p in remaining if prereqs[p] <= done)
        if ready:
            pick, cycle, deferred = ready[0], False, []
        else:
            pick = cycle_break(prereqs, remaining)
            cycle, deferred = True, sorted(prereqs[pick] - done)
        placed.append((pick, cycle, deferred))
        done.add(pick)
        remaining.discard(pick)
    return placed


def build_path(vault: Vault, role: str, spec: dict) -> dict:
    scope = sorted(
        rel for rel, page in vault.pages.items()
        if not excluded(rel, page["fm"]) and in_scope(rel, page["fm"], spec)
    )
    people = sum(
        1 for rel, page in vault.pages.items()
        if scalar(page["fm"], "entity_kind").lower() == "person" and in_scope(rel, page["fm"], spec)
    )
    scope_set = set(scope)
    steps = {rel for rel in scope if not ineligibility(vault.pages[rel]["fm"])}
    prereqs: dict[str, set[str]] = {rel: set() for rel in steps}
    linkers: dict[str, set[str]] = {}
    missing: dict[str, set[str]] = {}
    for rel in scope:
        for target in vault.pages[rel]["links"]:
            dest = vault.resolve(target)
            if dest is None:
                missing.setdefault(target, set()).add(rel)
            elif dest != rel and dest in scope_set:
                linkers.setdefault(dest, set()).add(rel)
                if rel in steps and dest in steps:
                    prereqs[rel].add(dest)

    step_rows = []
    for n, (rel, cycle, deferred) in enumerate(order_steps(prereqs), 1):
        fm = vault.pages[rel]["fm"]
        step_rows.append({
            "position": n,
            "page": rel,
            "link": f"[[{vault.link_for(rel)}]]",
            "title": scalar(fm, "title") or Path(rel).stem,
            "type": scalar(fm, "type"),
            "maturity": scalar(fm, "maturity"),
            "updated": scalar(fm, "updated"),
            "after": sorted(prereqs[rel] - set(deferred)),
            "cycle": cycle,
            "deferred": deferred,
        })
    gaps = [
        {
            "kind": "not_eligible",
            "page": rel,
            "reasons": ineligibility(vault.pages[rel]["fm"]),
            "linked_from": sorted(linkers.get(rel, ())),
        }
        for rel in scope if rel not in steps
    ]
    gaps += [
        {"kind": "missing_page", "target": target, "linked_from": sorted(sources)}
        for target, sources in sorted(missing.items())
    ]
    return {
        "role": role,
        "scope": {"paths": spec["paths"], "tags": spec["tags"]},
        "counts": {"in_scope": len(scope), "steps": len(step_rows), "gaps": len(gaps)},
        "excluded": {"people": people},
        "steps": step_rows,
        "gaps": gaps,
    }


def draft_type(vault: Vault) -> str:
    """A page type this vault already uses, for the draft's frontmatter.

    Preference order: `meta`, then `overview` (the usual home of this kind of
    page), then the most common type in the vault (ties: code-point smallest).
    The draft never invents a type the vault does not use; a vault where no
    page carries a type gets the literal `meta` as its only honest option.
    """
    counts: dict[str, int] = {}
    for page in vault.pages.values():
        page_type = scalar(page["fm"], "type").strip()
        if page_type:
            counts[page_type] = counts.get(page_type, 0) + 1
    for preferred in ("meta", "overview"):
        if preferred in counts:
            return preferred
    if counts:
        return min(counts, key=lambda t: (-counts[t], t))
    return "meta"


def render_markdown(vault: Vault, payload: dict) -> str:
    role = payload["role"]
    by_page = {s["page"]: s for s in payload["steps"]}
    today = datetime.now(timezone.utc).date().isoformat()
    lines = [
        "---",
        f"type: {draft_type(vault)}",
        f'title: "Onboarding path: {role}"',
        f"created: {today}",
        f"updated: {today}",
        "tags:",
        "  - onboarding",
        f"  - {role}",
        "maturity: developing",
        "verification: unreviewed",
        "---",
        "",
        f"# Onboarding path: {role}",
        "",
        f"Reading order for the `{role}` role, computed by `onboarding-path.py path {role}` "
        "from consolidated pages (`verification: supported`, `maturity` developing or "
        "better). Prerequisites come first.",
        "",
        "## Steps",
        "",
    ]
    if not payload["steps"]:
        lines.append("No eligible pages yet.")
    for s in payload["steps"]:
        stem = s["link"][2:-2]
        link = f"[[{stem}]]" if s["title"] == Path(stem).name else f"[[{stem}|{s['title']}]]"
        line = f"{s['position']}. {link}"
        if s["after"]:
            line += " — after " + ", ".join(by_page[p]["link"] for p in s["after"])
        if s["cycle"]:
            line += " — read together with " + ", ".join(by_page[p]["link"] for p in s["deferred"])
        lines.append(line)
    lines += ["", "## Gaps", ""]
    if not payload["gaps"]:
        lines.append("None.")
    else:
        lines.append("Not consolidated yet, so not steps:")
        lines.append("")
    for g in payload["gaps"]:
        sources = ", ".join(f"`wiki/{p}`" for p in g["linked_from"])
        if g["kind"] == "not_eligible":
            line = f"- `wiki/{g['page']}` — {', '.join(g['reasons'])}"
            if sources:
                line += f"; linked from {sources}"
        else:
            line = f"- `{g['target']}` — no such page; linked from {sources}"
        lines.append(line)
    return "\n".join(lines) + "\n"


# -- check ---------------------------------------------------------------------

def parse_updated(raw: str) -> datetime | None:
    raw = raw.strip()
    if not raw:
        return None
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            d = datetime.fromisoformat(raw)
            return d.replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
        d = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def check_page(vault: Vault, path: Path) -> list[str]:
    rel_vault = path.relative_to(vault.root).as_posix()
    if not path.is_file():
        return [f"{rel_vault} does not exist; run `path` and write it"]
    text = path.read_text(encoding="utf-8", errors="replace")
    fm = parse_frontmatter(text)
    path_updated = parse_updated(scalar(fm, "updated"))
    reasons = []
    if path_updated is None:
        reasons.append(f"{rel_vault} has no valid `updated`")
    targets = []
    for m in WIKILINK_RE.finditer(text):
        target = m.group(1).strip()
        target = target[:-3] if target.endswith(".md") else target
        if target and Path(target).suffix.lower() not in ATTACHMENT_SUFFIXES and target not in targets:
            targets.append(target)
    for target in targets:
        if target.startswith(".raw/"):
            reasons.append(f"cites [[{target}]]: .raw/ is never cited")
            continue
        dest = vault.resolve(target)
        if dest is None:
            reasons.append(f"cites [[{target}]]: page does not exist")
            continue
        page_fm = vault.pages[dest]["fm"]
        why = ineligibility(page_fm)
        if why:
            reasons.append(f"cites [[{target}]] (wiki/{dest}): no longer eligible ({', '.join(why)})")
        raw = scalar(page_fm, "updated")
        updated = parse_updated(raw)
        if updated is None:
            reasons.append(f"cites [[{target}]] (wiki/{dest}): no valid `updated`")
        elif path_updated is not None and updated > path_updated:
            reasons.append(
                f"cites [[{target}]] (wiki/{dest}): updated {raw} after the path "
                f"({scalar(fm, 'updated')})"
            )
    return reasons


def cmd_check(vault: Vault, role: str | None) -> int:
    folder = vault.wiki / ONBOARDING_DIR
    if role is not None:
        if not ROLE_RE.match(role):
            die(f"invalid role name: {role}")
        files = [folder / f"{role}.md"]
    else:
        files = sorted(p for p in folder.glob("*.md") if p.stem not in NAV_STEMS) if folder.is_dir() else []
        if not files:
            print("OK: no onboarding paths under wiki/onboarding/")
            return 0
    stale = 0
    for path in files:
        reasons = check_page(vault, path)
        rel = path.relative_to(vault.root).as_posix()
        if reasons:
            stale += 1
            print(f"STALE {rel}")
            for r in reasons:
                print(f"  - {r}")
        else:
            print(f"FRESH {rel}")
    return 1 if stale else 0


# -- main ----------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("roles", help="list configured roles (JSON)")
    p_path = sub.add_parser("path", help="steps in prerequisite order plus gaps")
    p_path.add_argument("role")
    fmt = p_path.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="JSON (default)")
    fmt.add_argument("--markdown", action="store_true", help="draft page body")
    p_check = sub.add_parser("check", help="freshness gate for wiki/onboarding/<role>.md")
    p_check.add_argument("role", nargs="?")
    args = parser.parse_args(argv)

    root = find_vault_root()
    load_env_files(root)
    if args.cmd == "check":
        return cmd_check(Vault(root), args.role)
    roles = load_roles(root)
    if args.cmd == "roles":
        print(json.dumps([{"role": r, **spec} for r, spec in roles.items()], indent=2))
        return 0
    spec = role_spec(root, roles, args.role)
    vault = Vault(root)
    payload = build_path(vault, args.role, spec)
    if args.markdown:
        sys.stdout.write(render_markdown(vault, payload))
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
