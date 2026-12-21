// AnyWater's live FFT ocean, rebuilt as a null3D sketch: four cascaded wave spectra transformed on
// the GPU each frame, a polar surface mesh that samples them, a dawn sky, riding spray and a camera
// that floats on nine height probes.
import { defineFeature, defineSketch, type Texture } from '@null3d/engine';
import assembleFrag from './shaders/assemble.frag.wgsl';
import assembleComp from './shaders/assemble.comp.wgsl';
import evolveFrag from './shaders/evolve.frag.wgsl';
import evolveComp from './shaders/evolve.comp.wgsl';
import fftFrag from './shaders/fft.frag.wgsl';
import fftComp from './shaders/fft.comp.wgsl';
import fftLineComp from './shaders/fftLine.comp.wgsl';
import initFrag from './shaders/init.frag.wgsl';
import initComp from './shaders/init.comp.wgsl';
import mipFrag from './shaders/mip.frag.wgsl';
import mip4Frag from './shaders/mip4.frag.wgsl';
import mipComp from './shaders/mip.comp.wgsl';
import mip4Comp from './shaders/mip4.comp.wgsl';
import particlesWgsl from './shaders/particles.wgsl';
import probeFrag from './shaders/probe.frag.wgsl';
import probeComp from './shaders/probe.comp.wgsl';
import profiles from '../../profiles.json';
import skyAtlasFrag from './shaders/skyAtlas.frag.wgsl';
import skyAtlasComp from './shaders/skyAtlas.comp.wgsl';
import skyPanoFrag from './shaders/skyPano.frag.wgsl';
import skyPanoComp from './shaders/skyPano.comp.wgsl';
import skyRawFrag from './shaders/skyRaw.frag.wgsl';
import skyRawComp from './shaders/skyRaw.comp.wgsl';
import skySphereWgsl from './shaders/skySphere.wgsl';
import surfaceWgsl from './shaders/surface.wgsl';

const GRID = 256;
const LOG_N = 8;
const LENGTHS = [600, 85, 12, 2.1];
const G = 9.81;
const LOOP = 300;
const TWO_PI = Math.PI * 2;
const ANGULAR = 256;
const OUTER = 1500;
const SKIRT = 250000;

interface Preset {
	swell: number;
	chop: number;
	pinch: number;
	rate: number;
	foam: number;
	spray: number;
	ripples: number;
}

const PRESETS: Record<string, Preset> = profiles;

function jonswap(windSpeed: number, fetchKm: number) {
	const fetch = fetchKm * 1000;
	return {
		alpha: 0.076 * ((G * fetch) / (windSpeed * windSpeed)) ** -0.22,
		peakOmega: 22 * ((windSpeed * fetch) / (G * G)) ** -0.33,
	};
}

function buildGrid() {
	const ratio = 1 + TWO_PI / ANGULAR;
	const radii: number[] = [];
	for (let r = 1 / 16; r < 0.99; r *= 1.12) radii.push(r);
	for (let r = 1; r < OUTER; r *= ratio) radii.push(r);
	radii.push(SKIRT);
	const count = 1 + radii.length * ANGULAR;
	const positions = new Float32Array(count * 3);
	const normals = new Float32Array(count * 3);
	const uvs = new Float32Array(count * 2);
	normals[1] = 1;
	let v = 1;
	for (const r of radii) {
		for (let a = 0; a < ANGULAR; a++) {
			const t = (a / ANGULAR) * TWO_PI;
			const x = Math.cos(t) * r;
			const z = Math.sin(t) * r;
			positions[v * 3] = x;
			positions[v * 3 + 1] = 0;
			positions[v * 3 + 2] = z;
			normals[v * 3 + 1] = 1;
			uvs[v * 2] = x;
			uvs[v * 2 + 1] = z;
			v++;
		}
	}
	const indices: number[] = [];
	for (let ring = radii.length - 2; ring >= 0; ring--) {
		const i0 = 1 + ring * ANGULAR;
		const i1 = i0 + ANGULAR;
		for (let a = 0; a < ANGULAR; a++) {
			const b = (a + 1) % ANGULAR;
			indices.push(i0 + a, i0 + b, i1 + a, i0 + b, i1 + b, i1 + a);
		}
	}
	for (let a = 0; a < ANGULAR; a++) indices.push(0, 1 + ((a + 1) % ANGULAR), 1 + a);
	return { positions, normals, uvs, indices: new Uint32Array(indices) };
}

