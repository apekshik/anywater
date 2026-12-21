// Packs reflection sky mip levels 1 through 7 into a 528 by 272 array of two layers: layer 0 holds
// level 1, layer 1 holds levels 2 through 7 in a row. Each tile carries a duplicated border texel
// so the hardware linear filter repeats it across the tile's edges.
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


fn skyBlock(x: i32, y: i32) -> vec3f {
    var sum = vec3f(0.0);
    for (var yy = 0; yy < 32; yy++) {
        for (var xx = 0; xx < 32; xx++) {
            sum += textureLoad(source, vec2i(x * 32 + xx, y * 32 + yy), 0, 0).rgb;
        }
    }
    return sum / 1024.0;
}

fn skyLevel5(u: f32, v: f32) -> vec3f {
    let qx = u * 32.0 - 0.5;
    let qy = v * 16.0 - 0.5;
    let bx = i32(floor(qx));
    let by = i32(floor(qy));
    let fx = qx - floor(qx);
    let fy = qy - floor(qy);
    let x0 = ((bx % 32) + 32) % 32;
    let x1 = (x0 + 1) % 32;
    let y0 = clamp(by, 0, 15);
    let y1 = clamp(by + 1, 0, 15);
    let a = skyBlock(x0, y0);
    let b = skyBlock(x1, y0);
    let c = skyBlock(x0, y1);
    let d = skyBlock(x1, y1);
    return mix(mix(a, b, fx), mix(c, d, fx), fy);
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    let layer = i32(gid.z);
    if (p.x >= 528 || p.y >= 272) { return; }
    if (layer == 0 && p.x == 514 && p.y == 0) {
        let v = asin(0.8) * 0.31830988618 + 0.5;
        let ambient = 0.5 * (skyLevel5(0.75, v) + skyLevel5(0.25, v));
        textureStore(output, p, 0u, vec4f(ambient, 0.0));
        return;
    }
    var offset = vec2i(0, 0);
    var size = vec2i(0, 0);
    var span = 0;
    if (layer == 0) {
        if (p.x >= 514 || p.y >= 258) {
            textureStore(output, p, gid.z, vec4f(0.0));
            return;
        }
        offset = vec2i(0, 0);
        size = vec2i(512, 256);
        span = 2;
    } else if (p.x < 258 && p.y < 130) {
        offset = vec2i(0, 0);
        size = vec2i(256, 128);
        span = 4;
    } else if (p.x >= 258 && p.x < 388 && p.y < 66) {
        offset = vec2i(258, 0);
        size = vec2i(128, 64);
        span = 8;
    } else if (p.x >= 388 && p.x < 454 && p.y < 34) {
        offset = vec2i(388, 0);
        size = vec2i(64, 32);
        span = 16;
    } else if (p.x >= 454 && p.x < 488 && p.y < 18) {
        offset = vec2i(454, 0);
        size = vec2i(32, 16);
        span = 32;
    } else if (p.x >= 488 && p.x < 506 && p.y < 10) {
        offset = vec2i(488, 0);
        size = vec2i(16, 8);
        span = 64;
    } else if (p.x >= 506 && p.x < 516 && p.y < 6) {
        offset = vec2i(506, 0);
        size = vec2i(8, 4);
        span = 128;
    } else {
        textureStore(output, p, gid.z, vec4f(0.0));
        return;
    }
    let lp = p - offset;
    let local = vec2i(((lp.x - 1) % size.x + size.x) % size.x, clamp(lp.y - 1, 0, size.y - 1));
    var sum = vec3f(0.0);
    for (var yy = 0; yy < span; yy++) {
        for (var xx = 0; xx < span; xx++) {
            let base = local * span + vec2i(xx, yy);
            sum += textureLoad(source, base, 0, 0).rgb;
        }
    }
    textureStore(output, p, gid.z, vec4f(sum / f32(span * span), 1.0));
}
