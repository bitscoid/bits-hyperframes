# Premium 3D recipe — HyperFrames

Read this before building a 3D beat. It is the built-in house recipe for a polished,
expensive-looking Three.js scene: restrained palette, real PBR materials, studio
lighting, subtle post-processing and a slow camera. It is a starting point, not a
template — geometry, palette and camera come from the topic and the approved visual
direction (§14 of `bits-video-produksi: references/aturan-bersama.md`).

Three.js is required on every film (`qc/three_gate.py`); this recipe is how to make
that required scene look premium instead of like a toy viewport.

## 1. When 3D earns its place

Use 3D for a hero object, product form, title stage, material/metaphor beat or one
special moment in a film. Do not put every beat in 3D; a 3D beat next to typographic
and 2D beats is what makes it feel like the expensive moment. One strong object with
a slow camera beats five spinning primitives.

## 2. Look recipe

### Palette and contrast
- 60–30–10: one deep neutral base (near-black is not mandatory; warm stone, ink blue,
  forest, cream studio also work), one material colour, one accent for the hero.
- Keep saturation low except the hero; a single accent colour carried by light or
  material reads more expensive than many colours.
- Text sits on a calm area of the frame, not over the busiest specular highlight.

### Materials (PBR is what makes it read as real)
Use `MeshPhysicalMaterial` (or `MeshStandardMaterial` where physical extras are
unnecessary). Starting ranges:
| Material | metalness | roughness | Extras |
|---|---|---|---|
| Brushed metal / champagne gold | 0.85–1.0 | 0.22–0.38 | clearcoat 0.4–0.7 if coated |
| Polished chrome / lacquer | 0.9–1.0 | 0.08–0.18 | clearcoat 0.7–1, clearcoatRoughness 0.05–0.15 |
| Glass / crystal | 0 | 0.04–0.12 | `transmission` 0.85–0.95, `ior` 1.45–1.55, `thickness` 0.4–1.2 |
| Ceramic / matte plastic | 0 | 0.35–0.55 | clearcoat 0.2–0.5 for glaze |
| Soft matte / fabric-like | 0 | 0.78–0.95 | avoid sharp specular |
Never set roughness 0 on everything (reads as cheap plastic). Bevel or round
geometry edges; sharp 90° edges look CG. Use subtle normal/roughness texture if the
surface is large on screen.

### Lighting and tone mapping
- Environment: a studio HDR/HDRI or `RoomEnvironment` processed with
  `PMREMGenerator` and assigned to `scene.environment` — reflections sell metal and
  glass much more than extra point lights.
- Three-light setup: large soft key (front-top), narrow rim/edge light behind
  (separates silhouette), low fill opposite. Warm key + cool rim (or reverse) gives
  the luxury look; keep intensities restrained.
- Renderer: `toneMapping = THREE.ACESFilmicToneMapping`,
  `toneMappingExposure` ≈ 0.95–1.15, `outputColorSpace = THREE.SRGBColorSpace`.
- Shadows: one shadow-casting light with soft map; add a soft contact shadow plate
  under the hero if it floats. Avoid hard black shadows.
- Background: a subtle gradient or ground with depth (not pure flat black); fog or a
  dim backdrop plane separates the hero from infinity.

### Post-processing (subtle, not a filter pile)
In order of usefulness: bloom (strength 0.15–0.35, threshold 0.75–0.9, radius
0.4–0.7), depth of field focused on the hero (aperture feel f/2.8–f/5.6 equivalent),
vignette 0.12–0.25, film grain 0.02–0.04, chromatic aberration ≤ 0.001. Skip or
halve any effect that fights the algorithm (heavy bloom + heavy CA reads cheap). If
post-processing is not installed, the material/lighting/environment recipe already
gets most of the look; add bloom only when the chosen engine supports it.

### Camera and motion
- Focal length feel: 35–50 mm equivalent (`fov` 32–48°); avoid wide-angle distortion
  on product-like objects.
- One slow move per beat: dolly-in 4–8% over the beat, orbit 1–3°/s, gentle float;
  ease with `power2.inOut` / `sine.inOut`; hold still at the end to let the viewer
  read. Cuts and moves land on the spoken word.
- Focus-pull/rack focus can mark a beat change; never multiple camera moves in one
  short beat.
- Everything is a pure function of time/frame (no `Date.now()`, no unseeded random).

### Composition and typography
- Hero occupies roughly 45–60% of the short side; leave calm negative space for DOM
  text. Text is DOM over the canvas (with `data-qc`), never baked into WebGL paint;
  give it a soft dark scrim or place it over a calm region.
- Keep at most one image/text focal point; do not centre a tiny 3D icon in a large
  empty frame.
- Add a subtle vignette/grain layer over both canvas and text if the page allows it.

