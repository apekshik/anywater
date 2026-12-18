// The background sky sphere: samples the baked dawn panorama by the view direction, as the
// original's sphere does, and shows it through the same tone curve.

var pano: texture_2d<f32>;

fn toneMap(c: vec3f) -> vec3f {
    return pow(max(vec3f(0.0), c / (c + vec3f(0.63))), vec3f(0.54));
}

fn srgbToLinear(c: vec3f) -> vec3f {
    let low = c / 12.92;
    let high = pow((c + vec3f(0.055)) / 1.055, vec3f(2.4));
    return select(high, low, c <= vec3f(0.04045));
}

fn unlit(input: SurfaceInput) -> vec4f {
    let d = normalize(input.relativePosition);
    let uv = vec2f(
        atan2(d.x, -d.z) / 6.283185 + 0.5,
        asin(clamp(d.y, -1.0, 1.0)) / 3.14159 + 0.5,
    );
    let raw = textureSampleLevel(pano, panoSampler, uv, 0.0).rgb;
    let shown = saturate(toneMap(raw));
    return vec4f(srgbToLinear(shown), 1.0);
}
