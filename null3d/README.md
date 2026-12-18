# Any Water — null3D

The live ocean from the Three.js viewer, running on the [null3D](https://github.com/null3d-engine/null3d) engine. It keeps the same four-cascade FFT simulation, surface shading, sky, spray, camera buoyancy, splash and presets as `web/fft.js`, with the preset values read from the repository's [profiles.json](../profiles.json).

## Run

Requires Node.js 20.19 or newer (or 22.12 or newer) and Chrome or Edge with WebGPU or WebGL 2. Install the engine tools inside this folder:

```sh
cd null3d
npm ci
npm run dev
```

For the production files in `out/null3d` and a local preview:

```sh
npm run build
npm run preview
```

The page needs a server because the sketch runs in a worker thread, which requires cross-origin isolation headers. Opening `index.html` directly from disk does not work. Vite's dev and preview servers add the headers through `@null3d/vite-plugin`.

## Layout

- `index.html` — the same header, footer and controls as `web/viewer.html`.
- `src/page.ts` — the page side: starts the engine, draws the preset buttons and forwards input to the sketch.
- `src/sketch.ts` — the scene, simulation passes, camera, probe readback and interface messages.
- `src/shaders/` — the WGSL shaders. The `.comp.wgsl` files are the WebGPU compute passes and the `.frag.wgsl` files are their WebGL2 full-screen fallbacks. `surface.wgsl`, `particles.wgsl` and `skySphere.wgsl` draw the ocean.
- `shaders.list` — the shader permutation words the page draws with. The production build copies only those builds from `@null3d/engine`; without the list it would copy every engine shader, thousands of files and several gigabytes. After changing what a material or pass draws, record the list again from this folder:

```sh
npx @null3d/cli shaders record --live / --out shaders.list --replace
npx @null3d/cli shaders verify
```

## Checks

Run these from the repository root after installing the root dependencies (`npm ci`) and building this folder:

```sh
node tests/null3d.cjs
node tests/null3d-parity.cjs
node null3d/bench.mjs 1280 720 8
```

`tests/null3d.cjs` drives the controls, splash, mobile layout and WebGL 2 fallback. `tests/null3d-parity.cjs` renders a fixed 2048 × 858 frame at simulation time 64.1 s and the same camera pose in the Three.js and null3D pages and compares the pixels. The Three.js page's existing `?capture` mode and the null3D page's `?capture` mode drive that check; normal visits are unaffected. The measured differences are stored in [verification/null3d.json](../verification/null3d.json): about 4.3 out of 255 mean per channel on WebGPU and 6.0 on WebGL 2. The WebGL 2 fallback keeps no fold history, so its foam settles at once instead of lingering after a crest passes; WebGPU keeps the history.

`null3d/bench.mjs` measures uncapped frame rates of both pages at one viewport and pixel ratio. On a quiet Apple M3 Max at 1280 × 720, quiet measurement windows gave about 629–638 fps for null3D against 508–544 fps for Three.js (about 1.18–1.26× faster), with null3D GPU time around 1.4–1.8 ms per frame. Other GPU work stretches individual samples, so read the per-window output. At the Retina pixel ratio (1900 × 1068 actual pixels) the two are close.

## Simulation notes

The surface uses four FFT cascades at 256², baked sky and reflection panoramas, and a 34,000-particle spray. On WebGPU each FFT direction runs as one 256-point transform in workgroup memory; WebGL 2 uses sixteen radix-2 fragment passes. The surface and spray use explicit mip sampling and padded atlas tiles because render-pass textures have no hardware mip chain. The original's depth writing, click ripple, nine height probes and camera buoyancy are preserved.
