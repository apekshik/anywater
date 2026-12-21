// The sea surface: four FFT cascades displace a camera-centred polar grid, then one shading pass
// sums their slopes, adds capillary ripples, lights the GGX sun and the dawn sky's mirror, breaks
// foam on folded crests and rings a ripple where the viewer taps the water.

var field: texture_2d_array<f32>;
var mip1: texture_2d_array<f32>;
var mip2: texture_2d_array<f32>;
var mip3: texture_2d_array<f32>;
var mip4: texture_2d_array<f32>;
var sky: texture_2d_array<f32>;

struct Uniforms {
    lengths: vec4f,
    clock: vec4f,
    render: vec4f,
    foam: vec4f,
    hit: vec4f,
}

const GRID: f32 = 256.0;
const PI: f32 = 3.14159265359;

fn hash12(p: vec2f) -> f32 {
    var p3 = fract(vec3f(p.x, p.y, p.x) * 0.1031);
    p3 = p3 + vec3f(dot(p3, p3.yzx + vec3f(33.33)));
    return fract((p3.x + p3.y) * p3.z);
}

fn vnoise(p: vec2f) -> f32 {
    let a = floor(p);
    var f = fract(p);
    f = f * f * (vec2f(3.0) - 2.0 * f);
    let low = mix(hash12(a), hash12(a + vec2f(1.0, 0.0)), f.x);
    let high = mix(hash12(a + vec2f(0.0, 1.0)), hash12(a + vec2f(1.0, 1.0)), f.x);
    return mix(low, high, f.y);
}

fn toneMap(c: vec3f) -> vec3f {
    return pow(max(vec3f(0.0), c / (c + vec3f(0.63))), vec3f(0.54));
}

fn srgbToLinear(c: vec3f) -> vec3f {
    let low = c / 12.92;
    let high = pow((c + vec3f(0.055)) / 1.055, vec3f(2.4));
    return select(high, low, c <= vec3f(0.04045));
}

fn cascadeLength(c: i32) -> f32 {
    if (c == 0) { return material.lengths.x; }
    if (c == 1) { return material.lengths.y; }
    if (c == 2) { return material.lengths.z; }
    return material.lengths.w;
}

// Loads one texel of a packed field at a mip level. Field 0..2 is displacement cascade 0..2 and
// field 3..6 is slope cascade 0..3. Levels up to 3 are plain array layers; the fallback read at
// a tile's edge uses these.
fn loadMip(level: i32, k: i32, x: i32, y: i32) -> vec4f {
    if (level == 0) {
        var layer = i32(material.render.w) + k;
        if (k >= 3) { layer = layer + 1; }
        return textureLoad(field, vec2i(x, y), layer, 0);
    }
    if (level == 1) { return textureLoad(mip1, vec2i(x, y), k, 0); }
    if (level == 2) { return textureLoad(mip2, vec2i(x, y), k, 0); }
    return textureLoad(mip3, vec2i(x, y), k, 0);
}

