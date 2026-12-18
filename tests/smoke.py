#!/usr/bin/env python3
"""CI smoke test for bits-hyperframes: layout/audit checks, compile, gate fixtures."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAIL = []


def check(cond, msg):
    if not cond:
        FAIL.append(msg)


def run(cmd, cwd=None, expect=0):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    check(r.returncode == expect, f"{' '.join(map(str, cmd))} (cwd {cwd}) -> {r.returncode}, expected {expect}\n{r.stdout[-500:]}\n{r.stderr[-500:]}")
    return r


skill = (ROOT / "SKILL.md").read_text()
check(re.search(r"^name:\s*bits-hyperframes\s*$", skill, re.M), "frontmatter name")
check(re.search(r"^description:", skill, re.M), "frontmatter description")
docs = "\n".join(p.read_text() for p in ROOT.rglob("*.md") if ".git" not in p.parts)
for sec in ("§9", "§10", "§11", "§12", "§13", "§14"):
    check(re.search(r"aturan-bersama\.md`?\s*" + sec, docs), f"missing shared pointer {sec}")
check("pembagian-aturan.md" in docs, "missing pembagian-aturan pointer")
check("kinetic typography" in docs.lower() and "default" in docs.lower(), "kinetic typography default missing")
for stale in ("opener-konsep", "qc/repetition.py", "safe-band-check"):
    check(stale not in docs, f"stale reference present: {stale}")
for p in ROOT.rglob("*"):
    if not p.is_file() or ".git" in p.parts or "node_modules" in p.parts or p.suffix not in (".md", ".py", ".mjs", ".js", ".json"):
        continue
    if p.name == "smoke.py":
        continue
    t = p.read_text(errors="ignore")
    for bad in ("/root/", "/Users/", "/tmp/opencode"):
        check(bad not in t, f"absolute path {bad} in {p.relative_to(ROOT)}")

for f in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
    p = ROOT / f
    check(p.exists(), f"missing {f}")
    if p.exists():
        try:
            json.loads(p.read_text())
        except Exception as e:
            check(False, f"{f} invalid JSON: {e}")

for p in list((ROOT / "scaffold" / "qc").glob("*.py")) + list((ROOT / "scripts").glob("*.py")):
    run([sys.executable, "-m", "py_compile", str(p)])
for p in (ROOT / "scripts").glob("*.mjs"):
    run(["node", "--check", str(p)])

with tempfile.TemporaryDirectory() as td:
    d = Path(td) / "project"
    shutil.copytree(ROOT / "scaffold", d, ignore=shutil.ignore_patterns("node_modules", "work", "audio", "output"))
    (d / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    (d / "work").mkdir(exist_ok=True)
    for f in ("Quicksand", "Nunito", "PatrickHand"):
        (d / "assets" / "fonts" / f"{f}.ttf").write_bytes(b"x" * 2048)
    # scaffold ships empty preset + no Three.js: both gates must fail
    run([sys.executable, "qc/type_gate.py"], cwd=d, expect=1)
    run([sys.executable, "qc/three_gate.py"], cwd=d, expect=1)
    idx = d / "index.html"
    s = idx.read_text()
    s = s.replace("window.BITS_TYPE_PRESET = '';", "window.BITS_TYPE_PRESET = 'playful-bold';")
    s = s.replace("@font-face { font-family: 'Caveat';",
                  "@font-face { font-family: 'Quicksand'; src: url('assets/fonts/Quicksand.ttf') format('truetype'); font-weight: 700; font-display: block; }\n      @font-face { font-family: 'Nunito'; src: url('assets/fonts/Nunito.ttf') format('truetype'); font-weight: 700; font-display: block; }\n      @font-face { font-family: 'Patrick Hand'; src: url('assets/fonts/PatrickHand.ttf') format('truetype'); font-weight: 400; font-display: block; }\n      @font-face { font-family: 'Caveat';")
    s = s.replace("</body>", '<script type="module">import * as THREE from "./assets/vendor/three.module.js"; const r = new THREE.WebGLRenderer(); const sc = new THREE.Scene();</script>\n</body>')
    idx.write_text(s)
    run([sys.executable, "qc/type_gate.py"], cwd=d)
    run([sys.executable, "qc/three_gate.py"], cwd=d)

if FAIL:
    print("FAIL:")
    for f in FAIL:
        print(" -", f)
    sys.exit(1)
print("bits-hyperframes smoke OK")
