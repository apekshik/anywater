// Nine height probes averaged for camera buoyancy and one launch point for a splash ring, written
// to a row of ten texels for an asynchronous read back.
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
@group(1) @binding(0) var field: texture_2d_array<f32>;
@group(1) @binding(8) var fieldSampler: sampler;

fn at(p: vec2f) -> vec4f {
    let base = i32(block.u7.w);
    let d0 = textureSampleLevel(field, fieldSampler, fract(p / block.u0.x), base, 0.0);
    let d1 = textureSampleLevel(field, fieldSampler, fract(p / block.u0.y), base + 1, 0.0);
    let d2 = textureSampleLevel(field, fieldSampler, fract(p / block.u0.z), base + 2, 0.0);
    return d0 + d1 + d2;
}

fn level(p: vec2f) -> f32 {
    var q = p;
    for (var i = 0; i < 3; i++) {
        q = p - at(q).xz;
    }
    return at(q).y;
}

@compute @workgroup_size(10, 1)
fn main(@builtin(global_invocation_id) gid: vec3u) {
    let i = i32(gid.x);
    if (i >= 10) { return; }
    if (i < 9) {
        let pos = vec2f(f32(i % 3) - 1.0, (floor(f32(i) / 3.0) - 1.0) * 2.15);
        textureStore(output, vec2i(i, 0), 0u, vec4f(level(pos), 0.0, 0.0, 1.0));
        return;
    }
    var found = vec4f(0.0);
    let direction = vec3f(block.u1.x, block.u1.y, block.u1.z);
    let eye = vec3f(block.u2.x, block.u2.y, block.u2.z);
    if (direction.y < 0.2) {
        for (var k = 1; k <= 180; k++) {
            let fk = f32(k);
            let d = fk * 0.135 + fk * fk * 0.001;
            let p = eye + direction * d;
            if (p.y < level(p.xz)) {
                found = vec4f(p, 1.0);
                break;
            }
        }
    }
    textureStore(output, vec2i(9, 0), 0u, found);
}
