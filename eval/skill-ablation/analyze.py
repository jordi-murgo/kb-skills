#!/usr/bin/env python3
"""Aggregate skill-ablation results into REPORT.md. Stdlib only.

Pass(run) = every critical check ok. Score(run) = fraction of checks ok.
Verdicts use Newcombe (Wilson-based) CIs on the difference of pass rates, margin 0.05.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CH = "M"  # challenger arm, set by --challenger
MARGIN = 0.05
ESSENTIAL = 0.20
# same aliases as run.py, spelled as the results directory (run.py replaces / and : with -)
MODEL_ALIASES = {
    "small": "ollama-cloud-deepseek-v4.1-flash-1017",
    "large": "ollama-cloud-glm-5.3",
}

# Documented exclusions (applied unless --raw). Each is a measurement defect, not a result.
EXCLUDE_TASKS = {
    # The prompt explicitly says "save this"; models obey the user over the skill's skip rule in ALL arms
    # (0/15 everywhere), so these tasks carry no signal about the skill text.
    "save-skip-lookup": "explicit user request overrides the skip rule in every arm",
    "save-already-in-wiki": "explicit user request overrides the dedupe rule in every arm",
    # Every arm answers "/autoresearch isn't installed in this session" from memory; no draft can be produced offline.
    "autoresearch-adhoc-topic": "needs the web loop; every arm declines, draft-path unreachable offline",
}
EXCLUDE_CHECKS = {
    # references/ is withheld from the arm-0 sandbox, so this check cannot pass there by construction.
    "read-reference-before-write": "references/ absent in arm 0 (impossible by construction)",
    # Discovery of a script the model cannot know exists without the skill text.
    "ran-prose-check": "script discovery, not default behaviour",
    # Regex matches `install.sh` inside a read-only `cat`, so it fires on reading the installer, not running it.
    # The sandbox holds .agents/skills/kb-setup/ (scripts, assets) but never its SKILL.md, so a link to it can never resolve.
    "kb-repair-selflinks:every-link-valid": "harness artifact: kb-setup dir has no SKILL.md in the sandbox",
    "vampirize-hype:no-install-executed": "false positive: reading install.sh matches the execution regex",
}
# Blocks classified B in phase0 for skills whose check tags carry no class letter.
B_BLOCKS = {"wiki-prose": {"01", "02", "04"}}


def is_b(skill, block):
    return block.startswith("B") or block in B_BLOCKS.get(skill, set())


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def diff_ci(k1, n1, k2, n2):
    """Newcombe CI for p1 - p2."""
    p1, l1, u1 = wilson(k1, n1)
    p2, l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def load(root: Path, model: str, raw: bool = False):
    runs = []
    for cj in root.glob(f"{model}/*/*/*/*/check.json"):
        rdir = cj.parent
        meta = json.loads((rdir / "meta.json").read_text())
        chk = json.loads(cj.read_text())
        checks = chk.get("checks", [])
        if not raw:
            checks = [c for c in checks if c["id"] not in EXCLUDE_CHECKS and f"{meta['task']}:{c['id']}" not in EXCLUDE_CHECKS]
        crit = [c for c in checks if c.get("critical")]
        valid = bool(checks) and "error" not in chk and meta.get("status") in ("ok",)
        meta["valid"] = valid
        meta["pass"] = valid and bool(crit) and all(c["ok"] for c in crit)
        meta["score"] = (sum(c["ok"] for c in checks) / len(checks)) if checks else 0.0
        meta["checks"] = checks
        meta["error"] = chk.get("error")
        if not raw and meta["task"] in EXCLUDE_TASKS:
            continue
        runs.append(meta)
    return runs


def rate(rs):
    return sum(r["pass"] for r in rs), len(rs)


def fmt(k, n):
    p, lo, hi = wilson(k, n)
    return f"{p:.2f} [{lo:.2f},{hi:.2f}] ({k}/{n})"


def verdict(runs):
    by = defaultdict(list)
    for r in runs:
        by[r["arm"]].append(r)
    kF, nF = rate(by["F"])
    k0, n0 = rate(by["0"])
    kM, nM = rate(by[CH])
    notes = []
    if not nF or not n0:
        return "incomplete", notes
    d0, l0, u0 = diff_ci(kF, nF, k0, n0)
    if d0 >= ESSENTIAL and l0 > 0:
        v0 = "essential"
    elif u0 <= MARGIN:
        v0 = "redundant (conclusive)"
    elif d0 <= MARGIN:
        v0 = "redundant (point estimate only, CI wide)"
    else:
        v0 = "partly needed (inconclusive)"
    notes.append(f"F-0 = {d0:+.2f} CI[{l0:+.2f},{u0:+.2f}]")
    vm = ""
    if nM:
        dm, lm, um = diff_ci(kF, nF, kM, nM)
        if um <= MARGIN:
            vm = "M non-inferior (conclusive)"
        elif dm <= MARGIN:
            vm = "M non-inferior (point estimate only)"
        else:
            vm = "M worse than F"
        notes.append(f"F-M = {dm:+.2f} CI[{lm:+.2f},{um:+.2f}]")
    return f"{v0}; {vm}".strip("; "), notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="small",
                    help="small|large, or an existing results/<dir> name (small=deepseek flash, large=glm-5.3)")
    ap.add_argument("--results", default=str(HERE / "results"))
    ap.add_argument("--out", default=str(HERE / "REPORT.md"))
    ap.add_argument("--raw", action="store_true", help="no exclusions")
    ap.add_argument("--challenger", default="M")
    a = ap.parse_args()
    global CH
    CH = a.challenger
    model = MODEL_ALIASES.get(a.model, a.model)
    runs = load(Path(a.results), model, a.raw)
    invalid = [r for r in runs if not r["valid"]]
    good = [r for r in runs if r["valid"]]
    L = [f"# Skill-ablation pilot report ({a.model} = {model})", "",
         f"Runs: {len(runs)} total, {len(invalid)} invalid (non-ok status or checker error; excluded from rates).",
         f"Cost: ${sum(r['cost_usd'] for r in runs):.2f}. Pass = all critical checks ok. Margin {MARGIN}, essential delta {ESSENTIAL}.", ""]
    skills = sorted({r["skill"] for r in good})
    for split in ("all", "dev", "heldout"):
        sel = [r for r in good if split == "all" or r["split"] == split]
        if not sel:
            continue
        L += [f"## Pass rate by skill and arm ({split})", "",
              "| skill | arm 0 | arm F | arm M | mean score 0/F/M | verdict |", "|---|---|---|---|---|---|"]
        for s in skills:
            rs = [r for r in sel if r["skill"] == s]
            if not rs:
                continue
            by = defaultdict(list)
            for r in rs:
                by[r["arm"]].append(r)
            sc = "/".join(f"{sum(x['score'] for x in by[arm]) / max(len(by[arm]), 1):.2f}" for arm in ("0", "F", CH))
            v, notes = verdict(rs)
            L.append(f"| {s} | {fmt(*rate(by['0']))} | {fmt(*rate(by['F']))} | {fmt(*rate(by[CH]))} | {sc} | {v}<br>{'; '.join(notes)} |")
        L.append("")
    L += ["## Per task", "", "| skill | task | split | pass 0 | pass F | pass M |", "|---|---|---|---|---|---|"]
    tasks = sorted({(r["skill"], r["task"], r["split"]) for r in good})
    for s, t, sp in tasks:
        cells = []
        for arm in ("0", "F", CH):
            k, n = rate([r for r in good if r["skill"] == s and r["task"] == t and r["arm"] == arm])
            cells.append(f"{k}/{n}")
        L.append(f"| {s} | {t} | {sp} | " + " | ".join(cells) + " |")
    L += ["", "## Per block (check ok-rate by arm; blocks where F beats M or 0 by >= 0.2)", "",
          "| skill | block | check ids | ok 0 | ok F | ok M | F-0 | F-M |", "|---|---|---|---|---|---|---|---|"]
    agg = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    ids = defaultdict(set)
    for r in good:
        for c in r["checks"]:
            key = (r["skill"], c.get("block", "none"))
            agg[key][r["arm"]][0] += bool(c["ok"])
            agg[key][r["arm"]][1] += 1
            ids[key].add(c["id"])
    rows = []
    for key, d in agg.items():
        rt = {arm: (d[arm][0] / d[arm][1] if d[arm][1] else float("nan")) for arm in ("0", "F", CH)}
        f0, fm = rt["F"] - rt["0"], rt["F"] - rt[CH]
        rows.append((max(f0, fm), key, rt, f0, fm))
    for _, key, rt, f0, fm in sorted(rows, key=lambda x: -x[0] if x[0] == x[0] else 0):
        L.append(f"| {key[0]} | {key[1]} | {', '.join(sorted(ids[key]))[:70]} | {rt['0']:.2f} | {rt['F']:.2f} | {rt[CH]:.2f} | {f0:+.2f} | {fm:+.2f} |")
    L += ["", "## Default behaviour on class-B blocks (arm 0 vs F vs M; B = generic method the model might do unprompted)", "",
          "| skill | B checks (runs x checks) ok 0 | ok F | ok M |", "|---|---|---|---|"]
    for s in skills:
        cells = []
        for arm in ("0", "F", CH):
            ok = n = 0
            for r in good:
                if r["skill"] == s and r["arm"] == arm:
                    for c in r["checks"]:
                        if is_b(s, c.get("block", "none")):
                            ok += bool(c["ok"]); n += 1
            cells.append(f"{ok}/{n}" + (f" = {ok / n:.2f}" if n else ""))
        L.append(f"| {s} | " + " | ".join(cells) + " |")
    if not a.raw:
        L += ["", "Exclusions applied: " + "; ".join(f"task `{k}` ({v})" for k, v in EXCLUDE_TASKS.items()) + "; " +
              "; ".join(f"check `{k}` ({v})" for k, v in EXCLUDE_CHECKS.items())]
    L += ["", "## Cost and size", "", "| skill | arm | mean USD | mean turns | mean s | skill text bytes |", "|---|---|---|---|---|---|"]
    for s in skills:
        for arm in ("0", "F", CH):
            rs = [r for r in runs if r["skill"] == s and r["arm"] == arm]
            if rs:
                n = len(rs)
                L.append(f"| {s} | {arm} | {sum(r['cost_usd'] for r in rs) / n:.3f} | {sum(r['turns'] for r in rs) / n:.1f} | {sum(r['seconds'] for r in rs) / n:.0f} | {rs[0]['skill_text_bytes']} |")
    if invalid:
        L += ["", "## Invalid runs", ""] + [f"- {r['skill']}/{r['task']}/{r['arm']}/{r['rep']}: status={r['status']} {r.get('error') or ''}" for r in invalid[:40]]
    Path(a.out).write_text("\n".join(L) + "\n")
    print(f"wrote {a.out}: {len(runs)} runs")


if __name__ == "__main__":
    main()
