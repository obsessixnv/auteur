use kernel::BodyState;

// Compare the same material point at two instants. Pick the corner
// lowest along the contact normal of the supporting board.
fn sole(b: &BodyState, s: f32, t: f32) -> [f32; 2] {
    let [x, y, z, w] = b.rotation;
    [
        b.position[0] + s * (1. - 2. * (y * y + z * z)) - 0.09 * (x * y - z * w)
            + 2. * t * (x * z + y * w),
        b.position[2] + 2. * s * (x * z - y * w) - 0.09 * (y * z + x * w)
            + t * (1. - 2. * (x * x + y * y)),
    ]
}

pub fn skid(a: &BodyState, b: &BodyState, board: u64) -> f32 {
    let [x, y, z, w] = a.rotation;
    let rise = if board == 2 {
        10_f32.to_radians().tan()
    } else {
        0.
    };
    let u = -0.0725 * (2. * (x * y + z * w) - rise * 2. * (x * z - y * w)).signum();
    let v = -0.143 * (2. * (y * z - x * w) - rise * (1. - 2. * (x * x + y * y))).signum();
    let ([x, z], [a, b]) = (sole(a, u, v), sole(b, u, v));
    (x - a).hypot(z - b)
}
