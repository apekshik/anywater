// One stage of the inverse transform (Stockham radix-2), for all four cascades. Layers 0 to 3 hold
// the first output pair and layers 4 to 7 the second can be read from the same source layers.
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

const GRID: i32 = 256;
const PI: f32 = 3.14159265359;

fn cmul(a: vec2f, b: vec2f) -> vec2f {
    return vec2f(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x);
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    if (p.x >= GRID || p.y >= GRID) { return; }
    let layer = i32(gid.z);
    let c = layer % 4;
    let part = layer / 4;
    let sub = i32(block.u0.x);
    let vertical = i32(block.u0.y) == 1;
    var i = p.x;
    if (vertical) { i = p.y; }
    let hs = sub >> 1;
    let e = (i / sub) * hs + (i & (hs - 1));
    var pe = vec2i(0, 0);
    var po = vec2i(0, 0);
    if (vertical) {
        let base = p.y - i;
        pe = vec2i(p.x, base + e);
        po = vec2i(p.x, base + e + GRID / 2);
    } else {
        pe = vec2i(e, p.y);
        po = vec2i(e + GRID / 2, p.y);
    }
    let a = 2.0 * PI * f32(i & (sub - 1)) / f32(sub);
    let tw = vec2f(cos(a), sin(a));
    var outv: vec4f;
    if (part == 0) {
        let e0 = textureLoad(source, pe, c, 0);
        let o0 = textureLoad(source, po, c, 0);
        outv = vec4f(e0.xy + cmul(tw, o0.xy), e0.zw + cmul(tw, o0.zw));
    } else {
        let e1 = textureLoad(source, pe, c + 4, 0);
        let o1 = textureLoad(source, po, c + 4, 0);
        outv = vec4f(e1.xy + cmul(tw, o1.xy), e1.zw + cmul(tw, o1.zw));
    }
    textureStore(output, p, gid.z, outv);
}
