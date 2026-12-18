// Per cascade: displacement (x, y, z) with how folded the surface is in w, and slopes with their
// squares. Layers 0 to 3 hold the displacement of cascades 0 to 3, layers 4 to 7 the slopes. The
// previous state's displacement layer holds the fold history that foam decays from.
struct ComputeBlock {
    size: vec4f,
    clock: vec4f,
    inverseProjection: mat4x4f,
    u0: vec4f,
    u1: vec4f,
    u2: vec4f,
    u3: vec4f,
    u4: vec4f,
    u5: vec4f,
    u6: vec4f,
    u7: vec4f,
    drawn: vec4f,
    bloom: vec4f,
}

@group(0) @binding(0) var<uniform> block: ComputeBlock;
@group(0) @binding(1) var output: texture_storage_2d_array<rgba16float, write>;
@group(0) @binding(2) var historyTex: texture_2d_array<f32>;
@group(1) @binding(0) var source: texture_2d_array<f32>;

const GRID: i32 = 256;

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    if (p.x >= GRID || p.y >= GRID) { return; }
    let layer = i32(gid.z);
    let c = layer % 4;
    let isSlope = layer >= 4;
    var s = 1.0;
    if (((p.x + p.y) & 1) != 0) { s = -1.0; }
    let a = textureLoad(source, p, c, 0) * s;
    let b = textureLoad(source, p, c + 4, 0) * s;
    let lambda = block.u0.x;
    let dxx = lambda * b.z;
    let dzz = lambda * b.w;
    let dxz = lambda * a.w;
    let jac = (1.0 + dxx) * (1.0 + dzz) - dxz * dxz;
    let slope = b.xy / max(vec2f(1.0 + dxx, 1.0 + dzz), vec2f(0.2));
    var prev = textureLoad(historyTex, p, c, 0).w;
    if (block.u0.w > 0.5) { prev = 1.0; }
    var turb = min(jac, prev + block.u0.y * block.u0.z / max(jac, 0.5));
    if (block.u1.x > 0.5) { turb = prev; }
    var outv: vec4f;
    if (isSlope) {
        outv = vec4f(slope, slope * slope);
    } else {
        outv = vec4f(lambda * a.x, a.z, lambda * a.y, turb);
    }
    textureStore(output, p, gid.z, outv);
}
