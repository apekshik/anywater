// Serves out/null3d with the cross-origin isolation headers that null3D worker threads need.
const fs = require('fs');
const http = require('http');
const path = require('path');

const ROOT = path.resolve(__dirname, '../out/null3d');
const TYPES = {
	'.html': 'text/html; charset=utf-8',
	'.js': 'text/javascript; charset=utf-8',
	'.mjs': 'text/javascript; charset=utf-8',
	'.css': 'text/css; charset=utf-8',
	'.json': 'application/json; charset=utf-8',
	'.wasm': 'application/wasm',
	'.bin': 'application/octet-stream',
};

module.exports = () =>
	new Promise((resolve, reject) => {
		if (!fs.existsSync(path.join(ROOT, 'index.html'))) {
			reject(new Error('out/null3d/index.html is missing. Run `npm run build` in null3d first.'));
			return;
		}
		const server = http.createServer((request, response) => {
			const headers = {
				'Cross-Origin-Opener-Policy': 'same-origin',
				'Cross-Origin-Embedder-Policy': 'require-corp',
			};
			const name = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
			if (name === '/favicon.ico') {
				response.writeHead(204, headers);
				response.end();
				return;
			}
			let file = path.join(ROOT, name === '/' ? 'index.html' : name.slice(1));
			if (!file.startsWith(ROOT + path.sep) && file !== path.join(ROOT, 'index.html')) {
				response.writeHead(403, headers);
				response.end();
				return;
			}
			fs.readFile(file, (error, data) => {
				if (error) {
					response.writeHead(404, headers);
					response.end();
					return;
				}
				response.writeHead(200, { ...headers, 'Content-Type': TYPES[path.extname(file)] ?? 'application/octet-stream' });
				response.end(data);
			});
		});
		server.on('error', reject);
		server.listen(0, '127.0.0.1', () => {
			const address = server.address();
			resolve({
				url: `http://127.0.0.1:${address.port}/`,
				close: () => new Promise((done) => server.close(done)),
			});
		});
	});
