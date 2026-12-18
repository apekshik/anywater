// Fragment form of the padded reflection sky mip atlas for WebGL2.
struct Uniforms {
    u0: vec4f,
}

var source: texture_2d_array<f32>;

fn effect(input: EffectInput) -> vec4f {
    let p = vec2i(floor(vec2f(input.uv.x, 1.0 - input.uv.y) * input.size));
    let layer = i32(input.layer);
    if (p.x >= 528 || p.y >= 272) { return vec4f(0.0); }
    var offset = vec2i(0, 0);
    var size = vec2i(0, 0);
    var span = 0;
    if (layer == 0) {
        if (p.x >= 514 || p.y >= 258) { return vec4f(0.0); }
        offset = vec2i(0, 0);
        size = vec2i(512, 256);
        span = 2;
    } else if (p.x < 258 && p.y < 130) {
        offset = vec2i(0, 0);
        size = vec2i(256, 128);
        span = 4;
    } else if (p.x >= 258 && p.x < 388 && p.y < 66) {
        offset = vec2i(258, 0);
        size = vec2i(128, 64);
        span = 8;
    } else if (p.x >= 388 && p.x < 454 && p.y < 34) {
        offset = vec2i(388, 0);
        size = vec2i(64, 32);
        span = 16;
    } else if (p.x >= 454 && p.x < 488 && p.y < 18) {
        offset = vec2i(454, 0);
        size = vec2i(32, 16);
        span = 32;
    } else if (p.x >= 488 && p.x < 506 && p.y < 10) {
        offset = vec2i(488, 0);
        size = vec2i(16, 8);
        span = 64;
    } else if (p.x >= 506 && p.x < 516 && p.y < 6) {
        offset = vec2i(506, 0);
        size = vec2i(8, 4);
        span = 128;
    } else {
        return vec4f(0.0);
    }
    let lp = p - offset;
    let local = vec2i(((lp.x - 1) % size.x + size.x) % size.x, clamp(lp.y - 1, 0, size.y - 1));
    var sum = vec3f(0.0);
    for (var yy = 0; yy < span; yy++) {
        for (var xx = 0; xx < span; xx++) {
            let base = local * span + vec2i(xx, yy);
            sum += textureLoad(source, base, 0, 0).rgb;
        }
    }
    return vec4f(sum / f32(span * span), 1.0);
}
