// Fragment form of one mip level for WebGL2.
struct Uniforms {
    u0: vec4f,
}

var source: texture_2d_array<f32>;

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let k = i32(input.layer);
    if (k >= 7) { return vec4f(0.0); }
    let fromField = uniforms.u0.y > 0.5;
    var base = 0;
    if (fromField) { base = i32(uniforms.u0.z); }
    var srcLayer = base + k;
    if (fromField && k >= 3) { srcLayer = base + k + 1; }
    let a = textureLoad(source, p * 2, srcLayer, 0);
    let b = textureLoad(source, p * 2 + vec2i(1, 0), srcLayer, 0);
    let c = textureLoad(source, p * 2 + vec2i(0, 1), srcLayer, 0);
    let d = textureLoad(source, p * 2 + vec2i(1, 1), srcLayer, 0);
    return (a + b + c + d) * 0.25;
}
