# Build Any Water

Work from the repository root. The live and comparison demos already have their runtime files. Use the steps below for development or to regenerate an export. The film pipeline writes large intermediate files into the ignored `out` folder.

## Browser

Install Node.js 20 or newer, Chrome and Python 3.11 or newer. The HTML bundler only needs Python's standard library. The camera, field and film tools also need the packages in requirements.txt.

```sh
npm ci
npm run build
npm test
python -m pip install -r requirements.txt
python tests/check_match.py
```

The browser checks exercise profile switching, a splash, buoyancy, mobile layout, fallback rendering, playback and frame stepping. The camera test accepts the checked-in transforms without a surface bake. When out/depth.npy exists, it also checks projected vertices.

For the recorded ocean, unzip Matched-Three.zip in the repository root. Then run `node web/sync.cjs` for a replay smoke test or `npm run capture:matched` to export the entire sequence. Open Matched.html in Chrome with WebGL 2 and float targets available. The playback clock stops at the last frame. Arrow keys step one frame at a time.

## Under the surface

Run `python web/make_web.py` to rebuild both index.html and Dive.html. The dive uses the same FFT ocean with its own lighting and camera. The live version is silent. Run the following with Chrome and FFmpeg available to test the viewer and generate the stereo film.

```sh
node web/dive.cjs
node web/dive.cjs all
python film/dive.py
```

The first command checks the waterline crossing, seeking and restart in Chrome. The full run writes 288 frames and measured lens depths under out/dive. The encoder uses the measured crossing time to synchronize the sound in out/Any-Water-Dive.mp4. The [reference notes](REFERENCES.md) explain how the light model works.

## null3D

The null3D port lives in `null3d/` with its own package file. It needs Node.js 20.19 or newer (or 22.12 or newer) and Chrome or Edge. It also needs a server, because its worker threads use cross-origin isolation headers, so it is not opened from disk like the Three.js pages.

```sh
cd null3d
npm ci
npm run build
npm run preview
```

The build writes `out/null3d`, which is ignored along with the other build outputs. `shaders.list` names the shader builds the page draws with; after changing a material or pass, record and check it again:

```sh
cd null3d
npx @null3d/cli shaders record --live / --out shaders.list --replace
npx @null3d/cli shaders verify
```

With the root dependencies installed (`npm ci`), the browser checks and the frame-rate comparison run from the repository root:

```sh
node tests/null3d.cjs
node tests/null3d-parity.cjs
node null3d/bench.mjs 1280 720 8
```

`tests/null3d-parity.cjs` uses the existing `?capture` mode and `window.captureFrame` hook of the Three.js page and the matching `?capture` mode in the null3D page. The measured differences go to `verification/null3d.json`.

## Blender

Use Blender 5.2 with Cycles. The three preset downloads and Drift-Matched.blend are already packed. To generate the working scene from scratch, run these commands in order.

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/scripts/bake.py
python shot/ride.py
python shot/sound.py
blender -b --factory-startup --python-exit-code 1 -P blender/scripts/build.py
blender -b --factory-startup --python-exit-code 1 -P blender/scripts/verify.py
blender -b --factory-startup --python-exit-code 1 -P blender/profiles.py
```

The ride solver regenerates shot/track.json and shot/boat.json. These are already included. The scene builder saves out/Drift.blend. Append `-- --optix` to the build and profile commands to select an NVIDIA GPU. To render only one profile append `-- Harbor` to the profiles command. Windsea bakes its own foam history. Squall reuses the base bake. When changing the underlying spectra, rebake the field, spray and camera together.

For the film, render the camera at 2048 × 858, frames 1 through 480, using four-digit PNG names.

```sh
blender -b out/Drift.blend -o //frames/#### -F PNG -a
```

## Unreal Engine

Start with a blank UE 5.8 project. Enable **Python Editor Script Plugin**, **Editor Scripting Utilities** and **Geometry Script**, then restart the editor. All three ship with the engine. The live presets need no imported textures, baked simulation or Fab content.

Run **unreal/presets.py** via Execute Python Script from an empty level. It builds the live surface, spray, sky, paired instance presets and L_AnyWater under `/Game/AnyWaterCore`. Switch the OS Wind sea and OS Spindrift material instances as a pair. Rerunning the script rebuilds the generated materials in this folder. Use a project where those names are available.

[control.py](unreal/control.py) creates a one-metre grid with 256 cells per side. Each instance spans 18 metres. [detail.hlsl](unreal/detail.hlsl) supplies the surface slopes, foam breakup and cloud layers for both maps. The editor embeds that shader code in each material when you build it. Existing maps in the older AnyWaterStudy folder keep their original dependencies.

After saving either map, run **unreal/check_dependencies.py** via Execute Python Script to audit the saved packages. Look for `AW_CHECK_OK` in the Output Log. The check flags package references outside AnyWaterCore, Engine and Script.

For the matched film, finish the Blender bake first. Then produce the displacement, foam, normals and droplet banks.

```sh
blender -b --factory-startup --python-exit-code 1 -P blender/scripts/fields.py -- 0
blender -b --factory-startup --python-exit-code 1 -P blender/scripts/fields.py -- 1
python unreal/pack.py
python web/pack_match.py
```

The last command recreates the optional browser replay data from the same files. Run unreal/import_fields.py, then unreal/recorded.py in the UE editor. Open L_Drift and run unreal/sequence.py once to create the camera sequence. Keep the generated texture names and settings. The camera sequence alone does not advance the material clocks in lockstep.

For offline capture, use a dedicated offscreen editor with L_Drift open and an empty out/final_frames folder. Run unreal/capture.py in that instance. It pilots the camera, steps the material clocks, captures 480 images and **quits the editor** on completion or error. The results are numbered 0000 through 0479.

## Films

Use FFmpeg and ffprobe on PATH. The reference graphics use the installed Windows fonts Baskerville Old Face, Century Gothic, Segoe UI and Times New Roman. The logo SVGs identify the rendering tools.

After rendering Blender, Unreal and Three.js and synthesizing out/Sound.wav, run the following.

```sh
npm run film:titles
npm run film:stack
python film/wipe.py
python tests/check_films.py
ffmpeg -y -i out/Any-Water-Matched.mp4 -vf scale=720:1280 -c:v libx264 -preset fast -crf 23 -c:a aac -b:a 128k -movflags +faststart media/compare.mp4
ffmpeg -y -ss 5.96 -i out/Any-Water-X.mp4 -frames:v 1 -vf scale=1280:720 -q:v 2 media/wipe.jpg
```

The 20-second exports use 24 fps and stereo audio. The first wipe starts from the right, the second from the left. Both wait briefly on the midpoint. The comparison demo uses a smaller encode of the vertical film in media/compare.mp4.

## Coordinate convention

Each tuple below refers to the same point. Blender uses metres with Z up. Unreal uses centimetres with X forward. Three.js uses metres with Y up.

| Renderer | Coordinates |
| --- | --- |
| Blender | (x, y, z) |
| Unreal | (100y, 100(x − 11), 100z) |
| Three.js | (x − 11, z, −y) |

The near field is a 448 × 448 lattice with 6.8 cm spacing. Its 8-bit offsets introduce small quantization errors. Normals, foam, rendering and the transition to the far field affect the final image. The metrics in verification measure camera projection and sample transfer before shading.
