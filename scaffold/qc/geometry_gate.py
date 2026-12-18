#!/usr/bin/env python3
"""
The geometry gate for HyperFrames — the same gate contract as the other three
BITS skills (safe area, portrait content box, action rail, read line,
title-safe, cap height, collision).

    python3 qc/geometry_gate.py                 # 9 samples across the film
    python3 qc/geometry_gate.py --samples 15
    python3 qc/geometry_gate.py --report        # findings never fail

`npx hyperframes check` already lints and measures one composition; this script
exists for parity with `bits-motion/qc/geometry_gate.py`,
`bits-remotion/scaffold/qc/geometry-gate.mjs` and
`bits-bang-motion/qc/geometry_gate.py`, and for samples `check` does not take.

Reads `[data-qc]` leaf elements, the glyph box via `Range.selectNodeContents`
(not the element box), roles: display/readable/caption are readable; deco /
background / bleed may bleed past the portrait box but keep the 4% edge.
Collision = coverage of the smaller glyph box > 2%, identical boxes skipped.

Constants mirror qc/safe_band.py and GUIDE.md §2. Cap height uses the
`capRatio` table in js/type-presets.mjs, fallback 0.72.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description="hyperframes geometry gate")
ap.add_argument("--samples", type=int, default=9)
ap.add_argument("--report", action="store_true")
a = ap.parse_args()

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
PRESETS = ROOT / "js" / "type-presets.mjs"

if not INDEX.exists():
    sys.exit("missing index.html")

html = INDEX.read_text()
m = re.search(r'data-duration="([0-9.]+)"', html)
if not m:
    sys.exit("index.html has no root data-duration")
DUR = float(m.group(1))
W = (
    float(re.search(r'data-width="([0-9.]+)"', html).group(1))
    if re.search(r'data-width="([0-9.]+)"', html)
    else 1080.0
)
H = (
    float(re.search(r'data-height="([0-9.]+)"', html).group(1))
    if re.search(r'data-height="([0-9.]+)"', html)
    else 1920.0
)
samples = a.samples
times = [round((i / (samples + 1)) * DUR, 3) for i in range(1, samples + 1)]

CAP_RATIO = {}
if PRESETS.exists():
    s = PRESETS.read_text()
    for block in re.findall(r"capRatio:\s*\{([^}]*)\}", s, re.S):
        for entry in block.split(","):
            if ":" not in entry:
                continue
            k, v = entry.split(":", 1)
            try:
                CAP_RATIO[k.strip().strip("'\"")] = float(v.strip())
            except ValueError:
                pass
CAP_RATIO.setdefault("DejaVu Sans", 0.73)
CAP_RATIO.setdefault("Inter", 0.72)

SAFE = {
    "edge": 0.04,
    "portrait": {
        "top": 0.13,
        "bottom": 0.20,
        "left": 0.05,
        "right": 0.05,
        "readBottom": 0.28,
    },
    "rail": {"fromY": 0.55, "insetRight": 0.12},
    "readEdge": 0.10,
}
READABLE = {"display", "readable", "caption"}
DECO = {"deco", "background", "bleed"}
PORTRAIT = H > W
SHORT = min(W, H)

SCRIPT = r"""
const fs = require('node:fs');
const {execSync} = require('node:child_process');
const path = require('node:path');
function findChrome() {
  if (process.env.HYPERFRAMES_BROWSER_PATH) return process.env.HYPERFRAMES_BROWSER_PATH;
  const root = path.join(process.env.HOME, '.cache/hyperframes/chrome');
  if (!fs.existsSync(root)) return null;
  const stack = [root];
  while (stack.length) {
    const dir = stack.pop();
    for (const e of fs.readdirSync(dir, {withFileTypes: true})) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) stack.push(p);
      else if (e.name === 'chrome-headless-shell' && fs.statSync(p).size > 1e6) return p;
    }
  }
  return null;
}
const exe = findChrome();
if (!exe) { console.error('no browser; run: npx hyperframes browser ensure'); process.exit(2); }
let puppeteer;
const bases = [path.join(process.cwd(), 'node_modules')];
try { bases.push(execSync('npm root -g', {encoding: 'utf8'}).trim()); } catch (e) {}
const home = process.env.HOME || '';
for (const extra of [path.join(home, '.npm', '_npx')]) {
  if (fs.existsSync(extra)) for (const e of fs.readdirSync(extra, {withFileTypes: true})) {
    if (e.isDirectory()) bases.push(path.join(extra, e.name, 'node_modules'));
  }
}
for (const base of bases) {
  try { puppeteer = require(require.resolve('puppeteer-core', {paths: [base]})); break; } catch (e) {}
}
if (!puppeteer) {
  console.error('puppeteer-core not found. Install it in the project:\n  npm install --no-save puppeteer-core');
  process.exit(2);
}
(async () => {
  const req = JSON.parse(fs.readFileSync(0, 'utf8'));
  const browser = await puppeteer.launch({
    executablePath: exe,
    args: ['--no-sandbox', '--disable-gpu', '--allow-file-access-from-files'],
    headless: true,
  });
  const page = await browser.newPage();
  await page.setViewport({width: req.W, height: req.H});
  await page.goto('file://' + req.composition, {waitUntil: 'networkidle0'});
  await page.waitForFunction(
    () => window.__timelines && Object.keys(window.__timelines).length > 0,
    {timeout: 20000});
  await page.evaluate(() => document.fonts.ready);
  const out = [];
  for (const t of req.times) {
    const boxes = await page.evaluate((tt) => {
      Object.keys(window.__timelines).forEach((n) => window.__timelines[n].totalTime(tt, false));
      const inWindow = (el) => {
        let node = el;
        while (node && node !== document.body) {
          const dd = node.dataset && node.dataset.duration;
          if (dd !== undefined) {
            const start = node.dataset.start === undefined ? 0 : parseFloat(node.dataset.start);
            if (!(tt >= start && tt < start + parseFloat(dd))) return false;
          }
          node = node.parentElement;
        }
        return true;
      };
      const res = [];
      document.querySelectorAll('[data-qc]').forEach((el) => {
        if (el.children.length) return;
        const text = (el.textContent || '').trim();
        if (!text) return;
        if (!inWindow(el)) return;
        let op = 1, node = el;
        while (node && node !== document.body) {
          const cs = getComputedStyle(node);
          op *= parseFloat(cs.opacity || '1');
          if (cs.visibility === 'hidden' || cs.display === 'none') op = 0;
          node = node.parentElement;
        }
        if (op <= 0.05) return;
        let g = el.getBoundingClientRect();
        try {
          const range = document.createRange();
          range.selectNodeContents(el);
          const rb = range.getBoundingClientRect();
          if (rb.width) g = rb;
        } catch (e) {}
        const cs = getComputedStyle(el);
        res.push({
          text, role: el.dataset.qc,
          x: g.left, y: g.top, w: g.width, h: g.height,
          fontSize: parseFloat(cs.fontSize),
          family: cs.fontFamily.split(',')[0].replace(/["']/g, '').trim(),
        });
      });
      return res;
    }, t);
    out.push({t, boxes});
  }
  await browser.close();
  console.log(JSON.stringify(out));
})();
"""

request = json.dumps(
    {"composition": str(INDEX), "times": times, "W": W, "H": H}
).encode()
result = subprocess.run(
    ["node", "-e", SCRIPT], input=request, capture_output=True, cwd=ROOT
)
if result.returncode != 0:
    sys.exit(result.stderr.decode()[:2000])
data = json.loads(result.stdout.decode())

findings = []
P = SAFE["portrait"]
box = {
    "x0": round(W * P["left"]),
    "x1": round(W * (1 - P["right"])),
    "y0": round(H * P["top"]),
    "y1": round(H * (1 - P["bottom"])),
    "read_y1": round(H * (1 - P["readBottom"])),
    "rail_y": round(H * SAFE["rail"]["fromY"]),
    "rail_x1": round(W * (1 - SAFE["rail"]["insetRight"])),
}
EPS = 0.5

for frame in data:
    t = frame["t"]
    boxes = [b for b in frame["boxes"] if b["w"] > 0 and b["h"] > 0]
    for b in boxes:
        x0, y0 = b["x"], b["y"]
        x1, y1 = x0 + b["w"], y0 + b["h"]
        label = b["text"][:42]
        if (
            x0 < W * SAFE["edge"]
            or x1 > W * (1 - SAFE["edge"])
            or y0 < H * SAFE["edge"]
            or y1 > H * (1 - SAFE["edge"])
        ):
            findings.append(
                f't={t:.1f}s safe-area: "{label}" box {round(x0)},{round(y0)} {round(b["w"])}x{round(b["h"])}'
            )
        if b["role"] in DECO:
            continue
        if PORTRAIT:
            over = []
            if y0 < box["y0"] - EPS:
                over.append(f"top 13% (y {box['y0']})")
            if y1 > box["y1"] + EPS:
                over.append(f"bottom 20% (y {box['y1']})")
            if x0 < box["x0"] - EPS:
                over.append(f"left 5% (x {box['x0']})")
            if x1 > box["x1"] + EPS:
                over.append(f"right 5% (x {box['x1']})")
            if over:
                findings.append(
                    f't={t:.1f}s safe-box: "{label}" crosses {", ".join(over)} of the portrait box'
                )
            if y1 > box["rail_y"] and x1 > box["rail_x1"] + EPS:
                findings.append(
                    f't={t:.1f}s action-rail: "{label}" right edge {round(x1)} passes x {box["rail_x1"]} '
                    f"below y {box['rail_y']} (like/comment/share sit there)"
                )
            if b["role"] in READABLE and y1 > box["read_y1"] + EPS:
                findings.append(
                    f't={t:.1f}s read-band: "{label}" bottom {round(y1)} is below the 28% read line ({box["read_y1"]})'
                )
        else:
            if (
                y0 < H * SAFE["readEdge"]
                or y1 > H * (1 - SAFE["readEdge"])
                or x0 < W * SAFE["readEdge"]
                or x1 > W * (1 - SAFE["readEdge"])
            ):
                findings.append(
                    f't={t:.1f}s title-safe: "{label}" is outside the {round(SAFE["readEdge"] * 100)}% title-safe box'
                )
        ratio = CAP_RATIO.get(b["family"], 0.72)
        cap_px = b["fontSize"] * ratio
        need = 0.04 if b["role"] == "display" else 0.025
        if cap_px < SHORT * need:
            findings.append(
                f't={t:.1f}s cap-height: "{label}" {cap_px:.0f}px < {SHORT * need:.0f}px '
                f"({need * 100:.0f}% of {SHORT:.0f})"
            )
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            A, B = boxes[i], boxes[j]
            if (
                A["x"] == B["x"]
                and A["y"] == B["y"]
                and A["w"] == B["w"]
                and A["h"] == B["h"]
            ):
                continue
            ix = max(0, min(A["x"] + A["w"], B["x"] + B["w"]) - max(A["x"], B["x"]))
            iy = max(0, min(A["y"] + A["h"], B["y"] + B["h"]) - max(A["y"], B["y"]))
            if ix * iy <= 0:
                continue
            smaller = min(A["w"] * A["h"], B["w"] * B["h"])
            if smaller <= 0:
                continue
            cover = (ix * iy) / smaller
            if cover > 0.02:
                findings.append(
                    f't={t:.1f}s collision: "{A["text"][:30]}" / "{B["text"][:30]}" cover {cover * 100:.0f}%'
                )

uniq = list(dict.fromkeys(findings))
head = (
    f"geometry gate: {samples} samples, {W:.0f}x{H:.0f} "
    f"({'portrait' if PORTRAIT else 'landscape'}), edge {SAFE['edge']}, "
    + (
        f"portrait box x {box['x0']}..{box['x1']} y {box['y0']}..{box['y1']}, read line {box['read_y1']}, "
        f"rail x {box['rail_x1']} below y {box['rail_y']}"
        if PORTRAIT
        else f"title-safe {SAFE['readEdge']}"
    )
)
print(head)
if uniq:
    print("\n".join(uniq))
    if not a.report:
        sys.exit(1)
    print("(--report: findings printed, exit 0)")
else:
    print("geometry gate OK")
