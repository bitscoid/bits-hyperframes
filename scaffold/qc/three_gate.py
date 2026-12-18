#!/usr/bin/env python3
"""
The Three.js gate for HyperFrames — every BITS browser-engine film must
actually render at least one Three.js scene.

    python3 qc/three_gate.py            # exits 1 on a finding
    python3 qc/three_gate.py --report   # print findings, exit 0

Fails on:
  1. no Three.js import/script reference in index.html, js/ or compositions/
     (three module/CDN/vendor script)
  2. no real THREE usage with a renderer/scene (`THREE.WebGLRenderer`,
     `THREE.Scene`, `THREE.PerspectiveCamera`) — a commented-out example or a
     bare import is not a scene

Comments are stripped before checking, so a commented snippet does not pass.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = "--report" in sys.argv

findings = []


def strip_comments(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"^[ \t]*//.*$", "", text, flags=re.M)
    return text


def project_texts():
    paths = []
    for rel in ("index.html",):
        p = ROOT / rel
        if p.exists():
            paths.append(p)
    for folder in ("js", "compositions"):
        d = ROOT / folder
        if d.exists():
            paths += [
                p
                for p in d.rglob("*")
                if p.is_file() and p.suffix in (".html", ".js", ".mjs", ".ts")
            ]
    paths += [
        p for p in ROOT.glob("*.js") if p.is_file() and p.name not in ("index.html",)
    ]
    return [
        (p.relative_to(ROOT), strip_comments(p.read_text(errors="replace")))
        for p in paths
    ]


texts = project_texts()
if not texts:
    sys.exit("missing index.html")

THREE_REF = re.compile(
    r"""from\s+['"]three['"]|require\(\s*['"]three['"]\s*\)|three(?:\.module)?(?:\.min)?\.js|three@|vendor/three""",
    re.I,
)
THREE_USE = re.compile(r"\bTHREE\.[A-Za-z]")
THREE_SCENE = re.compile(r"\bTHREE\.(WebGLRenderer|Scene|PerspectiveCamera)\b")

ref_hits = [name for name, text in texts if THREE_REF.search(text)]
use_hits = [name for name, text in texts if THREE_USE.search(text)]
scene_hits = [name for name, text in texts if THREE_SCENE.search(text)]

if not ref_hits:
    findings.append(
        "no Three.js reference found — add three (module/CDN/vendored) to index.html or js/"
    )
if not use_hits:
    findings.append(
        "no THREE.* usage found — Three.js must be rendered, not only imported"
    )
if not scene_hits:
    findings.append(
        "no THREE.WebGLRenderer / THREE.Scene / THREE.PerspectiveCamera found — build a real Three.js scene"
    )

if findings:
    print("\n".join(dict.fromkeys(findings)))
    if not REPORT:
        sys.exit(1)
    print("(--report: findings printed, exit 0)")
else:
    print("three gate OK")