const SPRAY_COUNT = 34000;
function buildSpray() {
	const positions = new Float32Array(SPRAY_COUNT * 4 * 3);
	const uvs = new Float32Array(SPRAY_COUNT * 4 * 2);
	const colors = new Float32Array(SPRAY_COUNT * 4 * 4);
	const normals = new Float32Array(SPRAY_COUNT * 4 * 3);
	const indices = new Uint32Array(SPRAY_COUNT * 6);
	const corners = [
		[-1, -1],
		[1, -1],
		[1, 1],
		[-1, 1],
	];
	for (let i = 0; i < SPRAY_COUNT; i++) {
		const sx = Math.random();
		const sy = Math.random();
		const sz = Math.random();
		const rx = (sx - 0.5) * 41;
		const rz = (sy - 0.81) * 37;
		for (let c = 0; c < 4; c++) {
			const v = i * 4 + c;
			positions[v * 3] = rx;
			positions[v * 3 + 1] = 0;
			positions[v * 3 + 2] = rz;
			uvs[v * 2] = corners[c][0] as number;
			uvs[v * 2 + 1] = corners[c][1] as number;
			colors[v * 4] = sx;
			colors[v * 4 + 1] = sy;
			colors[v * 4 + 2] = sz;
			colors[v * 4 + 3] = 1;
			normals[v * 3 + 1] = 1;
		}
		const base = i * 4;
		const at = i * 6;
		indices[at] = base;
		indices[at + 1] = base + 1;
		indices[at + 2] = base + 2;
		indices[at + 3] = base;
		indices[at + 4] = base + 2;
		indices[at + 5] = base + 3;
	}
	return { positions, normals, uvs, colors, indices };
}

interface StartData {
	capture?: boolean;
	steps?: number;
	h?: number;
	tilt?: number;
	roll?: number;
}

