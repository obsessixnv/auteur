use kernel::{BodyState, SceneJoint};

fn anchor(b: &BodyState, [u, v, w]: [f32; 3]) -> [f32; 3] {
    let [x, y, z, q] = b.rotation;
    let [a, e, f] = [
        2. * (y * w - z * v),
        2. * (z * u - x * w),
        2. * (x * v - y * u),
    ];
    [
        b.position[0] + u + q * a + y * f - z * e,
        b.position[1] + v + q * e + z * a - x * f,
        b.position[2] + w + q * f + x * e - y * a,
    ]
}

pub fn separation(j: &SceneJoint, a: &BodyState, b: &BodyState) -> f32 {
    let a = anchor(a, j.anchor1);
    let b = anchor(b, j.anchor2);
    (a[0] - b[0]).hypot(a[1] - b[1]).hypot(a[2] - b[2])
}
