// Fragment form of the mirrored reflection sky bake for WebGL2.
var pano: texture_2d_array<f32>;

fn samplePano(u: f32, v: f32) -> vec3f {
    let qx = u * 1536.0 - 0.5;
    let qy = v * 768.0 - 0.5;
    let bx = i32(floor(qx));
    let by = i32(floor(qy));
    let fx = qx - floor(qx);
    let fy = qy - floor(qy);
    let x0 = clamp(bx, 0, 1535);
    let x1 = clamp(bx + 1, 0, 1535);
    let y0 = clamp(by, 0, 767);
    let y1 = clamp(by + 1, 0, 767);
    let a = textureLoad(pano, vec2i(x0, y0), 0, 0).rgb;
    let b = textureLoad(pano, vec2i(x1, y0), 0, 0).rgb;
    let c = textureLoad(pano, vec2i(x0, y1), 0, 0).rgb;
    let d = textureLoad(pano, vec2i(x1, y1), 0, 0).rgb;
    return mix(mix(a, b, fx), mix(c, d, fx), fy);
}

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let u = (f32(p.x) + 0.5) / 1024.0;
    var v = (f32(p.y) + 0.5) / 512.0;
    if (v < 0.5) { v = 1.0 - v; }
    let col = min(samplePano(u, v), vec3f(64.0));
    return vec4f(col, 1.0);
}
