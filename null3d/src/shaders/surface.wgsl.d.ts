// The types of surface.wgsl, which the null3D Vite plugin writes when it compiles the file.
// Edit the WGSL, not this file.
import type { CompiledMaterial } from '@null3d/vite-plugin';

declare const shader: CompiledMaterial<
	{
		readonly lengths: 'vec4f';
		readonly clock: 'vec4f';
		readonly render: 'vec4f';
		readonly foam: 'vec4f';
		readonly hit: 'vec4f';
	},
	'field' | 'mip1' | 'mip2' | 'mip3' | 'mip4' | 'sky'
>;
export default shader;