## 3. Geometry and assets
- Prefer clean procedural geometry (rounded/beveled boxes, lathe, extruded curves,
  smooth icosahedron/torus) or a licensed GLB/GLTF model. Compress models (Draco /
  Meshopt) and keep a beat around 30k–120k triangles; merge materials where possible.
- Texture maps: 1K–2K; colour/albedo maps use sRGB, data maps (normal, roughness,
  metalness) stay linear. Reuse textures; dispose what is no longer needed.
- Real-world scale and consistent proportions; check silhouettes at 9:16 and 16:9.

## 4. Determinism, headless WebGL and performance
- Fixed renderer settings, fixed pixel ratio (1–2), `antialias: true`; DPR must not
  vary with the capture window or frames will differ between runs.
- Vendor Three.js locally (preferred for offline render) or load from a pinned CDN
  version; pin the same version in every project.
- Headless Chrome needs WebGL enabled: on Linux render with
  `--enable-gpu --use-gl=angle --enable-webgl --ignore-gpu-blocklist` (or the
  platform equivalent) and test one frame before a full render. If WebGL is
  unavailable, the `three_gate` still requires a real scene in the project — test on
  the target machine first; do not silently fall back to a static image for delivery.
- Keep frame rate at 30 fps and motion deterministic from the timeline; pause/seek
  must reproduce identical pixels. Capture waits for fonts and renderer readiness.
- Budget: one shadow-casting light, avoid >2–3 lights, reuse materials; if a beat
  renders slowly, lower mesh/texture resolution before dropping the look.

## 5. Sound and finish
- A premium 3D beat pairs with a soft sub-impact on the reveal and a low whoosh on a
  camera move; keep them under the voiceover and mix to the same loudness gate
  (`qc/cek.py`). Add light grain in the final grade so flat gradients do not band.

## 6. HyperFrames implementation
HyperFrames is plain `index.html` + GSAP + a Three.js module. Load Three.js from
`assets/vendor/three.module.js` (preferred for offline render) or a pinned CDN, then
create the renderer once and drive state from the GSAP timeline:

```html
<script type="module">
  import * as THREE from './assets/vendor/three.module.js';
  import { RoomEnvironment } from './assets/vendor/RoomEnvironment.js';

  const W = 1080, H = 1920;                       // match the root data-width/height
  const canvas = document.querySelector('#gl');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 100);
  camera.position.set(0, 0.1, 4.2);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  const key = new THREE.DirectionalLight(0xfff1dd, 4.0); key.position.set(3, 4, 5);
  const rim = new THREE.DirectionalLight(0x9cc8ff, 2.2); rim.position.set(-4, 1, -3);
  const fill = new THREE.HemisphereLight(0xffffff, 0x1a1a20, 0.45);
  scene.add(key, rim, fill);

  const hero = new THREE.Mesh(
    new THREE.TorusKnotGeometry(0.75, 0.23, 220, 28),
    new THREE.MeshPhysicalMaterial({ color: 0xd6b06a, metalness: 0.95, roughness: 0.24,
      clearcoat: 1, clearcoatRoughness: 0.12 })
  );
  scene.add(hero);

  // state driven by the GSAP timeline; never read Date.now()/Math.random()
  const state = { turn: 0, camZ: 4.2 };
  function render() {
    hero.rotation.set(0.35, state.turn, 0.08);
    camera.position.z = state.camZ;
    renderer.render(scene, camera);
  }
  // in the timeline: tl.to(state, { turn: 0.9, camZ: 3.9, duration: 4.2, ease: 'sine.inOut',
  //   onUpdate: render }, beatStart);  call render() on seek(0) too.
</script>
<canvas id="gl" width="1080" height="1920" style="position:absolute;inset:0"></canvas>
```

Text stays in DOM `.clip` elements with `data-qc` above the canvas. Add bloom/DOF
only if the render pipeline supports post-processing modules; otherwise rely on
PBR + environment + grading layers. Keep one `render()` path called by
`window.__timelines` seek and initial render so `hyperframes render` captures
identical frames.

## 7. Checklist before shipping a 3D beat
- [ ] One clear hero form born from the topic; not a pile of primitives.
- [ ] PBR material parameters chosen from the table; edges beveled/rounded.
- [ ] Studio environment/HDR active; 3-point lighting with rim; ACES tone mapping +
      sRGB output; exposure checked on a real frame.
- [ ] Post-processing subtle (or skipped); no cheap filter pile.
- [ ] Slow one-direction camera move; lands with the word; holds to read.
- [ ] Text is DOM over the canvas, readable at 9:16 and 16:9; contrast and safe box
      pass `qc/geometry_gate`.
- [ ] Three.js gate passes; scene deterministic; headless WebGL tested; render time
      and triangle/texture budget acceptable.
- [ ] Grain/vignette/audio finish applied; file still passes `qc/cek.py`.
