#!/usr/bin/env python3
"""Lossless check for progressive disclosure: every required line of the ORIGINAL SKILL.md body
(git HEAD) must still exist in the new SKILL.md body or in <skill>/references/*.md.

With --trim, the required set is arms/<skill>/M.md instead (class-B blocks are allowed to disappear).
Prints sizes and missing lines; exit 1 if anything required is missing. Stdlib only.
"""
import argparse, re, subprocess, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent


def body(text):
    m = re.match(r"^---\n.*?\n---\n", text, re.S)
    return text[m.end():] if m else text


def norm(lines):
    out = set()
    for l in lines:
        s = l.strip()
        if not s or re.fullmatch(r"[-|: ]+", s):  # blank lines and table separators carry no content
            continue
        out.add(re.sub(r"\s+", " ", s))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill")
    ap.add_argument("--trim", action="store_true")
    ap.add_argument("--ref", default="HEAD", help="git ref holding the ORIGINAL skill (default HEAD)")
    a = ap.parse_args()
    skill_dir = REPO / "skills" / a.skill
    orig_path = next(p for p in (f"skills/{a.skill}", a.skill)
                     if subprocess.run(["git", "cat-file", "-e", f"{a.ref}:{p}/SKILL.md"], cwd=REPO, capture_output=True).returncode == 0)
    orig = subprocess.run(["git", "show", f"{a.ref}:{orig_path}/SKILL.md"], cwd=REPO, capture_output=True, text=True, check=True).stdout
    if a.trim:
        required = norm((REPO / "eval/skill-ablation/arms" / a.skill / "M.md").read_text().splitlines())
    else:
        required = norm(body(orig).splitlines())
    new_skill = body((skill_dir / "SKILL.md").read_text())
    available = norm(new_skill.splitlines())
    refs = sorted((skill_dir / "references").glob("**/*.md")) if (skill_dir / "references").is_dir() else []
    for r in refs:
        available |= norm(r.read_text().splitlines())
    missing = sorted(required - available)
    o, n = len(orig.encode()), len((skill_dir / "SKILL.md").read_bytes())
    print(f"{a.skill}: SKILL.md {o} -> {n} B ({100 - 100 * n // o}% smaller); references: {len(refs)} files, {sum(r.stat().st_size for r in refs)} B; required lines {len(required)}, missing {len(missing)}")
    for l in missing[:40]:
        print("  MISSING:", l[:140])
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
