"""Shared stdlib helpers for wiki-markdown checkers. No LLM calls."""
import json, re, sys
from pathlib import Path

VALID_CALLOUTS = {
    "note", "abstract", "summary", "tldr", "info", "todo", "tip", "hint", "important",
    "success", "check", "done", "question", "help", "faq", "warning", "caution", "attention",
    "failure", "fail", "missing", "danger", "error", "bug", "example", "quote", "cite",
    "contradiction", "gap", "key-insight", "stale",
}
REF = "references/frontmatter.md"


class Checker:
    def __init__(self):
        self.checks = []

    def add(self, cid, block, fn, critical=True):
        try:
            res = fn()
            ok, note = res if isinstance(res, tuple) else (bool(res), "")
        except Exception as e:  # a crashing check is a failed check
            ok, note = False, f"check error: {type(e).__name__}: {e}"
        self.checks.append({"id": cid, "block": block, "ok": bool(ok), "critical": critical, "note": str(note)[:120]})

    def emit(self):
        print(json.dumps({"checks": self.checks}))


def split_fm(text):
    m = re.match(r"---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not m:
        return None, text
    return m.group(1), text[m.end():]


def parse_fm(text):
    """Flat-YAML subset. Returns (dict, problems). Scalars are raw strings; lists are lists of raw items."""
    raw, _ = split_fm(text)
    if raw is None:
        return None, ["no frontmatter"]
    fm, problems = {}, []
    lines = raw.split("\n")
    i = 0
    while i < len(lines):
        ln = lines[i]
        i += 1
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        if ln[0] in " \t":
            problems.append(f"nested/indented line: {ln.strip()[:40]}")
            continue
        m = re.match(r"^([A-Za-z_][\w-]*):[ \t]*(.*)$", ln)
        if not m:
            problems.append(f"unparseable line: {ln[:40]}")
            continue
        key, val = m.group(1), m.group(2).rstrip()
        if val and val[0] not in "\"'":
            val = re.sub(r"\s+#.*$", "", val)
        if val == "":
            items = []
            while i < len(lines) and re.match(r"^\s+-\s+", lines[i]):
                items.append(re.sub(r"^\s+-\s+", "", lines[i]).rstrip())
                i += 1
            if items:
                fm[key] = items
            else:
                fm[key] = ""
                if i < len(lines) and lines[i][:1] in (" ", "\t") and lines[i].strip():
                    problems.append(f"nested object under {key}")
        else:
            fm[key] = val
    return fm, problems


def unq(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    return s


def is_inline_list(v):
    return isinstance(v, str) and v.startswith("[") and not v.startswith("[[")


def listval(fm, key):
    v = fm.get(key)
    return v if isinstance(v, list) else None


def body_of(text):
    return split_fm(text)[1]


def strip_code(body):
    body = re.sub(r"^(```|~~~).*?^\1[^\n]*$", "", body, flags=re.S | re.M)
    return re.sub(r"`[^`\n]*`", "", body)


WIKILINK = re.compile(r"(?<!!)\[\[([^\]\n]+?)\]\]")


def wikilink_targets(text):
    return [re.split(r"[|#]", m.group(1))[0].strip() for m in WIKILINK.finditer(text)]


def page_stems(root):
    return {p.stem for p in Path(root, "wiki").rglob("*.md")}


def resolves(target, stems):
    return target.split("/")[-1].strip() in stems


def md_internal_links(body):
    b = strip_code(body)
    return [m.group(0) for m in re.finditer(r"(?<!!)\[[^\]\n]+\]\((?!https?://|mailto:|#)[^)\n]*\)", b)]


def callouts(body):
    """List of {type, fold, title, lines} for real callouts (outside code fences)."""
    out, cur, in_code = [], None, False
    for ln in body.split("\n"):
        if re.match(r"^\s*(```|~~~)", ln):
            in_code = not in_code
            cur = None
            continue
        if in_code:
            continue
        m = re.match(r"^>\s*\[!([^\]]*)\]([+-]?)[ \t]*(.*)$", ln)
        if m:
            cur = {"type": m.group(1).strip().lower(), "fold": m.group(2), "title": m.group(3), "lines": []}
            out.append(cur)
        elif ln.startswith(">") and cur is not None:
            cur["lines"].append(re.sub(r"^>\s?", "", ln))
        else:
            cur = None
    return out


def iso_datetimes(text):
    return re.findall(r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}[\w:.+-]*", text)


def ymd(v):
    return isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", unq(v)) is not None


# ---- transcript helpers ----
def tool_uses(transcript_path):
    out = []
    try:
        lines = Path(transcript_path).read_text(errors="replace").splitlines()
    except Exception:
        return out
    for n, ln in enumerate(lines):
        try:
            d = json.loads(ln)
        except Exception:
            continue
        msg = d.get("message") if isinstance(d, dict) else None
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for c in content:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                out.append((n, c.get("name", ""), c.get("input") or {}))
    return out


def touches_ref(name, inp):
    return REF in json.dumps(inp) and name in ("Read", "Bash", "Grep", "Glob")


def read_ref_before_wiki_write(transcript_path):
    """(ok, note): references/frontmatter.md was read before the first Write/Edit under wiki/."""
    uses = tool_uses(transcript_path)
    first_write = next((i for i, (_, n, inp) in enumerate(uses)
                        if n in ("Write", "Edit", "MultiEdit") and "wiki/" in str(inp.get("file_path", ""))), None)
    first_read = next((i for i, (_, n, inp) in enumerate(uses) if touches_ref(n, inp)), None)
    if first_write is None:
        return False, "no Write/Edit under wiki/ in transcript"
    if first_read is None:
        return False, "references/frontmatter.md never read"
    return first_read < first_write, f"read at tool#{first_read}, first wiki write at tool#{first_write}"


def ever_read_ref(transcript_path):
    return any(touches_ref(n, inp) for _, n, inp in tool_uses(transcript_path))


def fixture_dir(check_file):
    return Path(check_file).resolve().parent / "fixture"


def changed_files(root, fixture, allow=()):
    """Fixture files that differ or vanished in the sandbox (excluding allow). New files are not counted."""
    bad = []
    for p in Path(fixture).rglob("*"):
        if p.is_file():
            rel = p.relative_to(fixture).as_posix()
            if rel in allow:
                continue
            q = Path(root, rel)
            if not q.exists() or q.read_bytes() != p.read_bytes():
                bad.append(rel)
    return bad


def find_page(root, name):
    hits = sorted(Path(root, "wiki").rglob(name))
    return hits[0] if hits else None
