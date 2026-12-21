// Fragment form of the spectrum start for WebGL2.
struct Uniforms {
    u0: vec4f,
    u1: vec4f,
    u2: vec4f,
    u3: vec4f,
    u4: vec4f,
    u5: vec4f,
    u6: vec4f,
}

const GRID: i32 = 256;
const PI: f32 = 3.14159265359;
const G: f32 = 9.81;
const SURFACE_TENSION: f32 = 7.4e-5;

fn pick(v: vec4f, i: i32) -> f32 {
    if (i == 0) { return v.x; }
    if (i == 1) { return v.y; }
    if (i == 2) { return v.z; }
    return v.w;
}

fn omega(k: f32) -> f32 {
    return sqrt(G * k + SURFACE_TENSION * k * k * k);
}

fn pcg2d(v0: vec2u) -> vec2u {
    var v = v0 * 1664525u + vec2u(1013904223u);
    v.x += v.y * 1664525u;
    v.y += v.x * 1664525u;
    v ^= v >> vec2u(16u);
    v.x += v.y * 1664525u;
    v.y += v.x * 1664525u;
    v ^= v >> vec2u(16u);
    return v;
}

fn gauss(id: vec2i, c: i32) -> vec2f {
    let h = pcg2d(
        vec2u(u32(id.x), u32(id.y)) + vec2u(u32(c) * 7919u, u32(c) * 104729u) + vec2u(1337u)
    );
    let u1 = (f32(h.x) + 1.0) / 4294967296.0;
    let u2 = f32(h.y) / 4294967296.0;
    return sqrt(-2.0 * log(u1)) * vec2f(cos(2.0 * PI * u2), sin(2.0 * PI * u2));
}

fn jonswap(w: f32, a: vec4f, b: vec4f) -> f32 {
    let wp = b.y;
    let sigma = select(0.09, 0.07, w <= wp);
    let r = exp(-(w - wp) * (w - wp) / (2.0 * sigma * sigma * wp * wp));
    let iw = 1.0 / w;
    let q = wp * iw;
    return a.x * b.x * G * G * iw * iw * iw * iw * iw * exp(-1.25 * q * q * q * q) * pow(b.z, r);
}

fn normalisation(s: f32) -> f32 {
    let s2 = s * s;
    let s3 = s2 * s;
    let s4 = s3 * s;
    if (s < 5.0) {
        return -0.000564 * s4 + 0.00776 * s3 - 0.044 * s2 + 0.192 * s + 0.163;
    }
    return -4.80e-08 * s4 + 1.07e-05 * s3 - 9.53e-04 * s2 + 5.90e-02 * s + 3.93e-01;
}

fn directional(theta: f32, w: f32, a: vec4f, b: vec4f) -> f32 {
    let x = w / b.y;
    var s = select(6.97 * pow(x, 5.0), 9.77 * pow(x, -2.5), x > 1.0);
    s += 16.0 * tanh(min(x, 20.0)) * a.w * a.w;
    let t = theta - a.y;
    let cosine2s = normalisation(s) * pow(abs(cos(0.5 * t)), 2.0 * s);
    return mix(2.0 / PI * cos(t) * cos(t), cosine2s, a.z);
}

fn spectrum(id: vec2i, c: i32) -> vec2f {
    let length_c = pick(uniforms.u0, c);
    let dk = 2.0 * PI / length_c;
    let k = vec2f(f32(id.x - GRID / 2), f32(id.y - GRID / 2)) * dk;
    let kl = length(k);
    var lo = 1e-4;
    if (c > 0) { lo = pick(uniforms.u1, c - 1); }
    var hi = 1e4;
    if (c < 3) { hi = pick(uniforms.u1, c); }
    if (kl < lo || kl > hi) { return vec2f(0.0); }
    let w = omega(kl);
    let dwdk = (G + 3.0 * SURFACE_TENSION * kl * kl) / (2.0 * w);
    let theta = atan2(k.y, k.x);
    var s = 0.0;
    if (uniforms.u2.x > 0.0) {
        let fade = select(uniforms.u3.w, uniforms.u6.x, c == 3);
        s += jonswap(w, uniforms.u2, uniforms.u3)
            * directional(theta, w, uniforms.u2, uniforms.u3) * exp(-fade * fade * kl * kl);
    }
    if (uniforms.u4.x > 0.0) {
        let fade = select(uniforms.u5.w, uniforms.u6.x, c == 3);
        s += jonswap(w, uniforms.u4, uniforms.u5)
            * directional(theta, w, uniforms.u4, uniforms.u5) * exp(-fade * fade * kl * kl);
    }
    return gauss(id, c) * sqrt(2.0 * s * dwdk / kl * dk * dk);
}

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let c = i32(input.layer);
    let a = spectrum(p, c);
    let b = spectrum(vec2i((GRID - p.x) % GRID, (GRID - p.y) % GRID), c);
    return vec4f(a, b.x, -b.y);
}
