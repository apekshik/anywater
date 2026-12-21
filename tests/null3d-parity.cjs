const fs = require('fs');
fs.mkdirSync('out', { recursive: true });
const { chromium } = require('playwright');
const { pathToFileURL } = require('url');
const startServer = require('./null3d-server.cjs');

async function compare(page, first, second) {
	return page.evaluate(
		async ({ a, b }) => {
			const load = (data) =>
				new Promise((resolve, reject) => {
					const image = new Image();
					image.onload = () => resolve(image);
					image.onerror = reject;
					image.src = 'data:image/png;base64,' + data;
				});
			const [imgA, imgB] = await Promise.all([load(a), load(b)]);
			if (imgA.width !== imgB.width || imgA.height !== imgB.height) {
				throw new Error(`image sizes differ: ${imgA.width}x${imgA.height} and ${imgB.width}x${imgB.height}`);
			}
			const canvasA = document.createElement('canvas');
			const canvasB = document.createElement('canvas');
			canvasA.width = canvasB.width = imgA.width;
			canvasA.height = canvasB.height = imgA.height;
			const contextA = canvasA.getContext('2d');
			const contextB = canvasB.getContext('2d');
			contextA.drawImage(imgA, 0, 0);
			contextB.drawImage(imgB, 0, 0);
			const pixelsA = contextA.getImageData(0, 0, imgA.width, imgA.height).data;
			const pixelsB = contextB.getImageData(0, 0, imgB.width, imgB.height).data;
			let sum = 0;
			let max = 0;
			for (let i = 0; i < pixelsA.length; i += 4) {
				for (let c = 0; c < 3; c++) {
					const d = Math.abs(pixelsA[i + c] - pixelsB[i + c]);
					sum += d;
					if (d > max) max = d;
				}
			}
			return { mean: sum / ((pixelsA.length / 4) * 3), max, width: imgA.width, height: imgA.height };
		},
		{ a: first.toString('base64'), b: second.toString('base64') },
	);
}

async function capture(browser, url, ready, timeout) {
	const page = await browser.newPage({ viewport: { width: 2048, height: 858 }, deviceScaleFactor: 1 });
	const errors = [];
	page.on('pageerror', (error) => errors.push(error.message));
	await page.goto(url);
	await page.waitForFunction(ready, null, { timeout });
	await page.waitForTimeout(250);
	const image = await page.screenshot();
	const pose = await page.evaluate(() => window.__awCapturePose ?? null);
	await page.close();
	if (errors.length) throw new Error(errors.join(' '));
	return { image, pose };
}

(async () => {
	const server = await startServer();
	const browser = await chromium.launch({ channel: 'chrome', headless: true });
	try {
		const reference = pathToFileURL(process.cwd() + '/index.html').href + '?capture';
		const refPage = await browser.newPage({ viewport: { width: 2048, height: 858 }, deviceScaleFactor: 1 });
		await refPage.goto(reference);
		await refPage.waitForFunction(() => typeof window.captureFrame === 'function', null, { timeout: 60000 });
		const pose = await refPage.evaluate(() => {
			const [, pose] = window.captureFrame();
			for (const el of document.querySelectorAll('header, footer')) el.style.display = 'none';
			return { time: pose[0], h: pose[1], tilt: pose[2], roll: pose[3] };
		});
		await refPage.waitForTimeout(250);
		const refImage = await refPage.screenshot({ path: 'out/null3d-ref.png' });
		await refPage.close();

		const steps = Math.round((pose.time - 64.1) * 24);
		const query = `?capture&steps=${steps}&h=${pose.h}&tilt=${pose.tilt}&roll=${pose.roll}`;
		const gpu = await capture(browser, server.url + query, () => window.__awCaptureDone === true, 60000);
		fs.writeFileSync('out/null3d-webgpu.png', gpu.image);
		const judge = await browser.newPage();
		const gpuDiff = await compare(judge, refImage, gpu.image);
		console.log('WebGPU mean difference', gpuDiff.mean.toFixed(2), 'max', gpuDiff.max, `${gpuDiff.width}x${gpuDiff.height}`);
		if (gpuDiff.mean > 5) throw new Error(`WebGPU mean difference ${gpuDiff.mean.toFixed(2)} exceeds 5`);

		const gl = await capture(browser, server.url + '?gpu=webgl2' + '&' + query.slice(1), () => window.__awCaptureDone === true, 60000);
		fs.writeFileSync('out/null3d-webgl2.png', gl.image);
		const glDiff = await compare(judge, refImage, gl.image);
		console.log('WebGL2 mean difference', glDiff.mean.toFixed(2), 'max', glDiff.max);
		if (glDiff.mean > 7) throw new Error(`WebGL2 mean difference ${glDiff.mean.toFixed(2)} exceeds 7`);
		await judge.close();
		const report = {
			reference: 'Three.js live ocean',
			camera: pose,
			size: [gpuDiff.width, gpuDiff.height],
			webgpu: { meanChannelDifference: +gpuDiff.mean.toFixed(3), maxChannelDifference: gpuDiff.max },
			webgl2: { meanChannelDifference: +glDiff.mean.toFixed(3), maxChannelDifference: glDiff.max },
		};
		fs.writeFileSync('verification/null3d.json', JSON.stringify(report, null, 1) + '\n');
		console.log('null3D parity checks passed');
	} finally {
		await browser.close();
		await server.close();
	}
})().catch((error) => {
	console.error(error);
	process.exitCode = 1;
});
