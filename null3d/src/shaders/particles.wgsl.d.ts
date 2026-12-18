// The types of particles.wgsl, which the null3D Vite plugin writes when it compiles the file.
// Edit the WGSL, not this file.
import type { CompiledMaterial } from '@null3d/vite-plugin';

declare const shader: CompiledMaterial<
	{
		readonly lengths: 'vec4f';
		readonly clock: 'vec4f';
		readonly hit: 'vec4f';
	},
	'field' | 'probe'
>;
export default shader;
