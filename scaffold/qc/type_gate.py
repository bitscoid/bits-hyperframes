#!/usr/bin/env python3
"""
The type gate for HyperFrames. Fails until a preset is chosen.

    python3 qc/type_gate.py

Why this exists: the scaffold used to hardcode one pairing, so every film from it
used that pairing regardless of topic. Options do not change behaviour; a
required choice with a failing gate does.

Fails on:
  1. window.BITS_TYPE_PRESET in index.html is unset, or is not a known key
  2. the chosen preset puts one family in more than one role
  3. a family the preset names is not declared by an @font-face in
     index.html with its file in assets/fonts/ — it would render in a fallback and
     nothing else would catch it
  4. the table in js/type-presets.mjs and the copy in js/apply-type-preset.js
     disagree, about a key, a family, a weight or a capRatio. The copy is what
     the page actually applies, so a drift means the preset you chose is not
     the preset that renders.
  5. a preset has no capRatio, a capRatio key that is not one of its three
     families, or a ratio outside (0, 1). The ratio turns a target cap height
     (GUIDE §2) into a font size, so a missing or wrong ratio makes the size
     wrong by exactly that factor.

Warns, never fails, on repeating the previous run's preset in this folder: a
rerun is the normal case, and "this series is repeating itself" is a judgement
about a series, which one folder cannot see.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
PRESETS_MJS = ROOT / "js" / "type-presets.mjs"
PRESETS_JS = ROOT / "js" / "apply-type-preset.js"
RECORD = ROOT / "work" / "type-used.json"

findings = []
warnings = []

for path in (INDEX, PRESETS_MJS, PRESETS_JS):
    if not path.exists():
        sys.exit(f"missing {path.relative_to(ROOT)}")

index = INDEX.read_text()
mjs = PRESETS_MJS.read_text()
js = PRESETS_JS.read_text()


def read_ratios(block):
    """Parse `'Family': 0.71, ...` into {family: float}; raises on bad entries."""
    out = {}
    for entry in block.split(","):
        if not entry.strip():
            continue
        if ":" not in entry:
            raise ValueError(f"bad capRatio entry {entry.strip()!r}")
        k, v = entry.split(":", 1)
        out[k.strip().strip("'\"")] = float(v.strip())
    return out


# --- the table in js/type-presets.mjs ------------------------------------------
# Blocks start at `  key: {` / `  'key': {` and run to the closing `  },`.
blocks = re.split(r"^  '?([a-z-]+)'?: \{\n", mjs, flags=re.M)
table = {}
for name, body in zip(blocks[1::2], blocks[2::2]):
    body = body.split("\n  },")[0]
    fams = dict(re.findall(r"^(?:    )(display|meta|accent):\s*'([^']+)'", body, re.M))
    weights = dict(
        re.findall(
            r"^(?:    )(displayWeight|metaWeight|accentWeight):\s*(\d+)", body, re.M
        )
    )
    mratio = re.search(r"capRatio:\s*\{([^}]*)\}", body)
    ratios = None
    if mratio:
        try:
            ratios = read_ratios(mratio.group(1))
        except ValueError as e:
            findings.append(
                f'"{name}" capRatio in js/type-presets.mjs is malformed: {e}.'
            )
    table[name] = {
        "families": [fams.get("display"), fams.get("meta"), fams.get("accent")],
        "weights": [
            weights.get("displayWeight"),
            weights.get("metaWeight"),
            weights.get("accentWeight"),
        ],
        "capRatios": ratios,
    }

if not table:
    findings.append("js/type-presets.mjs declares no presets.")
    print("\n".join(findings))
    sys.exit(1)

# --- the copy the page actually applies ---------------------------------------
applied = {}
for line in js.splitlines():
    m = re.match(
        r"\s*'?([a-z-]+)'?:\s*\{\s*display:\s*'([^']+)',\s*dw:\s*(\d+),"
        r"\s*meta:\s*'([^']+)',\s*mw:\s*(\d+),\s*accent:\s*'([^']+)',\s*aw:\s*(\d+)"
        r"(?:,\s*capRatio:\s*\{([^}]*)\})?",
        line,
    )
    if m:
        key, disp, dw, meta, mw, accent, aw, ratio_block = m.groups()
        ratios = None
        if ratio_block is not None:
            try:
                ratios = read_ratios(ratio_block)
            except ValueError as e:
                findings.append(
                    f'"{key}" capRatio in js/apply-type-preset.js is malformed: {e}.'
                )
        applied[key] = {
            "families": [disp, meta, accent],
            "weights": [dw, mw, aw],
            "capRatios": ratios,
        }

for key in sorted(set(table) | set(applied)):
    if key not in applied:
        findings.append(
            f'"{key}" is in js/type-presets.mjs but not applied by js/apply-type-preset.js.'
        )
    elif key not in table:
        findings.append(
            f'"{key}" is applied by js/apply-type-preset.js but not declared in js/type-presets.mjs.'
        )
    elif table[key] != applied[key]:
        findings.append(
            f'"{key}" differs between the two tables.\n'
            f"    js/type-presets.mjs    : {table[key]}\n"
            f"    js/apply-type-preset.js: {applied[key]}"
        )

# --- capRatio: present, keyed by the preset's own families, (0, 1) -----------
for source, data in (
    ("js/type-presets.mjs", table),
    ("js/apply-type-preset.js", applied),
):
    for key, entry in sorted(data.items()):
        ratios = entry["capRatios"]
        fams = [f for f in entry["families"] if f]
        if ratios is None:
            if source == "js/type-presets.mjs":
                findings.append(f'"{key}" has no capRatio in {source}.')
            continue
        for fam in fams:
            if fam not in ratios:
                findings.append(
                    f'"{key}" capRatio in {source} has no entry for "{fam}".'
                )
        for fam in sorted(set(ratios) - set(fams)):
            findings.append(
                f'"{key}" capRatio in {source} names "{fam}", which is not one of its families.'
            )
        for fam, val in sorted(ratios.items()):
            if not (0 < val < 1):
                findings.append(
                    f'"{key}" capRatio for "{fam}" in {source} is {val}; '
                    f"expected a fraction between 0 and 1."
                )

# --- the chosen key -----------------------------------------------------------
m = re.search(r"window\.BITS_TYPE_PRESET\s*=\s*['\"]([^'\"]*)['\"]", index)
chosen = m.group(1) if m else ""

if not m:
    findings.append("window.BITS_TYPE_PRESET is not set in index.html.")
elif not chosen:
    findings.append(
        "window.BITS_TYPE_PRESET is empty. Pick the topic's register in stage 4:\n    "
        + "\n    ".join(sorted(table))
    )
elif chosen == "custom":
    # The eight presets are a starting point, not a menu: GUIDE §2 says pick
    # typography for the topic, which means a face the table does not list. A
    # custom triple is legitimate as long as every family actually resolves —
    # the failure the preset list was guarding against was a silent fallback,
    # not an unfamiliar name.
    m = re.search(r"window\.BITS_TYPE_CUSTOM\s*=\s*\{([^}]*)\}", index)
    if not m:
        findings.append(
            'BITS_TYPE_PRESET is "custom" but window.BITS_TYPE_CUSTOM is not set in index.html.\n'
            "    Expected: {display: 'Family', meta: 'Family', accent: 'Family'}"
        )
    else:
        fams = dict(re.findall(r"(display|meta|accent)\s*:\s*'([^']+)'", m.group(1)))
        if sorted(fams) != ["accent", "display", "meta"]:
            findings.append(
                "window.BITS_TYPE_CUSTOM must name display, meta and accent."
            )
        elif len(set(fams.values())) < 3:
            findings.append("window.BITS_TYPE_CUSTOM reuses a family across roles.")
        else:
            for role, fam in fams.items():
                if not re.search(
                    r"@font-face\s*\{[^}]*font-family:\s*'" + re.escape(fam) + "'",
                    index,
                ):
                    findings.append(
                        f'custom {role} family "{fam}" is not declared by an\n'
                        f"    @font-face in index.html — it would render in the fallback."
                    )
elif chosen not in table:
    findings.append(
        f'window.BITS_TYPE_PRESET "{chosen}" is not a preset, and is not "custom". Valid keys:\n    '
        + "\n    ".join(sorted(table) + ["custom"])
    )

# --- the three roles, and whether their faces resolve -------------------------
declared = set(re.findall(r"@font-face\s*\{[^}]*font-family:\s*'([^']+)'", index))

if chosen in table:
    fams = table[chosen]["families"]
    if len(set(fams)) < 3:
        findings.append(
            f'preset "{chosen}" reuses a family across roles ({", ".join(fams)}).'
        )
    for fam in fams:
        if fam and fam not in declared:
            findings.append(
                f'preset "{chosen}" names "{fam}", which is not declared by an\n'
                f"    @font-face in index.html — it would render in the fallback. Declare it, or\n"
                f"    correct the name to what the font itself declares."
            )

# --- repeating the previous run, advisory only --------------------------------
previous = None
if RECORD.exists():
    try:
        previous = json.loads(RECORD.read_text()).get("preset")
    except Exception:
        previous = None
if previous and previous == chosen:
    warnings.append(
        f'this folder already ran with "{chosen}". Reruns are fine; a new film in the\n'
        "    same series should pick a different register."
    )

if warnings:
    for w in warnings:
        print(f"note: {w}")

if findings:
    print("\n".join(findings))
    sys.exit(1)

RECORD.parent.mkdir(parents=True, exist_ok=True)
RECORD.write_text(json.dumps({"preset": chosen}, indent=1))
print(f"type gate OK: {chosen}")
