// Both passes supply camera-relative positions in world axes. Only their
// random patterns wrap. A roof must never repeat at the next cell boundary.
struct Cover {
    low_count: vec4<f32>,
    high: vec4<f32>,
    lo: array<vec4<f32>, 32>,
    hi: array<vec4<f32>, 32>,
}

fn sheltered(p: vec3<f32>) -> bool {
    let count = u32(field.cover.low_count.w);
    if count == 0u || any(p < field.cover.low_count.xyz) || any(p > field.cover.high.xyz) {
        return false;
    }
    for (var i = 0u; i < count; i++) {
        if all(p >= field.cover.lo[i].xyz) && all(p <= field.cover.hi[i].xyz) {
            return true;
        }
    }
    return false;
}