// A bilinear sample of one mip level that repeats across the tile's edges. Levels 4 to 8 live in
// padded atlas tiles, which the clamp sampler repeats at every edge. Levels 0 to 3 are plain
// layers, so a sample at a tile's edge reads texels by hand to wrap it.
fn sampleLevelOf(level: i32, k: i32, p: vec2f, length_c: f32) -> vec4f {
    let uvf = p / vec2f(length_c);
    let uv = uvf - floor(uvf);
    if (level >= 4) {
        var offset = vec2f(0.0, 0.0);
        var inner = 16.0;
        if (level == 5) { offset = vec2f(18.0, 0.0); inner = 8.0; }
        else if (level == 6) { offset = vec2f(28.0, 0.0); inner = 4.0; }
        else if (level == 7) { offset = vec2f(34.0, 0.0); inner = 2.0; }
        else if (level == 8) { offset = vec2f(38.0, 0.0); inner = 1.0; }
        let coord = (offset + vec2f(1.0) + uv * f32(inner)) / vec2f(64.0, 32.0);
        return textureSampleLevel(mip4, mip4Sampler, coord, k, 0.0);
    }
    let size = 256 >> u32(level);
    let sizeF = f32(size);
    let qx = uv.x * sizeF - 0.5;
    let qy = uv.y * sizeF - 0.5;
    if (qx >= 0.0 && qx <= sizeF - 1.0 && qy >= 0.0 && qy <= sizeF - 1.0) {
        if (level == 0) {
            var layer = i32(material.render.w) + k;
            if (k >= 3) { layer = layer + 1; }
            return textureSampleLevel(field, fieldSampler, uv, layer, 0.0);
        }
        if (level == 1) { return textureSampleLevel(mip1, mip1Sampler, uv, k, 0.0); }
        if (level == 2) { return textureSampleLevel(mip2, mip2Sampler, uv, k, 0.0); }
        return textureSampleLevel(mip3, mip3Sampler, uv, k, 0.0);
    }
    let base = vec2i(floor(vec2f(qx, qy)));
    let f = vec2f(qx, qy) - floor(vec2f(qx, qy));
    let x0 = ((base.x % size) + size) % size;
    let y0 = ((base.y % size) + size) % size;
    let x1 = (x0 + 1) % size;
    let y1 = (y0 + 1) % size;
    let a = loadMip(level, k, x0, y0);
    let b = loadMip(level, k, x1, y0);
    let c = loadMip(level, k, x0, y1);
    let d = loadMip(level, k, x1, y1);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// Trilinear sampling of a field at a mip level, matching a GPU mip chain.
fn sampleMipped(k: i32, p: vec2f, length_c: f32, lod: f32) -> vec4f {
    let lam = clamp(lod, 0.0, 8.0);
    let lowF = floor(lam);
    let low = i32(lowF);
    let f = lam - lowF;
    let a = sampleLevelOf(low, k, p, length_c);
    if (lam >= 8.0) { return a; }
    let b = sampleLevelOf(low + 1, k, p, length_c);
    return mix(a, b, f);
}

fn sampleMippedNearest(k: i32, p: vec2f, length_c: f32, lod: f32) -> vec4f {
    return sampleLevelOf(clamp(i32(floor(lod + 0.5)), 0, 8), k, p, length_c);
}

// Samples one reflection sky mip level from its padded atlas tile.
fn sampleSkyLevel(level: i32, u: f32, v: f32) -> vec3f {
    var offset = vec2f(0.0, 0.0);
    var size = vec2f(512.0, 256.0);
    var layer = 0;
    if (level == 2) { size = vec2f(256.0, 128.0); layer = 1; }
    else if (level == 3) { offset = vec2f(258.0, 0.0); size = vec2f(128.0, 64.0); layer = 1; }
    else if (level == 4) { offset = vec2f(388.0, 0.0); size = vec2f(64.0, 32.0); layer = 1; }
    else if (level == 5) { offset = vec2f(454.0, 0.0); size = vec2f(32.0, 16.0); layer = 1; }
    else if (level == 6) { offset = vec2f(488.0, 0.0); size = vec2f(16.0, 8.0); layer = 1; }
    else if (level == 7) { offset = vec2f(506.0, 0.0); size = vec2f(8.0, 4.0); layer = 1; }
    let coord = (offset + vec2f(1.0) + vec2f(u, v) * size) / vec2f(528.0, 272.0);
    return textureSampleLevel(sky, skySampler, coord, layer, 0.0).rgb;
}

// The reflection sky at a blur level, sampled from the baked mip levels as the original does.
fn skyLod(direction: vec3f, lod: f32) -> vec3f {
    var d = normalize(direction);
    d.y = max(d.y, 0.0);
    let u = atan2(d.x, -d.z) * 0.15915494309 + 0.5;
    let v = asin(clamp(d.y, -1.0, 1.0)) * 0.31830988618 + 0.5;
    let level = clamp(i32(floor(lod + 0.5)), 1, 7);
    return sampleSkyLevel(level, u, v);
}

fn vertexOffset(input: VertexInput) -> vec3f {
    let scale = material.clock.w;
    let local = input.position.xz;
    let xz = object.position.xz + local * scale;
    let r = length(local);
    let cell = max(r, 1.0) * material.render.x * scale;
    let l0 = max(log2(cell * GRID / material.lengths.x) + 1.0, 0.0);
    let l1 = max(log2(cell * GRID / material.lengths.y) + 1.0, 0.0);
    let l2 = max(log2(cell * GRID / material.lengths.z) + 1.0, 0.0);
    let d0 = sampleMipped(0, xz, material.lengths.x, l0).xyz;
    let d1 = sampleMipped(1, xz, material.lengths.y, l1).xyz;
    let d2 = sampleMipped(2, xz, material.lengths.z, l2).xyz;
    let d = d0 + d1 + d2;
    let worldXZ = xz + d.xz;
    let elapsed = material.clock.x - material.hit.w;
    let rad = length(worldXZ - material.hit.xz) - elapsed * 2.5;
    let ripple = 0.19 * exp(-abs(elapsed) * 1.65 - rad * rad * 3.0) * cos(6.0 * rad)
        * step(0.0, elapsed);
    return vec3f(local.x * (scale - 1.0) + d.x, material.clock.y + d.y + ripple, local.y * (scale - 1.0) + d.z);
}

fn unlit(input: SurfaceInput) -> vec4f {
    let time = material.clock.x;
    let wind = material.clock.z;
    let scale = material.clock.w;
    let base = i32(material.render.w);

    let xz = object.position.xz + input.uv * scale;
    let vWorld = camera.position + input.relativePosition;
    let toCam = camera.position - vWorld;
    let dist = length(toCam);
    let V = toCam / dist;

    // slopes and how much they vary inside this pixel, from the four wave layers
    let sx = dpdx(xz);
    let sy = dpdy(xz);
    let footprint = max(length(sx), length(sy));
    let mean0 = textureLoad(mip4, vec2i(0, 0), 7, 0).x;
    let mean1 = textureLoad(mip4, vec2i(1, 0), 7, 0).x;
    let mean2 = textureLoad(mip4, vec2i(0, 1), 7, 0).x;
    let mean3 = textureLoad(mip4, vec2i(1, 1), 7, 0).x;
    var s0 = sampleMippedNearest(3, xz, material.lengths.x, log2(max(footprint * GRID / material.lengths.x, 1e-6)));
    var s1 = sampleMippedNearest(4, xz, material.lengths.y, log2(max(footprint * GRID / material.lengths.y, 1e-6)));
    var s2 = sampleMippedNearest(5, xz, material.lengths.z, log2(max(footprint * GRID / material.lengths.z, 1e-6)));
    var s3 = sampleMippedNearest(6, xz, material.lengths.w, log2(max(footprint * GRID / material.lengths.w, 1e-6)));
    let slick = smoothstep(0.3, 0.7, vnoise(xz * 0.006 + vec2f(time * 0.01)));
    let sl2 = mix(0.75, 1.0, slick);
    let sl3 = mix(0.4, 1.0, slick);
    s2 = vec4f(s2.xy * sl2, s2.zw * sl2 * sl2);
    s3 = vec4f(s3.xy * sl3, s3.zw * sl3 * sl3);
    var slope = s0.xy + s1.xy + s2.xy + s3.xy;
    var variance = max(s0.zw - s0.xy * s0.xy, vec2f(0.0))
        + max(s1.zw - s1.xy * s1.xy, vec2f(0.0))
        + max(s2.zw - s2.xy * s2.xy, vec2f(0.0))
        + max(s3.zw - s3.xy * s3.xy, vec2f(0.0));

    // capillary ripples too fine for the wave layers, kept near the camera
    if (dist < 33.0) {
        let cap = xz * vec2f(7.5, 11.4) - vec2f(0.84, 1.45) * time;
        let qcap = vnoise(cap * 0.57);
        var fine = vec2f(vnoise(cap + vec2f(3.0 * qcap)), vnoise(cap.yx * 1.57 + vec2f(2.3 * qcap))) - vec2f(0.5);
        fine += vec2f(0.57) * (vec2f(vnoise(cap * 4.0 + fine), vnoise(vec2f(2.8) * cap.yx + vec2f(qcap))) - vec2f(0.5));
        slope += fine * 0.19 * smoothstep(4.0, 12.0, wind) * (1.0 - smoothstep(4.0, 33.0, dist));
    }

    let Nrm = normalize(vec3f(-slope.x, 1.0, -slope.y));
    let dndx = dpdx(Nrm);
    let dndy = dpdy(Nrm);
    let geoVar = min(0.25 * (dot(dndx, dndx) + dot(dndy, dndy)), 0.18);

    // how rough a sea in this wind is in all (Cox and Munk), less what the four wave layers carry
    let resolved = mean0 + mean1 + mean2 + mean3;
    let unresolved = max(0.003 + 0.00512 * wind - resolved, 0.0);
    let alpha2 = material.render.y * material.render.y + unresolved * sl3 * sl3
        + variance.x + variance.y + geoVar;
    let alpha = sqrt(alpha2);
    let sunDir = normalize(vec3f(0.213, 0.102, -0.972));
    let NoV = max(dot(Nrm, V), 1e-4);
    let NoL = dot(Nrm, sunDir);

    // foam where the surface folds over itself
    let t0 = sampleMippedNearest(0, xz, material.lengths.x, log2(max(footprint * GRID / material.lengths.x, 1e-6))).w;
    let t1 = sampleMippedNearest(1, xz, material.lengths.y, log2(max(footprint * GRID / material.lengths.y, 1e-6))).w;
    let t2 = sampleMippedNearest(2, xz, material.lengths.z, log2(max(footprint * GRID / material.lengths.z, 1e-6))).w;
    let foam = clamp((material.foam.x - (t0 + t1 + t2 - 2.0)) * material.foam.y, 0.0, 1.0);

    // the body of the water
    let ambient = textureLoad(sky, vec2i(514, 0), 0, 0).rgb;
    let sun = vec3f(1.14, 0.758, 0.48);
    let scatter = vec3f(0.003, 0.072, 0.125);
    let inscatter = scatter * (ambient + sun * max(sunDir.y, 0.0));
    let h = max(vWorld.y - material.clock.y, 0.0);
    let k1 = 2.1 * h * pow(clamp(dot(sunDir, -V), 0.0, 1.0), 4.0) * pow(max(0.5 - 0.5 * NoL, 0.0), 3.0);
    let k2 = 0.06 * NoV * NoV;
    let body = inscatter + (k1 + k2) * scatter * sun + 0.05 * max(NoL, 0.0) * scatter * sun;

    // how mirror-like: rough far water must not go white at the horizon
    let F0 = 0.02;
    let F90 = max(1.0 - 0.7 * sqrt(alpha), F0);
    let F = F0 + (F90 - F0) * pow(1.0 - NoV, 5.0);
    var R = reflect(-V, Nrm);
    R.y = abs(R.y);
    let refl = skyLod(R, clamp(log2(alpha * 160.0), 0.0, 7.0));

    // the sun on the water, as wide as the water is rough
    let aS = max(alpha, 0.015);
    let aS2 = aS * aS;
    let H = normalize(sunDir + V);
    let NoH = max(dot(Nrm, H), 0.0);
    let nl = max(NoL, 0.0);
    let dd = NoH * NoH * (aS2 - 1.0) + 1.0;
    let D = aS2 / (PI * dd * dd);
    let vis = 0.5 / (nl * sqrt(NoV * NoV * (1.0 - aS2) + aS2)
        + NoV * sqrt(nl * nl * (1.0 - aS2) + aS2) + 1e-5);
    let Fs = F0 + (1.0 - F0) * pow(1.0 - max(dot(V, H), 0.0), 5.0);
    let spec = min(sun * (PI * D * vis * Fs * nl), sun * material.render.z);

    var col = mix(body, refl, F) + spec;

    if (foam > 0.0) {
        let pFoam = xz * vec2f(1.0, 1.45) + vec2f(-0.115, 0.046) * time;
        let foamTwist = vnoise(pFoam * 2.3) + 0.4 * vnoise(pFoam * 6.7);
        let whorl = vnoise(pFoam * 8.2 + vec2f(foamTwist * 3.3));
        let pores = vnoise(pFoam * 33.4 + vec2f(whorl * 2.75));
        let lace = 1.0 - smoothstep(0.015, 0.094, abs(whorl - 0.47 + 0.16 * (pores - 0.5)));
        let scaleFade = 1.0 - smoothstep(9.0, 53.0, dist);
        var pat = vnoise(xz * 1.7 + vec2f(time * 0.05)) * 0.55
            + vnoise(xz * 0.45 - vec2f(time * 0.03)) * 0.45;
        pat += scaleFade * (0.59 * (whorl - 0.5) + 0.50 * (pores - 0.5) + 0.135 * lace);
        let cover = smoothstep(1.05 - foam, 1.3 - foam, pat + 0.35) * sqrt(foam);
        let solid = smoothstep(0.2, 0.9, foam * (0.55 + 0.7 * pat));
        var albedo = mix(vec3f(0.62, 0.78, 0.82), vec3f(0.93, 0.92, 0.88), solid);
        albedo *= mix(1.0, 0.49 + 0.72 * pores + 0.28 * lace, scaleFade);
        let lit = vec3f(0.14, 0.22, 0.28)
            + sun * (0.15 + 0.85 * clamp(NoL * 0.8 + 0.2, 0.0, 1.0)) + ambient * 1.1;
        col = mix(col, material.foam.z * albedo * lit, cover * mix(0.8, 1.0, solid));
    }

    // air between here and the water
    let fog = max(0.84 * (1.0 - exp(-dist * 0.006)), 1.0 - exp(-dist / 9000.0));
    col = mix(col, skyLod(vec3f(-V.x, 0.0, -V.z), 3.0), fog);

    let shown = saturate(toneMap(col));
    return vec4f(srgbToLinear(shown), 1.0);
}
