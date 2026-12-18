import null3d from '@null3d/vite-plugin';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [null3d({ shaders: { list: 'shaders.list' }, urlSwitches: true })],
	build: { outDir: '../out/null3d', emptyOutDir: true },
	server: { fs: { allow: ['..'] } },
});
