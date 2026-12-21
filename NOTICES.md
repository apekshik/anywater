# Third-party notices

- The vendored [sea.js](web/vendor/sea.js) snapshot is identified by [revision](web/vendor/revision.txt). It includes work derived from Humpalumps' Ultra Water and Dave Hoskins' Hash without Sine. The [MIT notice](web/vendor/ultra-water.txt) is also embedded in the matched and live pages.
- The generated pages embed Three.js r180 and its MIT license. See [Three.js](https://github.com/mrdoob/three.js/tree/r180).
- The Blender and Unreal Engine marks in the comparison identify the renderers. They belong to their respective owners. The graphics source uses the monochrome Blender logo and the Unreal Editor About mark.
- The original v0.1.0 release films used EasyWaterscape in the Unreal render. The original scripts referenced SM_EWS_MeshTile_256 (surface grid), T_SwellWaves_N_02 (ripples), T_FoamTile_01 (foam breakup) and T_SeaCurrent_Noises_01 (sky noise). No EasyWaterscape packages are distributed here. The current generators use Geometry Script and procedural HLSL for all four roles.
- The source for the title treatment references locally installed fonts. Font files are not distributed.
- The null3D port uses `@null3d/engine`, `@null3d/vite-plugin` and `@null3d/cli` 0.3.1, available under either the Apache License 2.0 or the MIT license, and Vite 8.3.1 under the MIT license. The production build writes the engine's third-party notices beside the page in `out/null3d`.
