// The smallest mip levels (4 through 8) packed into a padded 64 by 32 atlas layer per field, and
// the mean squared slope of each cascade in layer 7. Each tile carries one duplicated border texel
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

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    let k = i32(gid.z);
    if (p.x >= 64 || p.y >= 32) { return; }
    if (k == 7) {
        if (p.x >= 2 || p.y >= 2) {
            textureStore(output, p, 7u, vec4f(0.0));
            return;
        }
        let sourceLayer = 3 + p.x + 2 * p.y;
        var sum = 0.0;
        for (var yy = 0; yy < 32; yy++) {
            for (var xx = 0; xx < 32; xx++) {
                let t = textureLoad(source, vec2i(xx, yy), sourceLayer, 0);
                sum += t.z + t.w;
            }
        }
        textureStore(output, p, 7u, vec4f(sum / 1024.0, 0.0, 0.0, 1.0));
        return;
    }
    if (k >= 7) { return; }
    var level = 0;
    var offset = vec2i(0, 0);
    var inner = 0;
    if (p.x < 18 && p.y < 18) {
        level = 4;
        offset = vec2i(0, 0);
        inner = 16;
    } else if (p.x < 28 && p.y < 10) {
        level = 5;
        offset = vec2i(18, 0);
        inner = 8;
    } else if (p.x < 34 && p.y < 6) {
        level = 6;
        offset = vec2i(28, 0);
        inner = 4;
    } else if (p.x < 38 && p.y < 4) {
        level = 7;
        offset = vec2i(34, 0);
        inner = 2;
    } else if (p.x < 41 && p.y < 3) {
        level = 8;
        offset = vec2i(38, 0);
        inner = 1;
    } else {
        textureStore(output, p, gid.z, vec4f(0.0));
        return;
    }
    let lp = p - offset;
    let local = vec2i(((lp.x - 1) % inner + inner) % inner, clamp(lp.y - 1, 0, inner - 1));
    let span = 1 << u32(level - 3);
    var sum = vec4f(0.0);
    for (var yy = 0; yy < span; yy++) {
        for (var xx = 0; xx < span; xx++) {
            let base = local * i32(span) + vec2i(xx, yy);
            sum += textureLoad(source, base, k, 0);
        }
    }
    textureStore(output, p, gid.z, sum / f32(span * span));
}
