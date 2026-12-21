// One whole 256-point inverse FFT along every row or column of a layer, held in workgroup
// memory: eight radix-2 Stockham stages with each stage's values rounded to half precision as a
// texture write would round them. Two workgroups along one axis fold the 256 lines into a
// dispatch no wider than 128 workgroups.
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

var<workgroup> buf0: array<vec4f, 256>;
var<workgroup> buf1: array<vec4f, 256>;

fn cmul(a: vec2f, b: vec2f) -> vec2f {
    return vec2f(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x);
}

fn halfRound(v: vec4f) -> vec4f {
    let a = unpack2x16float(pack2x16float(v.xy));
    let b = unpack2x16float(pack2x16float(v.zw));
    return vec4f(a.x, a.y, b.x, b.y);
}

@compute @workgroup_size(128, 1, 1)
fn main(@builtin(workgroup_id) wid: vec3u, @builtin(local_invocation_id) lid: vec3u) {
    let vertical = block.u0.y > 0.5;
    let layer = i32(wid.z);
    let line = i32(wid.x) * 128 + i32(wid.y);
    let tid = i32(lid.x);
    for (var t = 0; t < 2; t++) {
        let i = tid + 128 * t;
        var pos = vec2i(i, line);
        if (vertical) { pos = vec2i(line, i); }
        buf0[i] = textureLoad(source, pos, layer, 0);
    }
    workgroupBarrier();
    for (var stage = 0; stage < 8; stage++) {
        let sub = 1u << u32(stage + 1);
        let hs = sub >> 1u;
        let even = (stage & 1) == 0;
        for (var t = 0; t < 2; t++) {
            let i = tid + 128 * t;
            let iu = u32(i);
            let e = i32((iu / sub) * hs + (iu & (hs - 1u)));
            let a = 2.0 * PI * f32(iu & (sub - 1u)) / f32(sub);
            let tw = vec2f(cos(a), sin(a));
            var e0: vec4f;
            var o0: vec4f;
            if (even) {
                e0 = buf0[e];
                o0 = buf0[e + 128];
            } else {
                e0 = buf1[e];
                o0 = buf1[e + 128];
            }
            let outv = halfRound(vec4f(e0.xy + cmul(tw, o0.xy), e0.zw + cmul(tw, o0.zw)));
            if (even) {
                buf1[i] = outv;
            } else {
                buf0[i] = outv;
            }
        }
        workgroupBarrier();
    }
    for (var t = 0; t < 2; t++) {
        let i = tid + 128 * t;
        var pos = vec2i(i, line);
        if (vertical) { pos = vec2i(line, i); }
        textureStore(output, pos, layer, buf0[i]);
    }
}
