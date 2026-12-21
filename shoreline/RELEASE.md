# AnyWater · Shores

The two silent edits live in `out/strand-release`. Choose the widescreen files for X or regular YouTube, or the portrait files for Instagram Reels and YouTube Shorts. Each MP4 has a matching cover. `AnyWater-Shores-Media.zip` holds just these eight deliverables.

| Edit | Landscape · 1920 × 1080 | Portrait · 1080 × 1920 |
|---|---|---|
| Shores · 25 s | AnyWater-Shores-X-YouTube.mp4 | AnyWater-Shores-Reels-Shorts.mp4 |
| Shore controls · 16 s | AnyWater-Shores-Controls-X-YouTube.mp4 | AnyWater-Shores-Controls-Reels-Shorts.mp4 |

**Shores** opens with 13 seconds of the Three.js Coast study, including the moving front, wet boulders and a shot at sand level. The last 12 seconds compare four views with identical simulation times. The triptych reads from left to right on wide screens and from top to bottom on phones. The order is Unreal Engine, Blender Cycles, Three.js. Each engine renders a shared simulation. The three-way comparison uses the same crop in each engine. The landscape cut uses a detail from each camera. The portrait panels keep nearly the full original field of view.

**Shore controls** shows four 4-second adjustments in the running Three.js player. The capture drives the real range inputs. The edit enlarges one slider at a time, using its recorded limits, label and readout. The water clock runs slower during the adjustments so that the change is easier to follow. To try them, open `out/shoreline/index.html` in Chrome and choose Coast, Sunset and Settings.

| Time | View | Tab | Control | Range shown |
|---|---|---|---|---|
| 0–4 s | Profile | Foam | Bubble detail | 0 to 1.40× |
| 4–8 s | Edge | Foam | Moving foam | 0.20 to 1.10× |
| 8–12 s | Rocks | Surface | Rock sheen | 0 to 1.60× |
| 12–16 s | Swash | Surface | Crest height | 0 to 1.25× |

The rock impact experiment has its own build. Neither release cut includes the experimental spray.

## Rebuild

Start with the [native Coast renders](NATIVE.md) and [standalone player](README.md). Use the repo's Node dependencies, desktop Chrome, FFmpeg, ffprobe and the Windows fonts used in the original AnyWater film. Run these commands from the repository root.

~~~powershell
node shoreline/release-capture.cjs --render
$tools = 'run','--no-project','--python','3.12','--with','numpy','--with','pillow','--with','opencv-python','python'
uv @tools shoreline/release.py --proof
uv @tools shoreline/release.py
uv @tools shoreline/release_check.py
~~~

The clean WebGL frames and the corresponding simulation times and control states are stored in `clean/{wide,vertical}/{hero,controls}` under the output directory. To generate camera boards or fixed-time pairs for each control, use `--scout` or `--pairs` with the capture script. To rebuild one output, pass `--format wide` or `--format vertical` and `--cut hero` or `--cut controls` to the Python export.

The export checks the MP4 stream, duration, frame count, fast start metadata and decoded frames against uncompressed composites. The final check makes contact sheets from the encoded cuts, including the frames either side of each cut, and verifies the ZIP contents.
