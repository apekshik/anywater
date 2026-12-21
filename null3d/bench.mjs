// Compares uncapped frame rates of the Three.js and null3D live ocean pages at one viewport.
// Run on a quiet machine: other GPU work stretches individual windows. Usage:
//   node null3d/bench.mjs [width] [height] [rounds]
import { createRequire } from 'module';
import { pathToFileURL } from 'url';
import { chromium } from 'playwright';

const require = createRequire(import.meta.url);
const startServer = require('../tests/null3d-server.cjs');

const width = Number(process.argv[2] ?? 1280);
const height = Number(process.argv[3] ?? 720);
const rounds = Number(process.argv[4] ?? 8);
const windowSeconds = 0.6;
const chrome = {
	channel: 'chrome',
	headless: true,
	args: [
		'--disable-gpu-vsync',
		'--disable-frame-rate-limit',
		'--enable-webgpu-developer-features',
		'--disable-dawn-features=timestamp_quantization',
	],
};

const median = (values) => {
	const sorted = [...values].sort((a, b) => a - b);
	return sorted[Math.floor(sorted.length / 2)];
};

const server = await startServer();
const browser = await chromium.launch(chrome);
try {
	const three = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
	await three.addInitScript(() => {
		window.__frames = 0;
		const original = window.requestAnimationFrame.bind(window);
		window.requestAnimationFrame = (callback) =>
			original((time) => {
				callback(time);
				const canvas = document.querySelector('canvas');
				if (canvas) {
					const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
					if (gl) gl.finish();
				}
				window.__frames++;
			});
	});
	await three.goto(pathToFileURL(process.cwd() + '/index.html').href);
	await three.waitForFunction(() => document.querySelector('canvas')?.width > 0);
	await three.waitForTimeout(3500);
	const threeRates = [];
	for (let i = 0; i < rounds; i++) {
		const rate = await three.evaluate(
			(seconds) =>
				new Promise((resolve) => {
					const frames = window.__frames;
					const start = performance.now();
					setTimeout(() => {
						const elapsed = (performance.now() - start) / 1000;
						resolve((window.__frames - frames) / elapsed);
					}, seconds * 1000);
				}),
			windowSeconds,
		);
		threeRates.push(rate);
	}
	await three.close();

	const null3d = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
	await null3d.goto(server.url);
	await null3d.waitForFunction(() => window.__awEngine, null, { timeout: 60000 });
	await null3d.waitForTimeout(4000);
	const nullRates = [];
	const gpuTimes = [];
	for (let i = 0; i < rounds; i++) {
		const measured = await null3d.evaluate((seconds) => window.__awEngine.measure(seconds), windowSeconds);
		nullRates.push(measured.presentedFps);
		if (measured.gpuMs) gpuTimes.push(measured.gpuMs.median);
	}
	await null3d.close();

	console.log(`three.js ${width}x${height}: ${threeRates.map((v) => v.toFixed(0)).join(' ')} fps; median ${median(threeRates).toFixed(1)}, max ${Math.max(...threeRates).toFixed(1)}`);
	console.log(`null3D   ${width}x${height}: ${nullRates.map((v) => v.toFixed(0)).join(' ')} fps; median ${median(nullRates).toFixed(1)}, max ${Math.max(...nullRates).toFixed(1)}`);
	if (gpuTimes.length) console.log(`null3D GPU frame time: median ${median(gpuTimes).toFixed(2)} ms, min ${Math.min(...gpuTimes).toFixed(2)} ms`);
} finally {
	await browser.close();
	await server.close();
}
