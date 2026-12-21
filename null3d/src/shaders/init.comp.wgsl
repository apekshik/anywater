// The starting spectrum of the four wave cascades: JONSWAP wind sea plus a swell, each with its own
// spread of directions, packed as two conjugate Gaussian pairs per texel. One layer per cascade.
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
    let length_c = pick(block.u0, c);
    let dk = 2.0 * PI / length_c;
    let k = vec2f(f32(id.x - GRID / 2), f32(id.y - GRID / 2)) * dk;
    let kl = length(k);
    var lo = 1e-4;
    if (c > 0) { lo = pick(block.u1, c - 1); }
    var hi = 1e4;
    if (c < 3) { hi = pick(block.u1, c); }
    if (kl < lo || kl > hi) { return vec2f(0.0); }
    let w = omega(kl);
    let dwdk = (G + 3.0 * SURFACE_TENSION * kl * kl) / (2.0 * w);
    let theta = atan2(k.y, k.x);
    var s = 0.0;
    if (block.u2.x > 0.0) {
        let fade = select(block.u3.w, block.u6.x, c == 3);
        s += jonswap(w, block.u2, block.u3) * directional(theta, w, block.u2, block.u3)
            * exp(-fade * fade * kl * kl);
    }
    if (block.u4.x > 0.0) {
        let fade = select(block.u5.w, block.u6.x, c == 3);
        s += jonswap(w, block.u4, block.u5) * directional(theta, w, block.u4, block.u5)
            * exp(-fade * fade * kl * kl);
    }
    return gauss(id, c) * sqrt(2.0 * s * dwdk / kl * dk * dk);
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    if (p.x >= GRID || p.y >= GRID) { return; }
    let c = i32(gid.z);
    let a = spectrum(p, c);
    let b = spectrum(vec2i((GRID - p.x) % GRID, (GRID - p.y) % GRID), c);
    textureStore(output, p, gid.z, vec4f(a, b.x, -b.y));
}
