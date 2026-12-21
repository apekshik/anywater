# Strand rock impact study

After the [build](#rebuild-from-the-repository-root), open `out/strand-impact/index.html` in desktop Chrome. It opens on the central granite cluster with the incoming crest just offshore. Use **Coast → Rocks** and the scrubber to revisit the hits near 0.2, 2.7 and 5.7 seconds. In **Settings → Surface**, set **Splash strength** to zero to isolate the effect. This slider controls rendering strength for droplets, foam deposits and ring slopes. Playback speed is independent.

The verification commands create `Impact.mp4`, `impact.jpg`, `bare.jpg` and `report.json` under `out/strand-impact/`.

## What moves

1. Read the existing coast depth and current atlases. The bathymetry comes from rasterizing Strand's original granite mesh. At sloped contacts, project the approaching flow on the outward horizontal normal 10.5 cm upstream. Gate on depth, rising surface, exposed rock and incoming speed. Isolate local peaks of a pressure proxy in space and time.
2. Sample Strand's actual vertex shader at 32 Hz on an 8.33 mm grid around the cluster. A local filter of the extended water level avoids sampling the tops of dry rock cells as water. The offline sampler and the viewer share this patch.
3. Launch a short series of streams at each impact. Their vertical speed scales with incoming speed and available upstream head. Particles share the stream's lateral motion and spread on breakup. Advance them under gravity, test intersection with rock or moving swash at 240 Hz, then refine the first collision by bisection. Each record in `flights.bin` has ten little-endian float32 values. They are birth seconds, origin XYZ in metres, velocity XYZ in m/s, radius in metres, flight duration in seconds and a water-hit flag. The model is Z up.
4. The Three.js viewer stretches the stream roots and shades small airborne drops. A landing on water perturbs surface normals and leaves short-lived foam. A hit on exposed rock ends the flight. At every sample the viewer reconstructs the contacts directly from the baked records, including across the loop boundary.

This is a one-way prototype for the sunset Coast rocks. The launch bursts and stream breakup are approximate. The landing field changes shading only. The ballistic drops do not feed momentum or volume back to the shallow-water solver. The finite collision grid resolves a single surface height at each point and misses overhangs. A reported intersection residual measures numerical agreement with that sampled surface only. Changing the beach or wave dynamics requires a new bake.

The local reference review covered Swash's upstream samples at obstacles and Sierra Water's grouped crest emission. All calculations and assets here come from AnyWater. The prototype is isolated from the regular shoreline viewer.

## Rebuild from the repository root

Complete the [shoreline quick start](../README.md#quick-start) first. The impact bake needs OpenGL 4.3. The optional verification uses Chrome, FFmpeg and ffprobe.

~~~powershell
$deps = 'run','--no-project','--python','3.12','--with','scipy','--with','pillow','--with','moderngl','python','-B'
uv @deps shoreline/impact/solve.py
node shoreline/impact/pack.cjs
# Optional verification
node shoreline/impact/test.cjs --clip
ffmpeg -loglevel error -y -framerate 25 -i out/strand-impact/frames/%04d.jpg -c:v libx264 -preset veryfast -crf 15 -pix_fmt yuv420p -movflags +faststart out/strand-impact/Impact.mp4
uv @deps shoreline/impact/verify.py
~~~