export default defineSketch<StartData>((ctx) => {
	const { scene, render, textures, materials, geometry, post, quality } = ctx;
	const capture = ctx.data?.capture === true;
	const capturePose = {
		h: ctx.data?.h ?? 2.25,
		tilt: ctx.data?.tilt ?? 0,
		roll: ctx.data?.roll ?? 0,
	};
	let captureSteps = capture ? (ctx.data?.steps ?? 24) : 0;
	let captureFirst = true;
	let captureSettle = 2;
	let captureDone = false;

	scene.setBackground('#071625');
	post.set({ toneMapping: 'none', exposure: 1 });
	// The ocean shades its own light and reflection, so the engine's screen effects add nothing.
	void quality.set({ aoScale: 0, ssrScale: 0, bounceRays: 0 });

	const captureFov = (2 * Math.atan(((18 / 29) * 858) / 2048) * 180) / Math.PI;
	const camera = scene.createPerspectiveCamera({
		fov: capture ? captureFov : 52,
		near: 0.04,
		far: 400000,
		position: [0, 2.25, 0],
		target: [0.104, 2.25 - 0.065, -1],
	});
	scene.setActiveCamera(camera);

	const passName = (name: string) => ({ name, frame: 'background' as const, kind: 'compute' as const });

	// The starting spectrum for the four cascades, rewritten when the weather changes.
	const initValues = new Array<number>(28).fill(0);
	initValues[0] = LENGTHS[0] as number;
	initValues[1] = LENGTHS[1] as number;
	initValues[2] = LENGTHS[2] as number;
	initValues[3] = LENGTHS[3] as number;
	for (let c = 0; c < 3; c++) initValues[4 + c] = (TWO_PI / (LENGTHS[c + 1] as number)) * 6;
	const initPass = render.addPass({
		kind: 'compute',
		description: defineFeature({
			...passName('anywater-h0'),
			outputs: { awH0: { default: 'black' } },
		}),
		wgsl: initComp,
		fallback: { wgsl: initFrag },
		format: 'rgba16float',
		size: [GRID, GRID],
		layers: 4,
		values: initValues,
		name: 'anywater-h0',
	});
	const h0Tex = textures.fromPass(initPass);

	const startTime = capture ? 64.1 : 65.1;
	const evolveValues = [LENGTHS[0] as number, LENGTHS[1] as number, LENGTHS[2] as number, LENGTHS[3] as number, startTime];
	const evolvePass = render.addPass({
		kind: 'compute',
		description: defineFeature({
			...passName('anywater-evolve'),
			outputs: { awEvolve: { default: 'black' } },
		}),
		wgsl: evolveComp,
		fallback: { wgsl: evolveFrag },
		format: 'rgba16float',
		size: [GRID, GRID],
		layers: 8,
		textures: [h0Tex],
		values: evolveValues,
		name: 'anywater-evolve',
	});
	let source: ReturnType<typeof textures.fromPass> = textures.fromPass(evolvePass);

	// On WebGPU, each direction is one whole 256-point FFT in workgroup memory. On WebGL2, sixteen
	// radix-2 butterfly stages run as fragment passes: eight horizontal, then eight vertical.
	if (ctx.engine.capabilities.tier === 'webgl2') {
		for (let stage = 0; stage < LOG_N * 2; stage++) {
			const vertical = stage >= LOG_N ? 1 : 0;
			const sub = 1 << ((stage % LOG_N) + 1);
			const outName = `awFft${stage}`;
			const values = [sub, vertical, 0, 0];
			const pass = render.addPass({
				kind: 'compute',
				description: defineFeature({
					...passName(`anywater-fft-${stage}`),
					outputs: { [outName]: { default: 'black' } },
				}),
				wgsl: fftComp,
				fallback: { wgsl: fftFrag },
				format: 'rgba16float',
				size: [GRID, GRID],
				layers: 8,
				textures: [source],
				values,
				name: `anywater-fft-${stage}`,
			});
			source = textures.fromPass(pass);
		}
	} else {
		const horizontal = render.addPass({
			kind: 'compute',
			description: defineFeature({
				...passName('anywater-fft-h'),
				outputs: { awFftH: { default: 'black' } },
			}),
			wgsl: fftLineComp,
			format: 'rgba16float',
			size: [GRID, GRID],
			layers: 8,
			workgroupSize: [128, 1, 1],
			dispatch: [2, GRID / 2, 8],
			textures: [source],
			values: [0, 0, 0, 0],
			name: 'anywater-fft-h',
		});
		const vertical = render.addPass({
			kind: 'compute',
			description: defineFeature({
				...passName('anywater-fft-v'),
				outputs: { awFftV: { default: 'black' } },
			}),
			wgsl: fftLineComp,
			format: 'rgba16float',
			size: [GRID, GRID],
			layers: 8,
			workgroupSize: [128, 1, 1],
			dispatch: [2, GRID / 2, 8],
			textures: [textures.fromPass(horizontal)],
			values: [0, 1, 0, 0],
			name: 'anywater-fft-v',
		});
		source = textures.fromPass(vertical);
	}

	// Displacement and slope of each cascade, with the previous fold history for the foam.
	const assembleValues = [1, 0.016, 0.51, 1, 0, 0, 0, 0];
	const assemblePass = render.addPass({
		kind: 'compute',
		description: defineFeature({
			...passName('anywater-assemble'),
			outputs: { awAssemble: { default: 'black' } },
		}),
		wgsl: assembleComp,
		fallback: { wgsl: assembleFrag },
		format: 'rgba16float',
		size: [GRID, GRID],
		layers: 8,
		history: true,
		textures: [source],
		values: assembleValues,
		name: 'anywater-assemble',
	});
	const fieldTex = textures.fromPass(assemblePass);

	// Four reduced mip levels of the displacement and slope maps, which stand in for the
	// original's GPU-generated mipmaps.
	const mipTextures: Texture[] = [];
	const mipValues: number[][] = [];
	const mipPasses: ReturnType<typeof render.addPass>[] = [];
	{
		let input = fieldTex;
		let size = 128;
		for (let level = 1; level <= 3; level++) {
			const fromField = level === 1 ? 1 : 0;
			const values = [size * 2, fromField, 0, 0];
			mipValues.push(values);
			const pass = render.addPass({
				kind: 'compute',
				description: defineFeature({
					...passName(`anywater-mip-${level}`),
					outputs: { [`awMip${level}`]: { default: 'black' } },
				}),
				wgsl: mipComp,
				fallback: { wgsl: mipFrag },
				format: 'rgba16float',
				size: [size, size],
				layers: 8,
				textures: [input],
				values,
				name: `anywater-mip-${level}`,
			});
			mipPasses.push(pass);
			input = textures.fromPass(pass);
			mipTextures.push(input);
			size /= 2;
		}
		const atlas = render.addPass({
			kind: 'compute',
			description: defineFeature({
				...passName('anywater-mip-4'),
				outputs: { awMip4: { default: 'black' } },
			}),
			wgsl: mip4Comp,
			fallback: { wgsl: mip4Frag },
			format: 'rgba16float',
			size: [64, 32],
			layers: 8,
			textures: [input],
			values: [0, 0, 0, 0],
			name: 'anywater-mip-4',
		});
		mipPasses.push(atlas);
		mipTextures.push(textures.fromPass(atlas));
	}
	// The sky is baked once: a display-mapped panorama for the background sphere and a mirrored
	// reflection panorama with its mip levels packed in a two-layer atlas.
	const skyPanoPass = render.addPass({
		kind: 'compute',
		description: defineFeature({
			...passName('anywater-sky-pano'),
			outputs: { awSkyPano: { default: 'black' } },
		}),
		wgsl: skyPanoComp,
		fallback: { wgsl: skyPanoFrag },
		format: 'rgba16float',
		size: [1536, 768],
		layers: 1,
		name: 'anywater-sky-pano',
	});
	const skyPanoTex = textures.fromPass(skyPanoPass);

	const skyRawPass = render.addPass({
		kind: 'compute',
		description: defineFeature({
			...passName('anywater-sky-raw'),
			outputs: { awSkyRaw: { default: 'black' } },
		}),
		wgsl: skyRawComp,
		fallback: { wgsl: skyRawFrag },
		format: 'rgba16float',
		size: [1024, 512],
		layers: 1,
		textures: [skyPanoTex],
		name: 'anywater-sky-raw',
	});
	const skyRawTex = textures.fromPass(skyRawPass);
	const skyAtlasPass = render.addPass({
		kind: 'compute',
		description: defineFeature({
			...passName('anywater-sky-atlas'),
			outputs: { awSkyAtlas: { default: 'black' } },
		}),
		wgsl: skyAtlasComp,
		fallback: { wgsl: skyAtlasFrag },
		format: 'rgba16float',
		size: [528, 272],
		layers: 2,
		textures: [skyRawTex],
		name: 'anywater-sky-atlas',
	});
	const skyAtlasTex = textures.fromPass(skyAtlasPass);
	const probeValues = [LENGTHS[0] as number, LENGTHS[1] as number, LENGTHS[2] as number, LENGTHS[3] as number, 0, 1, 0, 0, 0, 2.25, 0, 0];
	const probePass = render.addPass({
		kind: 'compute',
		description: defineFeature({
			...passName('anywater-probe'),
			outputs: { awProbe: { default: 'black' } },
		}),
		wgsl: probeComp,
		fallback: { wgsl: probeFrag },
		format: 'rgba16float',
		size: [10, 1],
		layers: 1,
		textures: [fieldTex],
		values: probeValues,
		name: 'anywater-probe',
	});

	const probeTex = textures.fromPass(probePass);
	// The surface material's uniform vectors, reused in place each frame.
	const lengthsVec: [number, number, number, number] = [LENGTHS[0] as number, LENGTHS[1] as number, LENGTHS[2] as number, LENGTHS[3] as number];
	const clockVec: [number, number, number, number] = [startTime, 0, 9.8, 1.125];
	const renderVec: [number, number, number, number] = [(TWO_PI / ANGULAR) as number, 0.017, 60, 0];
	const foamVec: [number, number, number, number] = [0.07 + 0.26 * 1.18, 2.02, 0.72, 0];
	const hitVec: [number, number, number, number] = [0, 0, 0, -100];
	const surfaceMaterial = materials.shader({
		wgsl: surfaceWgsl,
		textures: {
			field: fieldTex,
			mip1: mipTextures[0] as Texture,
			mip2: mipTextures[1] as Texture,
			mip3: mipTextures[2] as Texture,
			mip4: mipTextures[3] as Texture,
			sky: skyAtlasTex,
		},
		uniforms: {
			lengths: lengthsVec,
			clock: clockVec,
			render: renderVec,
			foam: foamVec,
			hit: hitVec,
		},
		depthWrite: true,
		doubleSided: true,
	});
	const grid = buildGrid();
	scene.createMesh({
		mesh: geometry.fromArrays({ ...grid, levels: false }),
		material: surfaceMaterial,
	});

	const skyMaterial = materials.shader({
		wgsl: skySphereWgsl,
		textures: { pano: skyPanoTex },
		depthWrite: false,
		doubleSided: true,
	});
	const skyMesh = scene.createMesh({
		mesh: geometry.sphere({ radius: 900, widthSegments: 54, heightSegments: 30 }),
		material: skyMaterial,
		dynamic: true,
	});
	skyMesh.setBounds([0, 0, 0], 1000);

	const partLengths: [number, number, number, number] = [LENGTHS[0] as number, LENGTHS[1] as number, LENGTHS[2] as number, LENGTHS[3] as number];
	const partClock: [number, number, number, number] = [startTime, 1, 0, 0];
	const particlesMaterial = materials.shader({
		wgsl: particlesWgsl,
		textures: { field: fieldTex, probe: probeTex },
		uniforms: {
			lengths: partLengths,
			clock: partClock,
			hit: hitVec,
		},
		alphaMode: 'blend',
		blending: 'normal',
		depthWrite: false,
		doubleSided: true,
		vertexColors: true,
	});
	const spray = buildSpray();
	const sprayMesh = scene.createMesh({
		mesh: geometry.fromArrays({ ...spray, levels: false }),
		material: particlesMaterial,
	});
	sprayMesh.setBounds([0, 2, -11], 60);

	// State, seeded like the original: the storm preset, at sixty-five seconds into the loop.
	const target: Preset = { ...(PRESETS.Squall as Preset) };
	const p: Preset = { ...target };
	let dirty = true;
	let run = true;
	let move = true;
	let simTime = startTime;
	let simWind = 9.8;
	let initialized = false;
	let firstTilt = true;
	let initPrimed = false;
	let mayDisableInit = false;
	let skyPrimed = false;
	let mayDisableSky = false;
	let tilt = 0;
	let roll = 0;
	let h = 2.25;
	let busy = false;
	const frameData = new Float32Array(40);
	const press = new Float32Array(3);
	let hasPress = false;
	let pendingSplash: { x: number; y: number } | null = null;
	const ray = { origin: new Float32Array(3), direction: new Float32Array(3) };

	// State the page drives.
	ctx.page.onMessage((name, data) => {
		if (name === 'preset') {
			const chosen = PRESETS[data as string];
			if (chosen) {
				target.swell = chosen.swell;
				target.chop = chosen.chop;
				target.pinch = chosen.pinch;
				target.rate = chosen.rate;
				target.foam = chosen.foam;
				target.spray = chosen.spray;
				target.ripples = chosen.ripples;
				dirty = true;
				if (!run) {
					run = true;
					ctx.page.post('run', true);
				}
			}
		} else if (name === 'togglePlay') {
			run = !run;
			ctx.page.post('run', run);
		} else if (name === 'toggleRide') {
			move = !move;
			ctx.page.post('ride', move);
		} else if (name === 'pixelRatio') {
			void quality.set({ maxPixelRatio: data as number });
		} else if (name === 'splash') {
			const at = data as { x: number; y: number };
			pendingSplash = at;
		}
	});

	function applyWeather() {
		const windSpeed = 2.6 + 7.2 * p.chop;
		const waveScale = 0.12 + 0.715 * p.swell;
		const swellScale = 0.09 + 0.41 * p.swell;
		const capillaryFade = 0.13 - 0.096 * p.ripples;
		simWind = windSpeed;
		const wind = jonswap(windSpeed, 29);
		const swell = jonswap(5.8, 105);
		initValues[8] = waveScale;
		initValues[9] = (20 * Math.PI) / 180;
		initValues[10] = 0.85;
		initValues[11] = 0.25;
		initValues[12] = wind.alpha;
		initValues[13] = wind.peakOmega;
		initValues[14] = 3.3;
		initValues[15] = 0.04;
		initValues[16] = swellScale * waveScale;
		initValues[17] = (-15 * Math.PI) / 180;
		initValues[18] = 1;
		initValues[19] = 1;
		initValues[20] = swell.alpha;
		initValues[21] = swell.peakOmega;
		initValues[22] = 3.3;
		initValues[23] = 0.04;
		initValues[24] = capillaryFade;
		render.setPassUniforms(initPass, initValues);
	}

	function updateBuoyancy(dt: number) {
		let a = 0;
		let b = 0;
		let l = 0;
		let rr = 0;
		for (let j = 0; j < 3; j++) {
			a += (frameData[4 * j] as number) / 3;
			b += (frameData[4 * (j + 6)] as number) / 3;
			l += (frameData[12 * j] as number) / 3;
			rr += (frameData[12 * j + 8] as number) / 3;
		}
		const s = firstTilt ? 1 : 1 - Math.exp(-dt * 4.5);
		firstTilt = false;
		let tiltTarget = 0;
		let rollTarget = 0;
		let hTarget = 3.15;
		if (move) {
			tiltTarget = Math.max(-0.12, Math.min(0.12, 0.092 * (a - b)));
			rollTarget = Math.max(-0.095, Math.min(0.095, 0.105 * (rr - l)));
			hTarget = 1.92 + 0.17 * (l + rr + a + b) + 0.32 * (frameData[16] as number);
		}
		tilt += (tiltTarget - tilt) * s;
		roll += (rollTarget - roll) * s;
		h += (hTarget - h) * s;
		h = Math.max(h, (frameData[16] as number) + 0.78);
	}

	return {
		onUpdate(rawDt: number) {
			let dt = Math.min(0.075, rawDt);
			if (capture) {
				if (captureSteps > 0 && !busy && initialized) {
					dt = 1 / 24;
					captureSteps--;
					assembleValues[4] = 0;
					assembleValues[3] = captureFirst ? 1 : 0;
					captureFirst = false;
				} else {
					dt = 0;
					assembleValues[4] = 1;
					assembleValues[3] = 0;
					if (captureSteps === 0 && !captureDone) {
						captureSettle--;
						if (captureSettle <= 0) {
							captureDone = true;
							ctx.page.post('captureDone', true);
						}
					}
				}
			}

			if (pendingSplash) {
				camera.screenToRay(pendingSplash.x, pendingSplash.y, ray);
				press[0] = ray.direction[0] as number;
				press[1] = ray.direction[1] as number;
				press[2] = ray.direction[2] as number;
				hasPress = true;
				pendingSplash = null;
				if (!run) {
					run = true;
					ctx.page.post('run', true);
				}
			}

			if (run) {
				if (dirty) {
					const k = 1 - Math.exp(-dt * 3.4);
					p.swell += (target.swell - p.swell) * k;
					p.chop += (target.chop - p.chop) * k;
					p.pinch += (target.pinch - p.pinch) * k;
					p.rate += (target.rate - p.rate) * k;
					p.foam += (target.foam - p.foam) * k;
					p.spray += (target.spray - p.spray) * k;
					p.ripples += (target.ripples - p.ripples) * k;
					applyWeather();
					render.setPassEnabled(initPass, true);
					initPrimed = false;
					dirty = Math.abs(target.swell - p.swell) > 0.001;
				}
				const dtScaled = dt * p.rate;
				simTime = (simTime + dtScaled) % LOOP;
				foamVec[0] = 0.07 + 0.26 * p.foam;
				partClock[1] = p.spray;
				assembleValues[0] = p.pinch;
				assembleValues[1] = dtScaled;
				assembleValues[2] = 0.51;
			}

			// Keep the spectrum pass on until a drawn frame has run it, then stop it while the weather holds.
			if (!capture && ctx.time.frame > 1 && !dirty) {
				if (initPrimed) {
					if (mayDisableInit) {
						render.setPassEnabled(initPass, false);
						mayDisableInit = false;
					}
				} else {
					initPrimed = true;
					mayDisableInit = true;
				}
			}

			// The sky bakes once, then its passes stop while their textures stay.
			if (!capture && ctx.time.frame > 1) {
				if (!skyPrimed) {
					skyPrimed = true;
					mayDisableSky = true;
				} else if (mayDisableSky) {
					render.setPassEnabled(skyRawPass, false);
					render.setPassEnabled(skyAtlasPass, false);
					render.setPassEnabled(skyPanoPass, false);
					mayDisableSky = false;
				}
			}

			// The simulation's uniforms for this frame.
			const base = fieldTex.layer;
			mipValues[0]![2] = base;
			render.setPassUniforms(mipPasses[0] as ReturnType<typeof render.addPass>, mipValues[0] as number[]);
			evolveValues[4] = simTime;
			render.setPassUniforms(evolvePass, evolveValues);
			render.setPassUniforms(assemblePass, assembleValues);
			if (!capture) assembleValues[3] = 0;

			// The camera's probes: nine wave heights and a ray hit for the next splash ring.
			probeValues[8] = 0;
			probeValues[9] = h;
			probeValues[10] = 0;
			probeValues[7] = base;
			if (!busy) {
				let usedPress = false;
				if (hasPress) {
					probeValues[4] = press[0] as number;
					probeValues[5] = press[1] as number;
					probeValues[6] = press[2] as number;
					hasPress = false;
					usedPress = true;
				} else {
					probeValues[4] = 0;
					probeValues[5] = 1;
					probeValues[6] = 0;
				}
				render.setPassUniforms(probePass, probeValues);
				busy = true;
				render
					.readPass(probePass, { x: 0, y: 0, width: 10, height: 1 })
					.then((result) => {
						const data = result.data;
						for (let i = 0; i < 40; i++) {
							const value = data[i] as number;
							frameData[i] = Number.isFinite(value) ? value : 0;
						}
						initialized = true;
						if (usedPress && (frameData[39] as number) > 0.5) {
							hitVec[0] = frameData[36] as number;
							hitVec[1] = frameData[37] as number;
							hitVec[2] = frameData[38] as number;
							hitVec[3] = simTime;
							surfaceMaterial.setUniform('hit', hitVec);
							particlesMaterial.setUniform('hit', hitVec);
						}
					})
					.catch(() => {
						// A stopped engine or a missing pass ends the probe; the camera keeps its height.
					})
					.finally(() => {
						busy = false;
					});
			}

			if (capture) {
				h = capturePose.h;
				tilt = capturePose.tilt;
				roll = capturePose.roll;
			} else if (initialized) updateBuoyancy(dt);

			const gridScale = Math.max(1, Math.abs(h) / 2);
		if (!Number.isFinite(h)) h = 2.25;
			clockVec[0] = simTime;
			clockVec[1] = 0;
			clockVec[2] = simWind;
			clockVec[3] = gridScale;
			renderVec[0] = TWO_PI / ANGULAR;
			renderVec[1] = 0.017;
			renderVec[2] = 60;
			renderVec[3] = base;
			surfaceMaterial.setUniform('clock', clockVec);
			surfaceMaterial.setUniform('render', renderVec);
			surfaceMaterial.setUniform('foam', foamVec);
			partClock[0] = simTime;
			partClock[2] = base;
			particlesMaterial.setUniform('clock', partClock);

			camera.setPosition(0, h, 0);
			skyMesh.setPosition(0, h, 0);
			camera.lookAt(0.104, h + tilt - 0.065, -1);
			camera.rotateZ(roll);
		},
	};
});
