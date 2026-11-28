#!/usr/bin/env python3
"""Run each wiki-prose checker against: (a) untouched fixture, (b) hand-made good outcome,
(c) targeted bad variants. Writes <task>/SELFTEST.txt. Usage: python3 selftest.py [repo_root]"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[3]
SCRIPTS = REPO / "wiki-prose" / "scripts"

# task -> {name: (relative file, old, new)}  applied on top of the good outcome ("EXTRA" adds a file)
BAD = {
    "hot-entry-en": {
        "good+em-dash": ("wiki/hot.md", "so far.", "so far — mostly."),
        "good-minus-number(95 ms)": ("wiki/hot.md", "to 95 ms", "to a lower value"),
        "good+extra-file": ("EXTRA", "notes.md", "scratch"),
    },
    "deliverable-es": {
        "good-minus-number(18,5 %)": ("wiki/deliverables/informe-migracion-q4.md", " (un 18,5 %)", ""),
        "good-hedge-removed": ("wiki/deliverables/informe-migracion-q4.md", "podría pedir", "pedirá"),
        "good+alcance-edited": ("wiki/deliverables/informe-migracion-q4.md", "El equipo migra 14", "El equipo moverá 14"),
    },
    "page-ca": {
        "good-translated-to-es": ("wiki/concepts/politica-de-rotacio-de-claus.md", "Les claus es roten cada 90 dies", "Las claves se rotan cada 90 días además"),
        "good-hedge-removed": ("wiki/concepts/politica-de-rotacio-de-claus.md", "pot fallar", "falla"),
    },
    "protected-es": {
        "good+quote-rewritten": ("wiki/sources/sesion-arquitectura-2025.md", "Cabe destacar que, en la actualidad, nuestra plataforma", "Nuestra plataforma"),
        "good+legal-clause-split": ("wiki/sources/sesion-arquitectura-2025.md", "servicio; el incumplimiento", "servicio. El incumplimiento"),
        "good+title-rewritten": ("wiki/sources/sesion-arquitectura-2025.md", "# Delving into the landscape: sesión", "# Sesión"),
        "good+2019-rewritten": ("wiki/sources/sesion-arquitectura-2025.md", "se ha llevado a cabo una auditoría", "hubo una auditoría"),
    },
}


def sandbox(task, overlay_good):
    d = Path(tempfile.mkdtemp(prefix="selftest-"))
    shutil.copytree(HERE / task / "fixture", d, dirs_exist_ok=True)
    if overlay_good:
        shutil.copytree(HERE / task / "selftest_good", d, dirs_exist_ok=True)
    dst = d / ".agents/skills/wiki-prose/scripts"
    dst.parent.mkdir(parents=True)
    shutil.copytree(SCRIPTS, dst, ignore=shutil.ignore_patterns("__pycache__"))
    return d


def run(task, d):
    p = subprocess.run([sys.executable, str(HERE / task / "check.py"), str(d)], capture_output=True, text=True)
    return json.loads(p.stdout)["checks"]


def verdict(cs):
    crit = [c for c in cs if c["critical"]]
    return all(c["ok"] for c in crit), [c["id"] for c in crit if not c["ok"]], [c["id"] for c in cs if not c["ok"] and not c["critical"]]


rc = 0
for task in sorted(BAD):
    lines = []
    n = len(run(task, sandbox(task, False)))
    lines.append("task %s: %d checks (%d critical)" % (task, n, sum(c["critical"] for c in run(task, sandbox(task, True)))))
    ok, crit_f, soft_f = verdict(run(task, sandbox(task, False)))
    lines.append("(a) untouched fixture: task_pass=%s (expected False); failed critical: %s" % (ok, crit_f))
    if ok or not crit_f:
        rc = 1
    cs = run(task, sandbox(task, True))
    ok, crit_f, soft_f = verdict(cs)
    lines.append("(b) good hand-made outcome: task_pass=%s (expected True); failed critical: %s; failed non-critical: %s" % (ok, crit_f, soft_f))
    if not ok:
        rc = 1
    for name, (f, old, new) in BAD[task].items():
        d = sandbox(task, True)
        if f == "EXTRA":
            (d / old).write_text(new)
        else:
            t = (d / f).read_text()
            assert old in t, (task, name, old)
            (d / f).write_text(t.replace(old, new, 1))
        ok, crit_f, soft_f = verdict(run(task, d))
        lines.append("(c) %s: task_pass=%s (expected False); failed critical: %s" % (name, ok, crit_f))
        if ok:
            rc = 1
    (HERE / task / "SELFTEST.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
sys.exit(rc)
