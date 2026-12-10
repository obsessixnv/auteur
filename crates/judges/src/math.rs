//! Vectors and rotations, as much as the judges need. Plain arrays, so no
//! type of the physics engine is involved.

pub type V3 = [f32; 3];
/// A unit quaternion `x y z w`.
pub type Quat = [f32; 4];

pub fn add(a: V3, b: V3) -> V3 {
    [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
}

pub fn sub(a: V3, b: V3) -> V3 {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

pub fn scale(a: V3, s: f32) -> V3 {
    [a[0] * s, a[1] * s, a[2] * s]
}

pub fn dot(a: V3, b: V3) -> f32 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

pub fn cross(a: V3, b: V3) -> V3 {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

pub fn length(a: V3) -> f32 {
    dot(a, a).sqrt()
}

/// `None` for a vector too short to have a direction.
pub fn unit(a: V3) -> Option<V3> {
    let l = length(a);
    (l > f32::EPSILON).then(|| scale(a, 1.0 / l))
}

/// Rotates `v` by `q`.
pub fn rotate(q: Quat, v: V3) -> V3 {
    let u = [q[0], q[1], q[2]];
    let t = scale(cross(u, v), 2.0);
    add(add(v, scale(t, q[3])), cross(u, t))
}

/// A unit vector at a right angle to the unit vector `v`. The same choice as
/// the physics engine makes (glam's `any_orthonormal_vector`), because the
/// swing angle of a spherical joint is measured between these vectors.
pub fn orthonormal(v: V3) -> V3 {
    let sign = if v[2].is_sign_negative() { -1.0 } else { 1.0 };
    let a = -1.0 / (sign + v[2]);
    let b = v[0] * v[1] * a;
    [b, sign + v[1] * v[1] * a, -v[1]]
}

/// The angle from `a` to `b` about `axis`, in radians from -pi to pi. All
/// three are unit vectors. The definition the solver uses for joint limits.
pub fn angle_about(axis: V3, a: V3, b: V3) -> f32 {
    let mut phi = dot(cross(a, b), axis).clamp(-1.0, 1.0).asin();
    if dot(a, b) < 0.0 {
        phi = std::f32::consts::PI - phi;
    }
    if phi > std::f32::consts::PI {
        phi -= std::f32::consts::TAU;
    }
    phi
}

/// Rotates a vector by the inverse of a unit quaternion.
pub fn unrotate(q: Quat, v: V3) -> V3 {
    rotate([-q[0], -q[1], -q[2], q[3]], v)
}
