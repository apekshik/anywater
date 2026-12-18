// The types of probe.frag.wgsl, which the null3D Vite plugin writes when it compiles the file.
// Edit the WGSL, not this file.
import type { CompiledEffect } from '@null3d/vite-plugin';

declare const shader: CompiledEffect<
	{
		readonly u0: 'vec4f';
		readonly u1: 'vec4f';
		readonly u2: 'vec4f';
	},
	'field'
>;
export default shader;
