use crate::{
    Looks,
    effects::impact::{
        Blood, Layer,
        mesh::{Batch, Kind},
    },
};
use bevy::prelude::{Quat, Vec3};
use kernel::{BodyState, Effect, EffectKind, Kernel};
use std::{collections::BTreeSet, path::Path, sync::Arc};
use store::{World, skin::Binding};

#[test]
fn a_texture_seam_connects_only_when_both_weighted_corners_match() {
    use super::{EDGE, Triangle, Vertex, connect};
    let mut vertices = [
        Vec3::ZERO,
        Vec3::X,
        Vec3::Y,
        Vec3::X,
        Vec3::Y,
        Vec3::X + Vec3::Y,
    ]
    .map(|p| Vertex {
        p,
        n: Vec3::Z,
        joints: [0, 1, 2, 3],
        weights: [0.25, 0.75, 0., 0.],
    });
    vertices[3].p.y = -0.;
    vertices[3].joints = [1, 0, 9, 7];
    vertices[3].weights = [0.75, 0.25, 0., 0.];
    let faces = |points: &[Vertex], extra: bool| {
        let mut f = vec![[0, 1, 2], [4, 3, 5]];
        if extra {
            f.push([2, 1, 5]);
        }
        let mut faces: Vec<_> = f
            .into_iter()
            .map(|vertices| Triangle {
                vertices,
                adjacent: [EDGE; 3],
            })
            .collect();
        connect(points, &mut faces);
        faces[0].adjacent
    };
    assert_eq!(faces(&vertices, false), [EDGE, 1, EDGE]);
    assert_eq!(faces(&vertices, true), [EDGE; 3]);
    vertices[4].weights = [0.26, 0.74, 0., 0.];
    assert_eq!(faces(&vertices, false), [EDGE; 3]);
}

fn ribbon() -> (World, Vec<BodyState>) {
    let mut world = store::load(Path::new("../../scenes/pennant/ribbon.world")).unwrap();
    let states = Kernel::new(&world.scene).bodies();
    world.lighting.stains.insert(10);
    world.scene.effects.push(Effect {
        tick: 0,
        kind: EffectKind::Stain(10),
        origin: [1., 0., 0.],
        normal: [3., 1., -9.],
    });
    (world, states)
}

fn draw(layer: &mut Layer, w: &World, states: &[BodyState], tick: u64) -> Batch {
    let covered = states.iter().map(|b| b.id).collect::<BTreeSet<_>>();
    let mut frame = layer
        .picture(&w.scene, states, &Looks::from(w).at_tick(tick), &covered)
        .unwrap_or_default();
    std::mem::take(frame.batch(Kind::Stain))
}

#[test]
fn wet_and_dry_vertices_follow_the_exact_posed_triangles_across_a_bend() {
    let (w, initial) = ribbon();
    let mut layer = Layer::default();
    let mut largest = 0f32;
    for tick in [2, 15, 2500] {
        let rest = draw(&mut layer, &w, &initial, tick);
        assert!(rest.xyz.iter().any(|p| p[0] < -0.01));
        assert!(rest.xyz.iter().any(|p| p[0] > 0.01));
        for angle in [0.23f32, -0.81, 1.18, -1.32] {
            let mut states = initial.clone();
            let shift = Vec3::new(0.12, 0.8, -0.1);
            states[1].position = (Vec3::X + shift).to_array();
            states[1].rotation = Quat::from_rotation_y(angle).to_array();
            let turned = draw(&mut layer, &w, &states, tick);
            assert_eq!(turned, draw(&mut Layer::default(), &w, &states, tick));
            assert_eq!(rest.xyz.len(), turned.xyz.len());
            assert_eq!(rest.finish, turned.finish);
            assert_eq!(rest.indices, turned.indices);
            // Three vertical rows at -1, 0 and 1 metres carry joint B
            // weights of 0, 1/2 and 1. Their analytic positions and smooth
            // normals determine every possible point on the strip.
            let (s, c) = angle.sin_cos();
            let middle = (shift + Vec3::new(1. - c, 0., s)) * 0.5;
            let halfway = Vec3::new(s, 0., 1. + c).normalize();
            for (i, &[x, y, lift]) in rest.xyz.iter().enumerate() {
                let (p, smooth) = if x < 0. {
                    (middle.lerp(-Vec3::X, -x), halfway.lerp(Vec3::Z, -x))
                } else {
                    (
                        middle.lerp(Vec3::X + shift, x),
                        halfway.lerp(Vec3::new(s, 0., c), x),
                    )
                };
                let n = smooth.normalize();
                let expected = p + y * Vec3::Y + n * lift;
                let error = expected.distance(Vec3::from_array(turned.xyz[i]));
                largest = largest.max(error);
                assert!(error < 0.000015, "{tick} {angle} {x} error {error}");
                assert!(n.dot(Vec3::from_array(turned.normals[i])) > 0.99999);
            }
        }
    }
    println!("largest positional error on a two-joint bend {largest} metres");
    let full = draw(&mut layer, &w, &initial, 15);
    layer.blood = Blood::Reduced;
    let small = draw(&mut layer, &w, &initial, 15);
    assert!(!small.xyz.is_empty());
    let width = |b: &Batch| b.xyz.iter().map(|p| p[0].abs()).fold(0., f32::max);
    assert!(width(&small) < width(&full) * 0.4);
    assert_eq!(draw(&mut layer, &w, &initial, 120), Batch::default());
    layer.blood = Blood::Off;
    assert_eq!(draw(&mut layer, &w, &initial, 15), Batch::default());
    layer.blood = Blood::Full;
    assert_eq!(draw(&mut layer, &w, &initial, 15), full);
    assert_eq!(draw(&mut layer, &w, &initial, 3601), Batch::default());
}

