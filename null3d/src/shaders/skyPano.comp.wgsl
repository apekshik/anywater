// Bakes the background dawn sky panorama once, mapped for the display as the original's sky
// shader and tone curve show it.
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

fn skyHash(p: vec2f) -> f32 {
    var p3 = fract(vec3f(p.x, p.y, p.x) * 0.1031);
    p3 = p3 + vec3f(dot(p3, p3.yzx + vec3f(33.33)));
    return fract((p3.x + p3.y) * p3.z);
}

fn skyNoise(p: vec2f) -> f32 {
    let a = floor(p);
    var f = fract(p);
    f = f * f * (vec2f(3.0) - 2.0 * f);
    let low = mix(skyHash(a), skyHash(a + vec2f(1.0, 0.0)), f.x);
    let high = mix(skyHash(a + vec2f(0.0, 1.0)), skyHash(a + vec2f(1.0, 1.0)), f.x);
    return mix(low, high, f.y);
}

fn skyCloud(p0: vec2f) -> f32 {
    var p = p0;
    var n = 0.0;
    var a = 0.54;
    for (var i = 0; i < 7; i++) {
        n += a * skyNoise(p);
        p = vec2f(1.6 * p.x + 1.2 * p.y, -1.2 * p.x + 1.6 * p.y) + vec2f(12.27);
        a *= 0.48;
    }
    return n;
}

fn skyRaw(d: vec3f) -> vec3f {
    let sun = normalize(vec3f(0.213, 0.102, -0.972));
    let h = max(d.y, 0.0);
    let dist = length(d - sun);
    let atmosphere = mix(vec3f(0.026, 0.056, 0.116), vec3f(0.139, 0.265, 0.413), exp(-4.7 * h));
    let p = d.xz * 2.7 / (h + 0.125);
    let high = skyCloud(p * 1.47);
    let low = skyCloud(p * 0.67 + vec2f(32.0) + 0.7 * high);
    let c = mix(0.53, 0.27 * high + 0.73 * low, smoothstep(0.008, 0.175, h));
    let glow = vec3f(1.0, 0.438, 0.195) * exp(-6.7 * dist);
    var col = atmosphere * (0.33 + 0.95 * smoothstep(0.29, 0.83, c))
        + glow * (0.11 + 1.9 * smoothstep(0.26, 0.77, c));
    col += vec3f(1.0, 0.65, 0.38)
        * (1.24 * exp(-21.0 * dist) + 17.0 * (1.0 - smoothstep(0.011, 0.015, dist)));
    return col;
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let p = vec2i(i32(gid.x), i32(gid.y));
    if (p.x >= 1536 || p.y >= 768) { return; }
    let u = (f32(p.x) + 0.5) / 1536.0;
    let v = (f32(p.y) + 0.5) / 768.0;
    let a = vec2f((u - 0.5) * 6.283185, (v - 0.5) * 3.14159);
    let d = vec3f(sin(a.x) * cos(a.y), sin(a.y), -cos(a.x) * cos(a.y));
    textureStore(output, p, 0u, vec4f(skyRaw(d), 1.0));
}
