// Fragment form of one inverse-transform stage for WebGL2.
struct Uniforms {
    u0: vec4f,
}

var source: texture_2d_array<f32>;

const GRID: i32 = 256;
const PI: f32 = 3.14159265359;

fn cmul(a: vec2f, b: vec2f) -> vec2f {
    return vec2f(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x);
}

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let layer = i32(input.layer);
    let c = layer % 4;
    let part = layer / 4;
    let sub = i32(uniforms.u0.x);
    let vertical = i32(uniforms.u0.y) == 1;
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
    if (part == 0) {
        let e0 = textureLoad(source, pe, c, 0);
        let o0 = textureLoad(source, po, c, 0);
        return vec4f(e0.xy + cmul(tw, o0.xy), e0.zw + cmul(tw, o0.zw));
    }
    let e1 = textureLoad(source, pe, c + 4, 0);
    let o1 = textureLoad(source, po, c + 4, 0);
    return vec4f(e1.xy + cmul(tw, o1.xy), e1.zw + cmul(tw, o1.zw));
}
