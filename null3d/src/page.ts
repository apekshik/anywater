// The page module, on the main thread: it owns the DOM and starts the engine.
import { createEngine } from '@null3d/engine';

const canvas = document.querySelector('canvas');
if (!canvas) throw new Error('The page has no canvas element.');
const play = document.getElementById('play') as HTMLButtonElement;
const ride = document.getElementById('ride') as HTMLButtonElement;
const sea = document.getElementById('sea') as HTMLDivElement;

const params = new URLSearchParams(location.search);
const capture = params.has('capture');
const pixelRatio = () => Math.min(1.5, window.devicePixelRatio, 1900 / window.innerWidth);
if (capture) {
	for (const el of document.querySelectorAll('header, footer')) (el as HTMLElement).style.display = 'none';
}
const engine = await createEngine({
	canvas,
	sketch: new URL('./sketch.ts', import.meta.url),
	still: false,
	preset: 'ultra',
	gpuOcclusion: false,
	antialias: 'msaa',
	hdr: false,
	maxPixelRatio: capture ? 1 : pixelRatio(),
	sketchData: {
		capture,
		steps: params.has('steps') ? Number(params.get('steps')) : undefined,
		h: Number(params.get('h') ?? 2.25),
		tilt: Number(params.get('tilt') ?? 0),
		roll: Number(params.get('roll') ?? 0),
	},
});
(window as unknown as { __awEngine: unknown }).__awEngine = engine;

const presets = ['Harbor', 'Windsea', 'Squall'];
let activePreset = 'Squall';
let running = true;
let moving = true;
const buttons = new Map<string, HTMLButtonElement>();
for (const name of presets) {
	const el = document.createElement('button');
	el.textContent = name;
	el.className = name === activePreset ? 'active' : '';
	el.onclick = () => {
		activePreset = name;
		for (const button of buttons.values()) button.classList.toggle('active', button === el);
		engine.postToSketch('preset', name);
	};
	buttons.set(name, el);
	sea.appendChild(el);
}
play.onclick = () => engine.postToSketch('togglePlay');
ride.onclick = () => engine.postToSketch('toggleRide');
window.addEventListener('resize', () => {
	if (!capture) engine.postToSketch('pixelRatio', pixelRatio());
});
canvas.addEventListener('pointerdown', (e) => {
	engine.postToSketch('splash', { x: e.clientX, y: e.clientY });
});
engine.onSketchMessage((name, data) => {
	if (name === 'run') {
		running = Boolean(data);
		play.textContent = running ? 'Pause' : 'Play';
	} else if (name === 'captureDone') {
		(window as unknown as { __awCaptureDone: boolean }).__awCaptureDone = true;
	} else if (name === 'ride') {
		moving = Boolean(data);
		ride.classList.toggle('active', moving);
		ride.textContent = `Buoyancy ${moving ? 'on' : 'off'}`;
	}
});

await engine.firstFrame;
