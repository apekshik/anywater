require('fs').mkdirSync('out', { recursive: true });
const { chromium } = require('playwright');
const startServer = require('./null3d-server.cjs');

(async () => {
	const server = await startServer();
	const browser = await chromium.launch({ channel: 'chrome', headless: true });
	try {
		const errors = [];
		const watch = (page) => {
			page.on('pageerror', (error) => errors.push(error.message));
			page.on('console', (message) => {
				if (message.type() === 'error') errors.push(message.text());
			});
		};
		const p = await browser.newPage({ viewport: { width: 960, height: 540 } });
		watch(p);
		await p.goto(server.url);
		await p.waitForFunction(() => window.__awEngine, null, { timeout: 60000 });
		await p.waitForTimeout(1200);
		await p.screenshot({ path: 'out/null3d.png' });
		await p.getByText('Harbor', { exact: true }).click({ timeout: 10000 });
		await p.waitForTimeout(1800);
		await p.getByText('Buoyancy on').click();
		await p.mouse.click(455, 350);
		await p.waitForTimeout(350);
		await p.screenshot({ path: 'out/null3d-harbor.png' });
		await p.getByText('Windsea', { exact: true }).click();
		await p.getByText('Pause', { exact: true }).click();
		console.log(await p.locator('button').allTextContents(), errors.length);
		await p.setViewportSize({ width: 390, height: 844 });
		await p.getByText('Play', { exact: true }).click();
		await p.waitForTimeout(500);
		await p.screenshot({ path: 'out/null3d-mobile.png' });
		if (errors.length) throw new Error(errors.join(' ').slice(0, 450));

		const gl = await browser.newPage({ viewport: { width: 960, height: 540 } });
		watch(gl);
		await gl.goto(server.url + '?gpu=webgl2');
		await gl.waitForFunction(() => window.__awEngine?.capabilities?.tier === 'webgl2', null, { timeout: 60000 });
		await gl.waitForTimeout(1600);
		await gl.screenshot({ path: 'out/null3d-webgl2.png' });
		if (errors.length) throw new Error(errors.join(' ').slice(0, 450));
		console.log('null3D interaction and WebGL2 checks passed');
	} finally {
		await browser.close();
		await server.close();
	}
})().catch((error) => {
	console.error(error);
	process.exitCode = 1;
});
