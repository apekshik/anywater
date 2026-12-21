# Strand · Three-engine review

Start with the [shared shoreline build](README.md#quick-start). The [Blender builder](blender_beach.py) and [Unreal builder](unreal_beach.py) read the same Coast bake. The four live foam and absorption sliders in Three.js affect that player only. Change [drainage.py](drainage.py) and regenerate the fields to change the native foam history.

The scene files, stills and movies described here are local build outputs. Open the generated project in `out/strand-native/UE` after running the Unreal build. The `Strand.uproject` beside this guide is the template.

Play `out/strand-native/Strand-Stack.mp4` at 24 fps. Each 1280 × 720 panel uses the Coast sunset at the default control values. Read down from Unreal Engine 5.8 to Blender 5.2 Cycles to Three.js r180. Each cut revisits the wash. Within a cut all three cameras use the same pose, vertical field of view and simulation time. The shot heights are measured from the model's zero elevation.

| Cut | Camera | Height | Simulation start | What to compare |
|---|---|---:|---:|---|
| 0–3 s | Aerial | 10.30 m | 1.625 s | Travel across the beach, gaps behind rocks and shallow caustics |
| 3–6 s | Waterline | 2.51 m | 1.625 s | Wet granite, foam curling around stones and patches left on sand |
| 6–9 s | Sand level | 21.2 cm | 0.875 s | Lip profile, cap relief, sparkle and focus as the front advances |
| 9–12 s | Macro | 32 cm | 1.750 s | Floating foam separating from stranded bubbles |

For a simultaneous view, play `Strand-Paired.mp4`. It uses the 123 overlapping frame times from the four shots. The left and right columns follow the same moment in all three engines. The first pair is Aerial and Sand level. The second is Waterline and Macro.

`Strand-Comparison.jpg` and `Strand-Detail.jpg` put two views side by side for inspection. Each view also has its own full-size vertical still. For lossless frames, use matching four-digit PNG names in `ueframes`, `cycles` and `three`. The exact frame mapping is in `track.json`.

## Scene files

- **Three.js** — Open `out/shoreline/index.html` in Chrome. Select Coast and Sunset. The corresponding views are Aerial, Edge, Profile and Macro. The offline player has the full control set, including the worker that computes foam retention.
- **Unreal** — Open `out/strand-native/UE/Strand.uproject`. The map is `/Game/Strand/Beach`. Pilot a named camera in a realtime viewport. The beach uses a moving grid, with separate granite geometry. The generated HLSL reads the simulation fields in the vertex and pixel stages. The clock runs by default. For a fixed pose, set Rate to 0 and Seconds to the same time in both materials. Set NearMesh to 1 for the two near views. The capture disables the editor tone mapper with `ShowFlag.Tonemapper 0` to preserve the shader's sunset grade. The preview may look different with the editor defaults.
- **Blender** — Open `out/strand-native/Blender/Strand.blend` and use a camera in Rendered mode. Keep `Fields/` and `Wash.mdd` beside the blend file. Together the project occupies about 13 GiB. Frames 1–192 play the eight-second loop. The saved active camera is Waterline at frame 49. In the Shader Editor, adjust Foam coverage, Bubble glints, Sun reflection or Wet rock gloss. Profile focus is set per frame by the render script.

All three read one beach simulation. The WebGL and Unreal materials evaluate the surface from the shared atlases. Blender uses a displaced mesh cache and three sequences of world-space material data for the bed, aerated foam and optics. A denser part of the grid covers the near shots. Cycles evaluates view-dependent reflections, glints, rock shading and depth of field. The scene uses emission nodes for the light already evaluated in the shader. Rebuild the fields for changes to the drainage history or baked illumination. Moving a scene lamp will not relight this bake.

## Rebuild on Windows

Run from the AnyWater root after `npm run build:shoreline`. Use Chrome with Playwright, Python via uv, OpenGL 4.3, Blender 5.2 with OptiX, Unreal 5.8, FFmpeg and ffprobe. Allow about 18 GiB for the native render outputs in addition to the original shoreline bake and Unreal's shader cache.

### Shared inputs

~~~powershell
$envs = 'run','--no-project','--python','3.12','--with','numpy','--with','pillow','--with','moderngl','--with','opencv-python','python'
uv @envs shoreline/native.py
~~~

### Blender

~~~powershell
uv @envs shoreline/bake_cycles.py
$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P shoreline/blender_beach.py -- --build --probe
~~~

### Unreal Engine

~~~powershell

$project = (Resolve-Path out/strand-native/UE/Strand.uproject).Path
$script = (Resolve-Path shoreline/unreal_beach.py).Path.Replace('\','/')
$editor = 'C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$opts = '-RenderOffscreen','-unattended','-nosplash','-NoSound','-NoP4','-NoLiveCoding','-d3d11','-ResX=1280','-ResY=720','-windowed',"-ExecCmds=py $script"
& $editor $project /Engine/Maps/Entry -StrandTest @opts
~~~

### Optional comparison renders

For a four-frame check, run the first four lines below after both scene builds. Continue with the final three commands to render the full comparison.

~~~powershell
Push-Location film
try { node trio.cjs } finally { Pop-Location }
node shoreline/three_beach.cjs
uv @envs shoreline/stack_beach.py --stills

& $blender --background --factory-startup --disable-autoexec out/strand-native/Blender/Strand.blend --python-exit-code 1 -P shoreline/blender_beach.py --
& $editor $project /Engine/Maps/Entry -ReuseStrand @opts
uv @envs shoreline/stack_beach.py
~~~

The first Blender and Unreal calls render frames 9, 81, 160 and 263. Inspect them or run the stack script with `--stills` before the full renders. Blender checks the evaluated mesh against the MDD when reopening. Check for `STRAND_CACHE_OK` in its output and `STRAND_DONE` in Unreal's project log. The editor can exit successfully after reporting a Python error.

The two full native render jobs skip existing PNGs to allow resuming. Archive earlier frame directories before changing the bake or shaders. For Blender, `--range 144 216` after the argument separator replaces only the sand-level frames, with an exclusive end. For changed textures, include `-ReimportStrand` in the Unreal build call. Use a fresh output directory if the granite topology changes. Building replaces the generated project materials and blend file, so keep artist edits separately.

The stack script checks the input dimensions and movement, compares the unlabelled luminance at offsets of up to two frames, and decodes the finished MP4 against the source panels. `review.json` records those timing checks. They measure framing and synchronization. Inspect bubble detail and reflections at full size.
