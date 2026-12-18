// Fragment form of the per-cascade displacement and slope output for WebGL2. This form keeps no
// fold history, so the folded area settles at once to the area change.
struct Uniforms {
    u0: vec4f,
    u1: vec4f,
}

var source: texture_2d_array<f32>;

const GRID: i32 = 256;

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let layer = i32(input.layer);
    let c = layer % 4;
    let isSlope = layer >= 4;
    var s = 1.0;
    if (((p.x + p.y) & 1) != 0) { s = -1.0; }
    let a = textureLoad(source, p, c, 0) * s;
    let b = textureLoad(source, p, c + 4, 0) * s;
    let lambda = uniforms.u0.x;
    let dxx = lambda * b.z;
    let dzz = lambda * b.w;
    let dxz = lambda * a.w;
    let jac = (1.0 + dxx) * (1.0 + dzz) - dxz * dxz;
    let slope = b.xy / max(vec2f(1.0 + dxx, 1.0 + dzz), vec2f(0.2));
    // A fragment fallback keeps no history here, so the fold settles at once to its area change.
    let turb = jac;
    if (isSlope) {
        return vec4f(slope, slope * slope);
    }
    return vec4f(lambda * a.x, a.z, lambda * a.y, turb);
}