fn asset(w: &mut World) -> &mut store::model::DeformMesh {
    let d = Arc::make_mut(w.deforms.get_mut(&10).unwrap());
    let mesh = Arc::make_mut(&mut d.asset);
    mesh.mesh.revision += 1;
    mesh
}

#[test]
fn changing_bindings_invalidate_contacts_without_a_proxy_or_an_unrelated_layer() {
    let (mut w, states) = ribbon();
    let mut layer = Layer::default();
    let full = draw(&mut layer, &w, &states, 15);
    assert!(!full.xyz.is_empty());
    let empty = Batch::default();
    assert_eq!(draw(&mut layer, &w, &states[..1], 15), empty);
    assert_eq!(draw(&mut layer, &w, &states, 15), full);
    w.lighting.stains.clear();
    assert_eq!(draw(&mut layer, &w, &states, 15), empty);
    w.lighting.stains.insert(10);
    assert_eq!(draw(&mut layer, &w, &states, 15), full);
    w.scene.effects[0].normal[2] *= -1.;
    assert_eq!(draw(&mut layer, &w, &states, 15), empty);
    w.scene.effects[0].normal[2] *= -1.;
    w.scene.effects[0].origin[2] = 0.00016;
    assert_eq!(draw(&mut layer, &w, &states, 15), empty);
    w.scene.effects[0].origin[2] = 0.;
    assert_eq!(draw(&mut layer, &w, &states, 15), full);
    let mut edited = w.clone();
    for p in &mut asset(&mut edited).mesh.positions {
        p[2] = 0.001;
    }
    assert_eq!(draw(&mut layer, &edited, &states, 15), empty);
    // A disconnected parallel panel only one millimetre behind this one
    // is inside the brush volume. Even so, it gets no extra geometry.
    let a = asset(&mut edited);
    let n = a.mesh.positions.len();
    let count = a.mesh.indices.len();
    a.mesh.positions.extend_from_within(..);
    for p in &mut a.mesh.positions[..n] {
        p[2] = 0.;
    }
    for p in &mut a.mesh.positions[n..] {
        p[2] = -0.001;
    }
    a.mesh.indices.extend_from_within(..);
    for i in &mut a.mesh.indices[count..] {
        *i += n as u32;
    }
    a.mesh.normals.extend_from_within(..);
    a.joints.extend_from_within(..);
    a.weights.extend_from_within(..);
    assert_eq!(draw(&mut layer, &edited, &states, 15), full);
    // An ambiguous coincident layer that could separate later fails closed.
    let a = asset(&mut edited);
    for i in n..2 * n {
        a.mesh.positions[i][2] = 0.;
        a.joints[i] = [1; 4];
        a.weights[i] = [1., 0., 0., 0.];
    }
    assert_eq!(draw(&mut layer, &edited, &states, 15), empty);
    let a = asset(&mut edited);
    a.mesh.indices = a.mesh.indices[..count].repeat(super::MAX_CANDIDATES + 1);
    assert_eq!(draw(&mut layer, &edited, &states, 15), empty);
    assert_eq!(draw(&mut layer, &w, &states, 15), full);
}

#[test]
fn the_fitted_standing_rig_uses_its_own_bind_centres() {
    let mut w = store::load(Path::new("../../fixtures/sundae/game.world")).unwrap();
    let states = Kernel::new(&w.scene).bodies();
    w.lighting.stains.insert(1010);
    let body = &w.skins[&1010];
    let binding = Binding::skin(body, &w.rigs[&1010]);
    let triangle = binding
        .mesh
        .indices
        .as_chunks::<3>()
        .0
        .iter()
        .map(|t| t.map(|i| Vec3::from_array(binding.positions[i as usize])))
        .max_by(|a, b| {
            let area = |[p, q, r]: [Vec3; 3]| (q - p).cross(r - p).length_squared();
            area(*a).total_cmp(&area(*b))
        })
        .unwrap();
    let [a, b, c] = triangle;
    let n = (b - a).cross(c - a).normalize();
    w.scene.effects.push(Effect {
        tick: 0,
        kind: EffectKind::Stain(1010),
        origin: ((a + b + c) / 3. - Vec3::from_array(body.rest[0])).to_array(),
        normal: (-7. * n).to_array(),
    });
    let batch = draw(&mut Layer::default(), &w, &states, 30);
    assert!(batch.xyz.len() >= 3);
    assert!(batch.xyz.iter().flatten().all(|v| v.is_finite()));
}
