use kernel::BodyState;

// Distance of the lowest corner of this shoe above the plane at Y=0.
// Use the actual orientation instead of inferring support from the centre.
pub fn sole_height(foot: &BodyState) -> f32 {
    let [x, y, z, w] = foot.rotation;
    foot.position[1]
        - 0.145 * (x * y + z * w).abs()
        - 0.045 * (1. - 2. * (x * x + z * z)).abs()
        - 0.286 * (y * z - x * w).abs()
}
