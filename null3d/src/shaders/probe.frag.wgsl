// Fragment form of the height probe row for WebGL2.
struct Uniforms {
    u0: vec4f,
    u1: vec4f,
    u2: vec4f,
}

var field: texture_2d_array<f32>;

fn at(p: vec2f) -> vec4f {
    let base = i32(uniforms.u1.w);
    let d0 = textureSampleLevel(field, fieldSampler, fract(p / uniforms.u0.x), base, 0.0);
    let d1 = textureSampleLevel(field, fieldSampler, fract(p / uniforms.u0.y), base + 1, 0.0);
    let d2 = textureSampleLevel(field, fieldSampler, fract(p / uniforms.u0.z), base + 2, 0.0);
    return d0 + d1 + d2;
}

fn level(p: vec2f) -> f32 {
    var q = p;
    for (var i = 0; i < 3; i++) {
        q = p - at(q).xz;
    }
    return at(q).y;
}

fn effect(input: EffectInput) -> vec4f {
    let i = i32(floor(input.uv.x * input.size.x));
    if (i < 9) {
        let pos = vec2f(f32(i % 3) - 1.0, (floor(f32(i) / 3.0) - 1.0) * 2.15);
        return vec4f(level(pos), 0.0, 0.0, 1.0);
    }
    let direction = vec3f(uniforms.u1.x, uniforms.u1.y, uniforms.u1.z);
    let eye = vec3f(uniforms.u2.x, uniforms.u2.y, uniforms.u2.z);
    if (direction.y < 0.2) {
        for (var k = 1; k <= 180; k++) {
            let fk = f32(k);
            let d = fk * 0.135 + fk * fk * 0.001;
            let p = eye + direction * d;
            if (p.y < level(p.xz)) {
                return vec4f(p, 1.0);
            }
        }
    }
    return vec4f(0.0);
}
