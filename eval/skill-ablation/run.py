#!/usr/bin/env python3
"""Skill-ablation runner: 3 arms (0 / F / M) x tasks x reps, headless `claude -p`, sandboxed.

See CONTRACT.md. Stdlib only. Resumable: a run whose check.json exists is skipped.
Arm 0 = no skill text. Arm F = SKILL.md body (frontmatter stripped). Arm M = arms/<skill>/M.md.
Skill text is passed with --append-system-prompt; SKILL.md itself is never copied into the sandbox.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
SKILLS = REPO / "skills"
SETTINGS = json.dumps({"disableAllHooks": True})
ARMS = ("0", "F", "M", "N", "C")
_cost_lock = threading.Lock()
_spent = [0.0]
F_REF = None  # when set (e.g. 241dc78), arms 0 and F get the skill tree (scripts/references/assets) from this git ref
_ref_lock = threading.Lock()
_ref_cache: dict = {}
_stop = threading.Event()  # set when the account usage limit is hit: never record dead runs


def strip_frontmatter(text: str) -> str:
    m = re.match(r"^---\n.*?\n---\n", text, re.S)
    return text[m.end():].lstrip("\n") if m else text


def skill_text(skill: str, arm: str) -> str | None:
    if arm == "0":
        return None
    if arm == "F":  # original skill text, from git HEAD (the working tree may already hold the trimmed N text)
        orig = subprocess.run(["git", "show", f"{F_REF or 'HEAD'}:{ref_path(F_REF or 'HEAD', skill)}/SKILL.md"], cwd=REPO, capture_output=True, text=True, check=True).stdout
        return strip_frontmatter(orig)
    if arm == "N":  # working-tree SKILL.md (the trimmed candidate)
        return strip_frontmatter((SKILLS / skill / "SKILL.md").read_text())
    name = "C.md" if arm == "C" else "M.md"  # C = from-scratch candidate rewrite, never copied over SKILL.md
    return (HERE / "arms" / skill / name).read_text().lstrip("\n")


def discover(skills, task_filter, split):
    out = []
    for sdir in sorted((HERE / "tasks").glob("*")):
        if not sdir.is_dir() or (skills and sdir.name not in skills):
            continue
        for tdir in sorted(sdir.glob("*")):
            tj = tdir / "task.json"
            if not tj.exists():
                continue
            meta = json.loads(tj.read_text())
            if task_filter and meta["id"] not in task_filter:
                continue
            if split and meta.get("split") != split:
                continue
            out.append((sdir.name, tdir, meta))
    return out


def ref_path(ref: str, skill: str) -> str:
    """Path of a skill inside a git ref: skills/<name> now, <name> in older history."""
    for cand in (f"skills/{skill}", skill):
        if subprocess.run(["git", "cat-file", "-e", f"{ref}:{cand}/SKILL.md"], cwd=REPO, capture_output=True).returncode == 0:
            return cand
    raise SystemExit(f"{skill}: SKILL.md not found in {ref}")


def skill_tree(skill: str, arm: str) -> Path:
    if F_REF and arm in ("0", "F"):
        with _ref_lock:
            if skill not in _ref_cache:
                d = Path(tempfile.mkdtemp(prefix="skref-"))
                rp = ref_path(F_REF, skill)
                tar = subprocess.run(["git", "archive", F_REF, rp], cwd=REPO, capture_output=True, check=True).stdout
                subprocess.run(["tar", "-x", "-C", str(d)], input=tar, check=True)
                _ref_cache[skill] = d / rp
            return _ref_cache[skill]
    return SKILLS / skill


def build_sandbox(skill: str, tdir: Path, arm: str) -> Path:
    sb = Path(tempfile.mkdtemp(prefix="skabl-"))
    fx = tdir / "fixture"
    if fx.is_dir():
        shutil.copytree(fx, sb, dirs_exist_ok=True)
    setup = tdir / "setup.sh"  # optional: creates what copytree cannot carry (dangling symlinks, modes)
    if setup.exists():
        subprocess.run(["bash", str(setup)], cwd=sb, check=True)
    dest = sb / ".agents" / "skills" / skill
    for sub in ("scripts", "references", "assets"):
        src = skill_tree(skill, arm) / sub
        if not src.is_dir():
            continue
        if sub == "references" and arm == "0":
            continue
        shutil.copytree(src, dest / sub, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "tests"))
    tj = tdir / "task.json"
    for extra in (json.loads(tj.read_text()).get("also_skills", []) if tj.exists() else []):
        src = SKILLS / extra / "scripts"
        if src.is_dir():  # cross-skill scripts the task needs, present in every arm
            shutil.copytree(src, sb / ".agents" / "skills" / extra / "scripts",
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "tests"), dirs_exist_ok=True)
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    subprocess.run(["git", "init", "-q"], cwd=sb, env=env, check=True)
    subprocess.run(["git", "add", "-A"], cwd=sb, env=env, check=True)
    subprocess.run(["git", "commit", "-qm", "fixture", "--allow-empty"], cwd=sb, env=env, check=True)
    return sb


def run_one(model, skill, tdir, meta, arm, rep, out_root, timeout, keep):
    rdir = out_root / model / skill / meta["id"] / arm / str(rep)
    if (rdir / "check.json").exists():
        return rdir, "skip", 0.0
    rdir.mkdir(parents=True, exist_ok=True)
    sb = build_sandbox(skill, tdir, arm)
    prompt = (tdir / "prompt.md").read_text()
    cmd = ["claude", "-p", "--model", model, "--setting-sources", "", "--settings", SETTINGS,
           "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
           "--permission-mode", "bypassPermissions", "--output-format", "stream-json", "--verbose"]
    text = skill_text(skill, arm)
    if text:
        cmd += ["--append-system-prompt", f"# Skill: {skill}\n\n{text}"]
    t0 = time.time()
    status = "ok"
    try:
        p = subprocess.run(cmd, input=prompt, cwd=sb, capture_output=True, text=True, timeout=timeout)
        stdout, stderr = p.stdout, p.stderr
        if p.returncode != 0:
            status = f"exit{p.returncode}"
    except subprocess.TimeoutExpired as e:
        stdout = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        stderr, status = "", "timeout"
    if "hit your" in stdout and "limit" in stdout:  # account usage limit: not a result, stop everything
        _stop.set()
        shutil.rmtree(rdir, ignore_errors=True)
        shutil.rmtree(sb, ignore_errors=True)
        return rdir, "limit", 0.0
    (rdir / "transcript.jsonl").write_text(stdout)
    if stderr:
        (rdir / "stderr.txt").write_text(stderr[-4000:])
    cost, turns, usage = 0.0, 0, {}
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            cost = float(ev.get("total_cost_usd") or 0)
            turns = ev.get("num_turns", 0)
            usage = ev.get("usage", {})
    # snapshot outputs for post-hoc inspection, then check
    outs = rdir / "outputs"
    shutil.copytree(sb, outs, ignore=shutil.ignore_patterns(".git", ".agents"), dirs_exist_ok=True)
    try:
        c = subprocess.run([sys.executable, str(tdir / "check.py"), str(sb), str(rdir / "transcript.jsonl")],
                           capture_output=True, text=True, timeout=120, cwd=str(tdir))
        chk = json.loads(c.stdout)
        if c.returncode != 0:
            chk = {"checks": [], "error": f"checker exit {c.returncode}: {c.stderr[-300:]}"}
    except Exception as e:  # checker failure must be visible, never a silent pass
        chk = {"checks": [], "error": f"checker failed: {e}"}
    (rdir / "meta.json").write_text(json.dumps({
        "model": model, "skill": skill, "task": meta["id"], "split": meta.get("split"), "arm": arm, "rep": rep,
        "status": status, "cost_usd": cost, "turns": turns, "seconds": round(time.time() - t0, 1), "usage": usage,
        "skill_text_bytes": len(text.encode()) if text else 0}, indent=1))
    (rdir / "check.json").write_text(json.dumps(chk, indent=1))
    if not keep:
        shutil.rmtree(sb, ignore_errors=True)
    return rdir, status, cost


def verify_arms(skills):
    bad = 0
    for sdir in sorted((HERE / "arms").glob("*")):
        if skills and sdir.name not in skills:
            continue
        full = skill_text(sdir.name, "F").splitlines()
        m = (sdir / "M.md").read_text().lstrip("\n").splitlines()
        i = 0
        for ln in m:
            while i < len(full) and full[i] != ln:
                i += 1
            if i == len(full):
                print(f"FAIL {sdir.name}: line not a subsequence of SKILL.md: {ln[:80]!r}")
                bad += 1
                break
            i += 1
        else:
            fb, mb = len("\n".join(full).encode()), len("\n".join(m).encode())
            print(f"ok   {sdir.name}: M={mb}B F={fb}B ({100 - 100 * mb // max(fb, 1)}% smaller)")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--skills", nargs="*")
    ap.add_argument("--tasks", nargs="*")
    ap.add_argument("--split", choices=["dev", "heldout"])
    ap.add_argument("--arms", nargs="*", default=["0", "F", "M"])
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--budget", type=float, default=30.0, help="stop scheduling new runs after this many USD")
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--keep", action="store_true", help="keep sandboxes")
    ap.add_argument("--f-ref", help="git ref whose skill tree arms 0 and F use (default: working tree)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verify-arms", action="store_true")
    a = ap.parse_args()
    global F_REF
    F_REF = a.f_ref
    if a.verify_arms:
        sys.exit(1 if verify_arms(a.skills) else 0)
    jobs = [(s, t, m, arm, r) for s, t, m in discover(a.skills, a.tasks, a.split) for arm in a.arms for r in range(a.reps)]
    print(f"{len(jobs)} runs planned ({a.model})", flush=True)
    if a.dry_run:
        return
    out_root = Path(a.out)

    def guarded(j):
        s, t, m, arm, r = j
        with _cost_lock:
            if _stop.is_set():
                return None, "limit", 0.0
            if _spent[0] >= a.budget:
                return None, "budget", 0.0
        res = run_one(a.model, s, t, m, arm, r, out_root, a.timeout, a.keep)
        with _cost_lock:
            _spent[0] += res[2]
        return res

    done = 0
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = {ex.submit(guarded, j): j for j in jobs}
        for f in as_completed(futs):
            done += 1
            try:
                rdir, status, cost = f.result()
            except Exception as e:
                print(f"[{done}/{len(jobs)}] ERROR {futs[f][:2]} {e}", flush=True)
                continue
            print(f"[{done}/{len(jobs)}] {status:8s} ${cost:.3f} total ${_spent[0]:.2f} {rdir and rdir.relative_to(out_root) if rdir else ""}", flush=True)


if __name__ == "__main__":
    main()
