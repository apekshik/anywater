# AnyWater

One ocean, three renderers. Follow a wave underwater and watch a pod of orcas pass the camera in **Unreal Engine, Blender and Three.js**.

[![An orca turns beneath a breaking wave, with refracted sunlight on its back. Watch the AnyWater film.](media/encounter.jpg)](https://youtube.com/shorts/p63khmeav7g)

**[Watch the film](https://youtube.com/shorts/p63khmeav7g)** · [Widescreen MP4](https://github.com/apekshik/anywater/releases/download/v0.2.0/AnyWater-16x9.mp4) · [Square MP4](https://github.com/apekshik/anywater/releases/download/v0.2.0/AnyWater-Square.mp4) · [How the three renders compare](film/encounter/SCENES.md#how-close-are-the-renders)

## Build the shoreline

Watch the water drain into the sand as a wave pulls back. In the [Three.js beach](shoreline/README.md), you can change how much foam stays behind, how long it lasts and how quickly the next wave washes it away.

From the repository root, with Node.js and [uv](https://docs.astral.sh/uv/) installed, run

```sh
npm ci
npm run build:shoreline
```

Open `out/shoreline/index.html` in Chrome. Select **Coast → Edge**, pause at **3.7 s** and open **Settings → Foam**. Try changing **Foam left behind** and **Foam lifetime** on the same frame.

The [Blender and Unreal builders](shoreline/NATIVE.md) use the same baked Coast simulation at its default settings. The four live controls for deposits, lifetime, wash-off and sand absorption run in Three.js. The [rock splash experiment](shoreline/impact/README.md) has a separate Three.js build.

[Wave solver](shoreline/bake.py) · [Sand drainage](shoreline/drainage.py) · [Foam controls](shoreline/controls.js) · [Foam history](shoreline/retention.js) · [Blender](shoreline/blender_beach.py) · [Unreal](shoreline/unreal_beach.py)

## Open the orca scene

Download one ZIP and extract it before opening the scene. Each ZIP includes the [original orca model](film/encounter/orca.glb). The animation, lighting and water live in the scene.

| Download | Start here |
| --- | --- |
| [Three.js · 146 MB](https://github.com/apekshik/anywater/releases/download/v0.2.0/AnyWater-ThreeJS.zip) | Open `index.html` in desktop Chrome. Drag the timeline from the swell through the waterline to the close pass. |
| [Blender 5.2 · 1.44 GB](https://github.com/apekshik/anywater/releases/download/v0.2.0/AnyWater-Blender.zip) | Open `AnyWater.blend` and render frame 146. Select **Lead** to edit the animated orca or inspect the ocean in the Shader Editor. |
| [Unreal Engine 5.8 · 898 MB](https://github.com/apekshik/anywater/releases/download/v0.2.0/AnyWater-Unreal.zip) | Open `AnyWater.uproject`, then `AnyWaterUnder/LS_Under`. Lock the viewport to Camera Cuts and scrub to frame 255. |
| [Animated orca · 35 MB](https://github.com/apekshik/anywater/releases/download/v0.2.0/Orca.blend) | Append **Object → Orca** from [Orca.blend](film/encounter/Orca.blend) for the in-place swim and packed 4K skin. No ocean cache needed. |
| [Orca model · 3.3 MB](https://github.com/apekshik/anywater/releases/download/v0.2.0/orca.glb) | Import the original CC0 mesh into your own project. See [how the swim is animated](film/encounter/SCENES.md#change-the-swim). |

The Blender and Unreal files contain the editable underwater shot. The browser scene includes the surface approach. The film plays the Blender version first, then shows all three together at **0:16**.

[Scene guide and comparison](film/encounter/SCENES.md) · [Source and rebuild steps](film/encounter/README.md) · [Release files and checksums](https://github.com/apekshik/anywater/releases/tag/v0.2.0)

## Explore the earlier wave studies


Clone the repository or download its source ZIP and extract it. The live ocean, Dive and Compare open directly from disk in Chrome. They need no build or server.

| Open locally | What you can do |
| --- | --- |
| [index.html](index.html) | Choose **Harbor**, **Windsea** or **Squall**. Click the water to splash, pause the simulation or turn camera buoyancy off. |
| [Dive.html](Dive.html) | Follow a 12-second descent through the moving surface, then look up at the refracted sky. Pause or drag the time slider. Requires WebGL 2 and floating-point render targets. |
| [Compare.html](Compare.html) | Choose two renderers and drag the divider. Space toggles playback. Arrow keys step through the 480 frames. This viewer uses the included compact movie. |
| [Matched.html](Matched.html) | Render the shared shot in WebGL 2. First extract [Matched-Three.zip](https://github.com/apekshik/anywater/releases/download/v0.1.0/Matched-Three.zip) into the repository root. Check that `out/sync/drops.js` exists. |

The live ocean runs a four-cascade GPU simulation with a simpler analytic fallback. The matched replay needs floating-point render targets. It reads about 1 GB of recorded wave and spray data locally.

The same live ocean is also ported to **null3D**, with the same controls and presets: see [null3d/](null3d/README.md) and the [null3D build steps](BUILD.md#null3d).

For the matched underwater shot, see [the Unreal, Blender and Three.js dive](dive/README.md). See [the optical and motion references](REFERENCES.md) for the dive and the [Breakwater prototype](interactions/README.md) for wave impacts and boat buoyancy. Breakwater needs the recorded ocean field.

[Watch the earlier surface comparison](media/compare.mp4) or browse the [original Drift release](https://github.com/apekshik/anywater/releases/tag/v0.1.0). The v0.1.0 films used four EasyWaterscape assets. The current scene uses a procedural grid and shaders. See the [dependency history](NOTICES.md).

## Use the water in a scene

**Blender 5.2** · Open [Drift-Matched.blend](https://github.com/apekshik/anywater/releases/download/v0.1.0/Drift-Matched.blend) for the cinematic shot. For a reusable surface, download [Harbor](https://github.com/apekshik/anywater/releases/download/v0.1.0/Harbor.blend), [Windsea](https://github.com/apekshik/anywater/releases/download/v0.1.0/Windsea.blend) or [Squall](https://github.com/apekshik/anywater/releases/download/v0.1.0/Squall.blend) and use **File → Append → Collection**. Keep the water and spray together.

**Unreal Engine 5.8** · The [Unreal scripts](unreal/) build the live ocean in a blank project using built-in editor plugins. The optional matched shot also reads the Blender simulation bake. See the [build guide](BUILD.md#unreal-engine).

**Three.js** · Edit [profiles.json](profiles.json), [the live shader](web/fft.js) or [the replay](web/sync.js). The build regenerates the standalone HTML files.

**null3D** · The WGSL port lives in [null3d/](null3d/README.md). It reads the same [profiles.json](profiles.json) and builds a WebGPU and WebGL 2 page with Vite.

## How closely do the waves match?

The camera follows a virtual hull. In the filmed shot, 91 probes drive its heave, pitch and roll. A separate nine-probe camera follows the live browser ocean. There is no visible boat.

The three filmed views share the near-field displacement, whitecap history and spray timing. The packed field covers about 30 metres on each side. Blender evaluates its own ocean at long range, while Unreal and Three.js transition to the same 35 analytical waves. Lighting, capillary ripples and shading remain renderer-specific.

The [transfer check](verification/surface.json) measured a maximum height error of 1.38 cm at sampled vertices. The [camera check](verification/camera.json) measures projected coordinates, not visual similarity. The [build guide](BUILD.md) explains how to repeat them.

## License

AnyWater's original source code and documentation are available under the [MIT License](LICENSE).

Third-party code, models, recordings and logos retain their own terms. See the [third-party notices](NOTICES.md), [model and audio credits](film/encounter/README.md) and [field recording credits](film/recordings/README.md).

## Credits

The browser ocean comes from the author's FPS project, [glory-or-death](https://github.com/apekshik/glory-or-death/blob/2d8aae2e7b09f4c605b950ff10f2d75d5a7905d3/web/src/sea.js). It includes work from Ultra Water by Humpalumps and Hash without Sine by Dave Hoskins. See [third-party notices](NOTICES.md).
