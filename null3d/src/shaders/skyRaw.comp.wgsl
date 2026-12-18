// Bakes the mirrored reflection sky panorama from the 1536 x 768 raw sky, as the original's
// reflection map does, capped at 64.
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
@group(1) @binding(0) var pano: texture_2d_array<f32>;

fn samplePano(u: f32, v: f32) -> vec3f {
    let qx = u * 1536.0 - 0.5;
    let qy = v * 768.0 - 0.5;
    let bx = i32(floor(qx));
    let by = i32(floor(qy));
    let fx = qx - floor(qx);
    let fy = qy - floor(qy);
    let x0 = clamp(bx, 0, 1535);
    let x1 = clamp(bx + 1, 0, 1535);
    let y0 = clamp(by, 0, 767);
    let y1 = clamp(by + 1, 0, 767);
    let a = textureLoad(pano, vec2i(x0, y0), 0, 0).rgb;
    let b = textureLoad(pano, vec2i(x1, y0), 0, 0).rgb;
    let c = textureLoad(pano, vec2i(x0, y1), 0, 0).rgb;
    let d = textureLoad(pano, vec2i(x1, y1), 0, 0).rgb;
    return mix(mix(a, b, fx), mix(c, d, fx), fy);
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    if (p.x >= 1024 || p.y >= 512) { return; }
    let u = (f32(p.x) + 0.5) / 1024.0;
    var v = (f32(p.y) + 0.5) / 512.0;
    if (v < 0.5) { v = 1.0 - v; }
    let col = min(samplePano(u, v), vec3f(64.0));
    textureStore(output, p, 0u, vec4f(col, 1.0));
}
