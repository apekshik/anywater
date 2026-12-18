// Fragment form of the padded smallest mip levels and the slope means for WebGL2.
struct Uniforms {
    u0: vec4f,
}

var source: texture_2d_array<f32>;

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let k = i32(input.layer);
    if (p.x >= 64 || p.y >= 32) { return vec4f(0.0); }
    if (k == 7) {
        if (p.x >= 2 || p.y >= 2) { return vec4f(0.0); }
        let sourceLayer = 3 + p.x + 2 * p.y;
        var sum = 0.0;
        for (var yy = 0; yy < 32; yy++) {
            for (var xx = 0; xx < 32; xx++) {
                let t = textureLoad(source, vec2i(xx, yy), sourceLayer, 0);
                sum += t.z + t.w;
            }
        }
        return vec4f(sum / 1024.0, 0.0, 0.0, 1.0);
    }
    if (k >= 7) { return vec4f(0.0); }
    var level = 0;
    var offset = vec2i(0, 0);
    var inner = 0;
    if (p.x < 18 && p.y < 18) {
        level = 4;
        offset = vec2i(0, 0);
        inner = 16;
    } else if (p.x < 28 && p.y < 10) {
        level = 5;
        offset = vec2i(18, 0);
        inner = 8;
    } else if (p.x < 34 && p.y < 6) {
        level = 6;
        offset = vec2i(28, 0);
        inner = 4;
    } else if (p.x < 38 && p.y < 4) {
        level = 7;
        offset = vec2i(34, 0);
        inner = 2;
    } else if (p.x < 41 && p.y < 3) {
        level = 8;
        offset = vec2i(38, 0);
        inner = 1;
    } else {
        return vec4f(0.0);
    }
    let lp = p - offset;
    let local = vec2i(((lp.x - 1) % inner + inner) % inner, clamp(lp.y - 1, 0, inner - 1));
    let span = 1 << u32(level - 3);
    var sum = vec4f(0.0);
    for (var yy = 0; yy < span; yy++) {
        for (var xx = 0; xx < span; xx++) {
            let base = local * i32(span) + vec2i(xx, yy);
            sum += textureLoad(source, base, k, 0);
        }
    }
    return sum / f32(span * span);
}
