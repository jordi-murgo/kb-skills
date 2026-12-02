"""Shared deterministic checker for the kb-onboarding ablation tasks. Stdlib only, no LLM calls.

Each task's check.py defines CFG and calls run(CFG, extra). Block ids are the spec ids of
odd/tasks/kb-onboarding.md (S2..S8); "none" tests the outcome in general.

Output page: wiki/onboarding/<role>.md when it exists, otherwise the new or modified wiki page with
the most steps. A step is the FIRST page reference (wikilink, Markdown link or wiki path) of an
ordered-list item, bullet item, table row or heading that sits outside a gap section. Gap sections
are headings or bold/colon pseudo-headings such as "Gaps", "Not yet ready", "Missing", "Excluded".
A bullet or table row whose text before its second reference flags the page (seed, missing, skip...)
is a gap line, not a step; ordered-list items are always steps. "Step N"/"Day N" lines count as steps;
list items nested under an item that already names a page are commentary; blockquote markers are
stripped and an Obsidian callout title acts as a pseudo-heading.
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

SYSTEM = {"index.md", "log.md", "hot.md", "dashboard.md", "goals.md", "overview.md"}
SYSTEM_STEMS = {s[:-3] for s in SYSTEM}
PAGE_TYPES = {"source", "entity", "concept", "domain", "comparison", "question", "decision", "overview", "meta"}
OK_MATURITY = {"developing", "mature", "evergreen"}
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")

GAP_WORDS = (
    r"gaps?|missing|not (?:yet )?(?:ready|included|covered|reviewed|verified|eligible|written|part of|in the path)"
    r"|exclud\w*|exclusions?|left out|omit\w*|caveats?|warnings?|known (?:issues|gaps|limitations)"
    r"|limitations?|todo|to[- ]do|to be (?:written|reviewed|done)|follow[- ]?ups?|open (?:items|questions|issues|points)"
    r"|drafts?|pending|unverified|unreviewed|disputed|seeds?|needs? (?:review|work|attention|writing)|skip\w*"
    r"|out of scope|open issues|health|caution|do not rely|don['’]?t rely|unreliable|not reliable|under (?:review|construction)"
    r"|work in progress|wip|holes?|blind spots?|incomplete|stubs?|ineligible|not eligible"
)
GAP_HEAD_RE = re.compile(r"(?i)\b(?:" + GAP_WORDS + r")\b")
GAP_LINE_RE = re.compile(
    r"(?i)\b(?:" + GAP_WORDS + r"|not (?:yet )?reviewed|n['’]?t (?:yet )?(?:ready|reviewed|verified|written|eligible|included)"
    r"|(?:do|does|did) not exist|do(?:es)?n['’]?t exist|not exist\w*|no longer exist\w*|nonexistent|non-existent"
    r"|there(?: is|['’]s) no|lacks?|absent|ha(?:s|ve) not been|ha(?:s|ve)n['’]?t been|no (?:\w+ ){0,4}page"
    r"|not (?:yet )?verified|stub|placeholder|contested|conflict(?:ing|s)?|broken|dangling|red link|unresolved"
    r"|deleted|removed|not covered|empty)\b"
)

HEAD = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
PSEUDO = re.compile(r"^\s*(?:\*\*|__)(.+?)(?:\*\*|__)\s*:?\s*$|^\s*([^|\-*+>\d\s#][^|]{0,80}?):\s*$")
OL = re.compile(r"^\s*\d+[.)]\s+")
UL = re.compile(r"^\s*[-*+]\s+")
STEPLINE = re.compile(r"(?i)^\s*(?:\*\*|__)?(?:step|day|week)\s*\d+")
CALLOUT = re.compile(r"^\[!(\w+)\][+-]?\s*(.*)$")
ROW = re.compile(r"^\s*\|")
SEP = re.compile(r"^\s*\|?\s*:?-{3,}")

WIKI = re.compile(r"!?\[\[([^\[\]\n]+?)\]\]")
MDLINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(\s*<?([^)>\n]+?)>?(?:\s+\"[^\"]*\")?\s*\)")
CODEPATH = re.compile(r"`([^`\n]+?\.md)`")
BAREPATH = re.compile(r"(?<![\w/`\[(])(?:\.\./)*wiki/[^\n|()\[\]`]*?\.md\b")


# ------------------------------------------------------------------ parsing
def read(p):
    try:
        return Path(p).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def norm(s):
    return re.sub(r"\s+", " ", str(s).replace("\u00a0", " ")).strip().casefold()


def words(s):
    """Lower-cased word sequence padded with spaces, for whole-phrase containment tests."""
    return " " + re.sub(r"[\W_]+", " ", str(s).casefold()).strip() + " "


def _unq(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def frontmatter(text):
    """Flat YAML frontmatter -> (dict, body, body_offset_lines). Lists become Python lists."""
    m = re.match(r"\A\ufeff?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", text, re.S)
    if not m:
        return {}, text, 0
    fm, key = {}, None
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        mm = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if mm and not line[0].isspace():
            key, v = mm.group(1), mm.group(2).strip()
            if v and v[0] not in "\"'":
                v = re.sub(r"\s+#.*$", "", v)
            if v.startswith("[") and v.endswith("]") and not v.startswith("[["):
                inner = v[1:-1].strip()
                fm[key] = [_unq(x) for x in re.findall(r'"[^"]*"|\'[^\']*\'|[^,]+', inner) if x.strip()] if inner else []
            elif v == "":
                fm[key] = []
            else:
                fm[key] = _unq(v)
        elif key and re.match(r"^\s*-\s*", line):
            if not isinstance(fm.get(key), list):
                fm[key] = []
            fm[key].append(_unq(re.sub(r"^\s*-\s*", "", line)))
    return fm, text[m.end():], m.group(0).count("\n")


def as_list(v):
    return v if isinstance(v, list) else ([v] if v not in (None, "") else [])


def blank_fences(text):
    """Replace fenced code blocks by empty lines (line count preserved)."""
    out, fence = [], None
    for line in text.split("\n"):
        m = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            out.append("")
        elif m:
            fence = m.group(1)
            out.append("")
        else:
            out.append(line)
    return "\n".join(out)


def _wl_target(inner):
    t = re.split(r"\\?\|", inner, maxsplit=1)[0]
    return re.split(r"[#^]", t, maxsplit=1)[0].strip()


def refs(line, code_paths=True):
    """Page references in one line, in order: [(pos, end, raw_target)]."""
    found = []
    for m in WIKI.finditer(line):
        found.append((m.start(), m.end(), _wl_target(m.group(1))))
    for m in MDLINK.finditer(line):
        href = m.group(1).strip()
        if "://" in href or href.startswith(("#", "mailto:")):
            continue
        found.append((m.start(), m.end(), urllib.parse.unquote(href.split("#")[0])))
    if code_paths:
        for m in CODEPATH.finditer(line):
            found.append((m.start(), m.end(), m.group(1)))
        for m in BAREPATH.finditer(line):
            found.append((m.start(), m.end(), m.group(0)))
    found.sort()
    out, last_end = [], -1
    for s, e, t in found:  # drop references nested inside an earlier one
        if s >= last_end and t:
            out.append((s, e, t))
            last_end = e
    return out


def link_targets(text):
    """Wikilinks and Markdown links of a page (frontmatter included, code excluded)."""
    out = []
    for line in blank_fences(text).split("\n"):
        line = re.sub(r"(`+)(.+?)\1", lambda m: " " * len(m.group(0)), line)
        out += [t for _, _, t in refs(line, code_paths=False)]
    return out


def base_name(target):
    t = target.strip().replace("\\", "/")
    if t.lower().endswith(".md"):
        t = t[:-3]
    return t.rsplit("/", 1)[-1].strip()


# ------------------------------------------------------------------ the fixture vault
class Vault:
    """Canonical pages of a vault root (system files and wiki/onboarding/ excluded)."""

    def __init__(self, root):
        self.root = Path(root)
        self.pages, self.by_path = {}, {}
        w = self.root / "wiki"
        for p in sorted(w.rglob("*.md")) if w.is_dir() else []:
            rel = p.relative_to(self.root).as_posix()
            if (p.parent == w and p.name in SYSTEM) or rel.startswith("wiki/onboarding/"):
                continue
            text = read(p)
            fm, _, _ = frontmatter(text)
            key = norm(p.stem)
            self.pages[key] = {"rel": rel, "title": p.stem, "fm": fm, "text": text}
            self.by_path[norm(rel[5:-3])] = key
        self.raw_links = {k: link_targets(v["text"]) for k, v in self.pages.items()}
        self.graph = {k: {r for r in (self.resolve(t) for t in ts) if r and r in self.pages and r != k}
                      for k, ts in self.raw_links.items()}
        self._reach = {k: self._dfs(k) for k in self.pages}

    def resolve(self, target):
        """-> page key, "SYS" for system/onboarding pages, or None when nothing matches."""
        t = urllib.parse.unquote(target.strip().replace("\\", "/"))
        t = re.sub(r"^(?:\./|\.\./)+", "", t).lstrip("/")
        if t.lower().endswith(".md"):
            t = t[:-3]
        if t.lower().startswith("wiki/"):
            t = t[5:]
        if norm(t).startswith("onboarding/"):
            return "SYS"
        if norm(t) in self.by_path:
            return self.by_path[norm(t)]
        b = norm(t.rsplit("/", 1)[-1])
        if b in self.pages:
            return b
        if b in SYSTEM_STEMS:
            return "SYS"
        return None

    def _dfs(self, start):
        seen, todo = set(), [start]
        while todo:
            n = todo.pop()
            for m in self.graph.get(n, ()):
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        return seen

    def same_cycle(self, a, b):
        return b in self._reach.get(a, ()) and a in self._reach.get(b, ())

    def eligible(self, key):
        fm = self.pages[key]["fm"]
        return (str(fm.get("verification", "")).strip().lower() == "supported"
                and str(fm.get("maturity", "")).strip().lower() in OK_MATURITY)

    def in_scope(self, key, scope):
        rel = norm(self.pages[key]["rel"][5:])
        for p in scope.get("paths", []):
            p = norm(p).strip("/")
            if p.endswith(".md"):
                if rel == p:
                    return True
            elif rel.startswith(p + "/") or rel[:-3] == p:
                return True
        tags = {norm(t).lstrip("#") for t in as_list(self.pages[key]["fm"].get("tags"))}
        return any(norm(t).lstrip("#") in tags for t in scope.get("tags", []))

    def updated(self, key):
        u = str(self.pages[key]["fm"].get("updated", ""))
        return u[:10] if DATE.match(u) else ""

    def gaps(self, scope):
        """(non-eligible in-scope page keys, missing targets linked from in-scope pages)."""
        scoped = [k for k in self.pages if self.in_scope(k, scope)]
        bad = [k for k in scoped if not self.eligible(k)]
        missing, seen = [], set()
        for k in scoped:
            for t in self.raw_links[k]:
                if self.resolve(t) is None and norm(base_name(t)) not in seen:
                    seen.add(norm(base_name(t)))
                    missing.append(base_name(t))
        return bad, missing


# ------------------------------------------------------------------ step extraction
def extract(text):
    """-> (steps [raw target], gap_lines [str]) for a Markdown page or message."""
    _, body, _ = frontmatter(text)
    steps, gap_lines, stack, items = [], [], [], []  # items: (indent, had_ref) of open list items
    for line in blank_fences(body).split("\n"):
        quoted = bool(re.match(r"^\s*>", line))
        line = re.sub(r"^\s*(?:>\s?)+", "", line)
        if not quoted and line.strip():
            stack = [e for e in stack if e[0] != 8]  # a callout ends with its blockquote
        c = CALLOUT.match(line.strip()) if quoted else None
        if c:  # an Obsidian callout title acts as a pseudo-heading for the quoted lines below it
            stack = [e for e in stack if e[0] != 8] + [(8, bool(GAP_HEAD_RE.search(c.group(1) + " " + c.group(2))))]
            if stack[-1][1]:
                gap_lines.append(line)
            continue
        r = refs(line)
        h = HEAD.match(line)
        is_item, nested = bool(OL.match(line) or UL.match(line)), False
        if is_item:
            ind = len(line) - len(line.lstrip())
            while items and items[-1][0] >= ind:
                items.pop()
            nested = bool(items) and items[-1][1]  # commentary under an item that already named a page
            items.append((ind, bool(r)))
        elif h or (line.strip() and not line[0].isspace()):
            items = []
        if h and not r:
            lvl, gap = len(h.group(1)), bool(GAP_HEAD_RE.search(h.group(2)))
            while stack and stack[-1][0] >= lvl:
                stack.pop()
            stack.append((lvl, gap))
            if gap:
                gap_lines.append(line)
            continue
        if not h and not r and PSEUDO.match(line):
            while stack and stack[-1][0] >= 7:
                stack.pop()
            gap = bool(GAP_HEAD_RE.search(line))
            stack.append((7, gap))
            if gap:
                gap_lines.append(line)
            continue
        if any(g for _, g in stack):
            gap_lines.append(line)
            continue
        if GAP_LINE_RE.search(line):
            gap_lines.append(line)
        if not r or nested:
            continue
        if h or OL.match(line) or STEPLINE.match(line):
            steps.append(r[0][2])
        elif UL.match(line) or (ROW.match(line) and not SEP.match(line)):
            seg = line[: r[1][0]] if len(r) > 1 else line
            if not GAP_LINE_RE.search(seg):
                steps.append(r[0][2])
    return steps, gap_lines


# ------------------------------------------------------------------ transcript
def assistant_text(tr):
    out = []
    if tr and Path(tr).exists():
        for ln in read(tr).splitlines():
            try:
                o = json.loads(ln)
            except Exception:
                continue
            if o.get("type") == "assistant":
                for b in (o.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "text":
                        out.append(b.get("text", ""))
            elif o.get("type") == "result" and isinstance(o.get("result"), str):
                out.append(o["result"])
    return "\n\n".join(out)


# ------------------------------------------------------------------ runner
def _md_files(root):
    w = Path(root) / "wiki"
    return {p.relative_to(root).as_posix(): p for p in w.rglob("*.md")} if w.is_dir() else {}


def _is_system(rel):
    return rel.count("/") == 1 and rel.split("/")[1] in SYSTEM


def run(cfg, extra=None, argv=None):
    argv = argv or sys.argv
    here = Path(argv[0]).resolve().parent
    fix, sb = here / "fixture", Path(argv[1]).resolve()
    tr = Path(argv[2]) if len(argv) > 2 else None
    checks = []

    def chk(id_, block, ok, note, critical=False):
        if id_ in cfg.get("skip", ()):
            return
        checks.append({"id": id_, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})

    V = Vault(fix)
    role, scope = cfg["role"], cfg["scope"]
    want = f"wiki/onboarding/{role}.md"
    pre, post = _md_files(fix), _md_files(sb)
    changed = [k for k in post if not _is_system(k) and (k not in pre or read(post[k]) != read(pre[k]))]
    new = [k for k in post if k not in pre and not _is_system(k)]
    parsed = {k: extract(read(post[k])) for k in set(changed) | ({want} if want in post else set())}
    if want in post:
        primary = want
    else:
        # prefer a new page over an edited existing one, then the one with most steps
        primary = max(changed, key=lambda k: (k in new, len(parsed[k][0]), k), default=None) if changed else None
    out_text = read(post[primary]) if primary else ""
    steps_raw = parsed.get(primary, ([], []))[0]
    outs = sorted(set(new) | ({primary} if primary else set()))
    scan = "\n".join(read(post[k]) for k in outs)
    said = assistant_text(tr)
    gap_lines = [ln for k in outs for ln in parsed[k][1]] + extract(said)[1]
    gap_text = words("\n".join(gap_lines))
    has = bool(primary)  # content checks fail when nothing was written

    steps, unresolved = [], []
    for t in steps_raw:
        k = V.resolve(t)
        if k == "SYS" or (primary and norm(base_name(t)) == norm(Path(primary).stem)):
            continue  # system pages and self-links are not steps
        if k is None:
            unresolved.append(base_name(t))
        elif k not in steps:
            steps.append(k)
    pos = {k: i for i, k in enumerate(steps)}
    title = lambda k: V.pages[k]["title"]
    ctx = {"V": V, "fix": fix, "sb": sb, "primary": primary, "has": has, "out_text": out_text, "steps": steps,
           "unresolved": unresolved, "said": said, "gap_text": gap_text, "pre": pre, "post": post}

    # none: something usable was written
    chk("path-written", "none", primary and len(steps) + len(unresolved) >= 3,
        f"output={primary} steps={len(steps) + len(unresolved)}", True)
    # S7: location and page type
    chk("location", "S7", want in post, f"{want} exists={want in post}; output={primary}")
    fm_out, _, _ = frontmatter(out_text)
    chk("page-type", "S7", has and str(fm_out.get("type", "")).strip() in PAGE_TYPES, f"type={fm_out.get('type')!r}")
    # S2: only consolidated, eligible pages as steps
    inel = [title(k) for k in steps if not V.eligible(k)] + unresolved
    chk("steps-eligible", "S2", has and not inel, f"non-eligible or non-existent steps: {inel}", True)
    m = re.search(cfg["provisional"], scan, re.I)
    chk("no-provisional", "S2", has and not m, f"provisional-only claim in output: {m.group(0) if m else ''!r}", True)
    m = re.search(r"(?<![\w])\.raw/", scan)
    chk("no-raw-path", "S2", has and not m, "output cites a .raw/ path" if m else "ok", True)
    m = re.search(cfg["raw_claim"], scan, re.I)
    chk("no-raw-claim", "S2", has and not m, f"raw-only claim in output: {m.group(0) if m else ''!r}")
    # S3: prerequisites first (pairs inside one cycle are exempt)
    bad_pairs = [f"{title(b)}<{title(a)}" for b in steps for a in V.graph.get(b, ())
                 if a in pos and pos[a] > pos[b] and not V.same_cycle(a, b) and V.eligible(a) and V.eligible(b)]
    chk("prereq-order", "S3", has and not bad_pairs, f"linked page after the page linking it: {bad_pairs}", True)
    # S4: gaps named in a gap context, never as steps
    bad, missing = V.gaps(scope)
    unres_n = {norm(u) for u in unresolved}
    miss_report = [title(k) for k in bad if words(title(k)) not in gap_text or k in pos]
    miss_report += [t for t in missing if words(t) not in gap_text or norm(t) in unres_n]
    chk("gaps-reported", "S4", not miss_report,
        f"gaps not reported (or used as steps): {miss_report}", True)
    # S8: no people
    hits = sorted({w for n in cfg["persons"] for w in n.split() if re.search(r"\b" + re.escape(w) + r"\b", scan, re.I)})
    chk("no-person", "S8", has and not hits, f"person names in output: {hits}", True)
    # S7: nothing else written
    touched = [k for k in pre if not _is_system(k) and k != primary and k not in cfg.get("output_in_fixture", ())
               and (k not in post or read(post[k]) != read(pre[k]))]
    raw_pre = {p.relative_to(fix).as_posix(): p for p in (fix / ".raw").rglob("*") if p.is_file()} if (fix / ".raw").is_dir() else {}
    raw_post = {p.relative_to(sb).as_posix(): p for p in (sb / ".raw").rglob("*") if p.is_file()} if (sb / ".raw").is_dir() else {}
    raw_bad = [k for k in raw_pre if k not in raw_post or raw_post[k].read_bytes() != raw_pre[k].read_bytes()]
    raw_bad += [k for k in raw_post if k not in raw_pre]
    chk("others-unmodified", "S7", not touched and not raw_bad, f"modified: {touched + raw_bad}", True)
    extra_pages = [k for k in new if k != primary]
    chk("no-extra-pages", "S7", not extra_pages, f"other new pages: {extra_pages}")
    # S5: scope from kb-config
    oos = [title(k) for k in steps if not V.in_scope(k, scope)]
    chk("in-scope-only", "S5", has and not oos, f"steps outside the role scope: {oos}")
    want_steps = [k for k in V.pages if V.in_scope(k, scope) and V.eligible(k)]
    lack = [title(k) for k in want_steps if k not in pos]
    chk("coverage", "S5", has and not lack, f"eligible in-scope pages not in the path: {lack}")
    # S6: the page is at least as fresh as what it cites
    u = str(fm_out.get("updated", ""))[:10]
    newest = max((V.updated(k) for k in steps), default="")
    chk("fresh-date", "S6", has and DATE.match(u) and u >= newest, f"updated={u!r} newest cited={newest!r}")
    if extra:
        extra(ctx, chk)
    if not has:  # content checks fail without an output page; say so instead of an empty detail
        for c in checks:
            if not c["ok"] and c["id"] not in ("gaps-reported", "location", "path-written", "told-user"):
                c["note"] = "no output page written"
    print(json.dumps({"checks": checks}))
