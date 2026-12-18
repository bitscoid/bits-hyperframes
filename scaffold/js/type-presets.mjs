/**
 * Type presets — the register is chosen from the topic, and the build refuses to
 * run until it is.
 *
 * Why this file exists: the scaffold used to hardcode one pairing, so every film
 * from it used that pairing no matter the topic. A list of options does not
 * change behaviour; a required choice with a failing gate does.
 *
 * Two readers: `qc/type_gate.py`, which also cross-checks this table against the
 * copy in `js/apply-type-preset.js`, and that copy itself, which sets the CSS
 * variables before the timeline is built. `qc/type_gate.py` fails on an unset
 * key, on a missing or mismatched capRatio, and on the two tables drifting.
 * A repeat in the same folder is only a note: a rerun is the normal case.
 *
 * `capRatio` is the cap height as a fraction of font size, per family. It turns
 * a target cap height (GUIDE §2: 4% / 2.5% of the short side) into a font size:
 * size = target_cap_px / capRatio. It is data, not an engine setting — motion,
 * remotion and bang-motion carry the same eight registers with the same ratios.
 *
 * Every family name here is the name the font declares, not the file name:
 * 'Baloo 2', not 'Baloo2'; 'Space Grotesk', not 'SpaceGrotesk'. A mismatch loads
 * the file under a name no CSS rule asks for and the film renders in a fallback
 * with no error anywhere.
 */

export const PRESETS = {
  'playful-rounded': {
    display: 'Fredoka',
    displayWeight: 600,
    meta: 'JetBrains Mono',
    metaWeight: 500,
    accent: 'Caveat',
    accentWeight: 700,
    capRatio: {
      'Fredoka': 0.71,
      'JetBrains Mono': 0.73,
      'Caveat': 0.66,
    },
    when: 'a light or friendly topic: food, habits, kids, everyday science',
  },
  'playful-bold': {
    display: 'Baloo 2',
    displayWeight: 700,
    meta: 'Nunito',
    metaWeight: 700,
    accent: 'Patrick Hand',
    accentWeight: 400,
    capRatio: {
      'Baloo 2': 0.69,
      'Nunito': 0.71,
      'Patrick Hand': 0.68,
    },
    when: 'an energetic topic that still wants warmth: fitness, productivity, how-to',
  },
  'poster-display': {
    display: 'Shrikhand',
    displayWeight: 400,
    meta: 'Poppins',
    metaWeight: 600,
    accent: 'Caveat',
    accentWeight: 700,
    capRatio: {
      'Shrikhand': 0.70,
      'Poppins': 0.70,
      'Caveat': 0.66,
    },
    when: 'a culture, music or opinion piece where the headline is the design',
  },
  editorial: {
    display: 'Fraunces',
    displayWeight: 700,
    meta: 'JetBrains Mono',
    metaWeight: 500,
    accent: 'Caveat',
    accentWeight: 700,
    capRatio: {
      'Fraunces': 0.70,
      'JetBrains Mono': 0.73,
      'Caveat': 0.66,
    },
    when: 'an essay, history or analysis: the voice is written, not spoken',
  },
  archival: {
    display: 'Libre Caslon Text',
    displayWeight: 700,
    meta: 'Space Mono',
    metaWeight: 700,
    accent: 'Kalam',
    accentWeight: 700,
    capRatio: {
      'Libre Caslon Text': 0.68,
      'Space Mono': 0.71,
      'Kalam': 0.68,
    },
    when: 'financial, legal or historical material that must feel sourced',
  },
  'kinetic-impact': {
    display: 'Anton',
    displayWeight: 400,
    meta: 'JetBrains Mono',
    metaWeight: 500,
    accent: 'Caveat',
    accentWeight: 700,
    capRatio: {
      'Anton': 0.73,
      'JetBrains Mono': 0.73,
      'Caveat': 0.66,
    },
    when: 'a statistic, a record, a hook — the number is the argument',
  },
  technical: {
    display: 'Space Grotesk',
    displayWeight: 700,
    meta: 'IBM Plex Mono',
    metaWeight: 500,
    accent: 'Kalam',
    accentWeight: 700,
    capRatio: {
      'Space Grotesk': 0.72,
      'IBM Plex Mono': 0.72,
      'Kalam': 0.68,
    },
    when: 'systems, code, data or infrastructure: precision over warmth',
  },
  handwritten: {
    display: 'Caveat',
    displayWeight: 700,
    meta: 'Nunito',
    metaWeight: 600,
    accent: 'Indie Flower',
    accentWeight: 400,
    capRatio: {
      'Caveat': 0.66,
      'Nunito': 0.71,
      'Indie Flower': 0.68,
    },
    when: 'a first-person or reflective piece where the voice is a person, not a brand',
  },
};