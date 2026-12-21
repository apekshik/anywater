// Fragment form of the spectrum evolution for WebGL2.
struct Uniforms {
    u0: vec4f,
    u1: vec4f,
}

var h0tex: texture_2d_array<f32>;

const GRID: i32 = 256;
const PI: f32 = 3.14159265359;
const G: f32 = 9.81;
const SURFACE_TENSION: f32 = 7.4e-5;
const LOOP: f32 = 300.0;

fn pick(v: vec4f, i: i32) -> f32 {
    if (i == 0) { return v.x; }
    if (i == 1) { return v.y; }
    if (i == 2) { return v.z; }
    return v.w;
}

fn cmul(a: vec2f, b: vec2f) -> vec2f {
    return vec2f(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x);
}

fn omega(k: f32) -> f32 {
    return sqrt(G * k + SURFACE_TENSION * k * k * k);
}

fn pack2(a: vec2f, b: vec2f) -> vec2f {
    return vec2f(a.x - b.y, a.y + b.x);
}

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let layer = i32(input.layer);
    let c = layer % 4;
    let part = layer / 4;
    let length_c = pick(uniforms.u0, c);
    let k = vec2f(f32(p.x - GRID / 2), f32(p.y - GRID / 2)) * (2.0 * PI / length_c);
    let kl = length(k);
    var ik = 0.0;
    if (kl > 1e-6) { ik = 1.0 / kl; }
    let w0 = 2.0 * PI / LOOP;
    let ph = 2.0 * PI * fract(floor(omega(kl) / w0) * (uniforms.u1.x / LOOP));
    let e = vec2f(cos(ph), sin(ph));
    let h0 = textureLoad(h0tex, p, c, 0);
    let h = cmul(h0.xy, e) + cmul(h0.zw, vec2f(e.x, -e.y));
    let ih = vec2f(-h.y, h.x);
    let dx = ih * k.x * ik;
    let dz = ih * k.y * ik;
    let dxdx = -h * k.x * k.x * ik;
    let dzdz = -h * k.y * k.y * ik;
    let dxdz = -h * k.x * k.y * ik;
    let dydx = ih * k.x;
    let dydz = ih * k.y;
    if (part == 0) {
        return vec4f(pack2(dx, dz), pack2(h, dxdz));
    }
    return vec4f(pack2(dydx, dydz), pack2(dxdx, dzdz));
}
