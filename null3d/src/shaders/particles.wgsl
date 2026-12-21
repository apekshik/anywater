// Spray: seeds that ride the crests and arc under gravity, plus a burst where the viewer taps the
// water. Each seed is four corners of a small camera-facing card, sized in screen pixels.

var field: texture_2d_array<f32>;
var probe: texture_2d<f32>;

struct Uniforms {
    lengths: vec4f,
    clock: vec4f,
    hit: vec4f,
}

fn sampleField(p: vec2f) -> vec4f {
    let base = i32(material.clock.z);
    let d0 = textureSampleLevel(field, fieldSampler, fract(p / material.lengths.x), base, 0.0);
    let d1 = textureSampleLevel(field, fieldSampler, fract(p / material.lengths.y), base + 1, 0.0);
    let d2 = textureSampleLevel(field, fieldSampler, fract(p / material.lengths.z), base + 2, 0.0);
    return d0 + d1 + d2;
}

fn srgbToLinear(c: vec3f) -> vec3f {
    let low = c / 12.92;
    let high = pow((c + vec3f(0.055)) / 1.055, vec3f(2.4));
    return select(high, low, c <= vec3f(0.04045));
}

fn particlePos(seed: vec3f, time: f32, hit: vec4f) -> vec3f {
    let root = vec2f((seed.x - 0.5) * 41.0, (seed.y - 0.81) * 37.0);
    let f = sampleField(root);
    var age = fract(seed.z + time * 1.85) * 0.54;
    var pos = vec3f(root.x, 0.0, root.y) + f.xyz;
    pos += age * vec3f(0.26 + seed.z * 1.12, 1.56 + seed.z * 1.32 - age * 4.905, -0.44 + seed.y);
    if (seed.x < 0.068) {
        age = time - hit.w;
        let off = vec2f(sin(seed.z * 6.283), cos(seed.z * 6.283)) * (0.6 + seed.x * 38.0);
        pos = hit.xyz + vec3f(off.x, 1.9 + seed.y * 3.4 - age * 5.0, off.y) * age;
    }
    return pos;
}

fn vertexOffset(input: VertexInput) -> vec3f {
    let seed = input.colors.xyz;
    let time = material.clock.x;
    let pos = particlePos(seed, time, material.hit);
    let corner = input.uv;
    let dist = max(length(pos - camera.position), 0.5);
    let proj = camera.projection[1][1];
    let px = clamp(20.0 / max(1.0, dist), 1.0, 5.0);
    let size = px * dist * 2.0 / (proj * frame.resolution.y);
    let finalPos = pos + vec3f(corner.x, corner.y, 0.0) * size * 0.5;
    return finalPos - input.position;
}

fn unlit(input: SurfaceInput) -> vec4f {
    let r = length(input.uv) * 0.5;
    if (r >= 0.5) {
        discard;
    }
    let seed = input.vertexColor.xyz;
    let time = material.clock.x;
    let root = vec2f((seed.x - 0.5) * 41.0, (seed.y - 0.81) * 37.0);
    let f = sampleField(root);
    var age = fract(seed.z + time * 1.85) * 0.54;
    var opacity = (1.0 - smoothstep(0.01, 0.44, f.w - 2.0)) * smoothstep(0.08, 0.73, f.y)
        * material.clock.y * (1.0 - smoothstep(0.18, 0.51, age));
    if (seed.x < 0.068) {
        age = time - material.hit.w;
        opacity = step(0.0, age) * (1.0 - smoothstep(0.21, 0.91, age));
    }
    if (opacity < 0.01) {
        discard;
    }
    let disc = 1.0 - smoothstep(0.09, 0.5, r);
    let alpha = opacity * 0.8 * disc;
    return vec4f(srgbToLinear(vec3f(0.87, 0.96, 1.0)), alpha);
}
