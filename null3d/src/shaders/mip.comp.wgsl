// One level of the wave maps' mip pyramid: each output texel is the average of a 2 x 2 block of
// the level before. Layers 0 to 2 hold displacement cascades 0 to 2, layers 3 to 6 slopes 0 to 3.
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
@group(1) @binding(0) var source: texture_2d_array<f32>;

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    let size = i32(block.drawn.x);
    let k = i32(gid.z);
    if (p.x >= size || p.y >= size || k >= 7) { return; }
    let fromField = block.u0.y > 0.5;
    var base = 0;
    if (fromField) { base = i32(block.u0.z); }
    var srcLayer = base + k;
    if (fromField && k >= 3) { srcLayer = base + k + 1; }
    let a = textureLoad(source, p * 2, srcLayer, 0);
    let b = textureLoad(source, p * 2 + vec2i(1, 0), srcLayer, 0);
    let c = textureLoad(source, p * 2 + vec2i(0, 1), srcLayer, 0);
    let d = textureLoad(source, p * 2 + vec2i(1, 1), srcLayer, 0);
    textureStore(output, p, gid.z, (a + b + c + d) * 0.25);
}
