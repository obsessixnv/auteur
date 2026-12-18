use super::*;
use crate::framing::{Crossing, Framing, mesh::Ray};
use kernel::{Kernel, View};
use store::{model::Model, mount::Mount};

fn ribbon() -> (store::World, Vec<BodyState>, View) {
    let w = store::load("../../scenes/pennant/ribbon.world".as_ref()).unwrap();
    let bodies = Kernel::new(&w.scene).bodies();
    let view = w.scene.views[0].clone();
    (w, bodies, view)
}

#[test]
fn ribbon_follows_both_poses_and_disappears_on_partial_frames() {
    let (w, mut b, v) = ribbon();
    let f = Framing::new(&w, |_| true);
    let shot = |b: &[BodyState], reach, margin| {
        f.sample(&v, b, &w.scene.values, [0., 0., -1.], reach, margin)
    };
    let rest = shot(&b, 4., 0.);
    assert_eq!(rest.sampled, 0x7fff);
    assert_eq!(
        rest.hits[7],
        Some(Crossing {
            id: 10,
            distance: 4.
        })
    );
    for (i, hit) in rest.hits.iter().enumerate() {
        assert_eq!(hit.is_some(), i % 3 == 1);
    }
    assert_eq!(shot(&b, 3.99, 0.).hits, [None; 15]);
    assert_eq!(shot(&b, 5., 1.01).hits, [None; 15]);
    // At the seam the middle two vertices carry each joint equally.
    b[1].position[2] = 2.;
    assert_eq!(shot(&b, 5., 0.).hits[7].unwrap().distance, 3.);
    assert_eq!(shot(&b[..1], 5., 0.).hits, [None; 15]);
    assert_eq!(shot(&b[1..], 5., 0.).hits, [None; 15]);
    b[1].position[2] = 0.;
    assert_eq!(shot(&b, 5., 0.), rest);
    // Turn the whole ribbon upright using the two pivots.
    for body in &mut b {
        body.position = [0., body.position[0], 0.];
        body.rotation = Quat::from_rotation_z(std::f32::consts::FRAC_PI_2).to_array();
    }
    for (i, hit) in shot(&b, 5., 0.).hits.iter().enumerate() {
        assert_eq!(hit.is_some(), i / 3 == 2);
    }
    for body in &mut b {
        body.position[2] = 3.92;
    }
    assert_eq!(shot(&b, 5., 0.).hits, [None; 15]);
}

#[test]
fn owners_filter_by_id_and_exclude_every_joint_with_independent_shared_instances() {
    let (mut w, mut b, v) = ribbon();
    let asset = w.deforms[&10].asset.clone();
    w.deforms.insert(
        20,
        Arc::new(Deform {
            asset: asset.clone(),
            parts: vec![20, 12],
        }),
    );
    // The second palette runs opposite to the sorted list of bodies.
    b.push(BodyState { id: 12, ..b[1] });
    b.push(BodyState { id: 20, ..b[0] });
    let shot = |f: &Framing, b: &[BodyState], id| {
        f.subject(&v, b, &w.scene.values, ([0., 0., -1.], id), 5., 0.)
            .hits[7]
            .map(|h| h.id)
    };
    let f = Framing::new(&w, |_| true);
    assert_eq!(f.parts(), 2);
    assert!(Arc::ptr_eq(&f.skins[0].geometry, &f.skins[1].geometry));
    assert_eq!(shot(&f, &b, None), Some(10));
    for (id, winner) in [(10, 20), (11, 20), (12, 10), (20, 10)] {
        assert_eq!(f.parts_except(Some(id)), 1);
        assert_eq!(shot(&f, &b, Some(id)), Some(winner));
    }
    let one = Framing::new(&w, |id| id == 10);
    assert_eq!(one.parts_except(None), 1);
    assert_eq!(one.parts_except(Some(11)), 0);
    assert_eq!(shot(&one, &b, Some(11)), None);
    assert_eq!(Framing::new(&w, |id| (11..=12).contains(&id)).parts(), 0);
    b[2].position[2] = 1.;
    assert_eq!(shot(&f, &b, None), Some(20));
    assert_eq!(shot(&one, &b, None), Some(10));
    // Both sides of a tie with an existing rigid crossing.
    b[2].position[2] = 0.;
    for id in [5, 15] {
        b.push(BodyState {
            id,
            position: [0.; 3],
            ..b[0]
        });
        b.sort_by_key(|body| body.id);
        w.models.insert(id, Arc::new(asset.mesh.clone()));
        assert_eq!(
            shot(&Framing::new(&w, |_| true), &b, None),
            Some(id.min(10))
        );
        w.models.remove(&id);
        b.retain(|p| p.id != id);
    }
    // An attachment has its own owner even on the tested joint.
    w.lighting.mounts.insert(
        15,
        Arc::new(Mount {
            parent: 11,
            position: [-1., 0., 0.],
            show: None,
            slide: vec![],
            rotate: vec![],
            span: None,
            model: Arc::new(asset.mesh.clone()),
            appearance: Default::default(),
        }),
    );
    let f = Framing::new(&w, |_| true);
    assert_eq!(f.parts_except(Some(11)), 2);
    assert_eq!(shot(&f, &b, None), Some(10));
    assert_eq!(shot(&f, &b, Some(11)), Some(15));
}

#[test]
fn allowed_weight_rounding_can_move_a_vertex_outside_the_exact_unit_sum_box() {
    let (mut w, mut b, mut v) = ribbon();
    let binding = Arc::make_mut(w.deforms.get_mut(&10).unwrap());
    Arc::make_mut(&mut binding.asset)
        .weights
        .fill([0.5, 0.500009, 0., 0.]);
    for body in &mut b {
        body.position[0] += 1000.;
    }
    let f = Framing::new(&w, |_| true);
    // The true right edge reaches 1001.009 despite a joint box ending at 1001.
    for (x, expected) in [(1001.005, true), (1001.01, false)] {
        v.position[0] = x;
        v.target[0] = x;
        let frame = f.sample(&v, &b, &w.scene.values, [x, 0., -1.], 5., 0.);
        assert_eq!(frame.hits[7].is_some(), expected);
    }
}

// Six rows of eight joint pivots. Each patch interpolates four of them.
fn sheet(steps: usize) -> (store::World, Vec<BodyState>, View) {
    let (mut w, b, v) = ribbon();
    let point = |x: f32, y: f32| [0.4 * x - 1.4, 0.4 * y - 1., 0.];
    let mut bodies: Vec<_> = (0..48)
        .map(|k| BodyState {
            // Deliberately separate palette order from body order.
            id: 10 + k * 17 % 48,
            position: point((k % 8) as f32, (k / 8) as f32),
            ..b[0]
        })
        .collect();
    let mut asset = DeformMesh {
        mesh: Model::default(),
        joints: Vec::new(),
        weights: Vec::new(),
        inverse: bodies
            .iter()
            .map(|b| Mat4::from_translation(-Vec3::from_array(b.position)).to_cols_array())
            .collect(),
    };
    let stride = (7 * steps + 1) as u32;
    for y in 0..=5 * steps {
        for x in 0..=7 * steps {
            let (u, v) = (x as f32 / steps as f32, y as f32 / steps as f32);
            let (i, j) = ((x / steps).min(6), (y / steps).min(4));
            let (s, t) = (u - i as f32, v - j as f32);
            let joint = (j * 8 + i) as u16;
            asset.joints.push([joint, joint + 1, joint + 8, joint + 9]);
            asset
                .weights
                .push([(1. - s) * (1. - t), s * (1. - t), (1. - s) * t, s * t]);
            let n = asset.mesh.positions.len() as u32;
            asset.mesh.positions.push(point(u, v));
            if x != 0 && y != 0 {
                asset.mesh.indices.extend([
                    n - stride - 1,
                    n - stride,
                    n,
                    n - stride - 1,
                    n,
                    n - 1,
                ]);
            }
        }
    }
    w.deforms.insert(
        10,
        Arc::new(Deform {
            asset: Arc::new(asset),
            parts: bodies.iter().map(|p| p.id).collect(),
        }),
    );
    bodies.sort_unstable_by_key(|body| body.id);
    (w, bodies, v)
}

#[test]
fn folded_sheets_match_all_posed_triangles_over_seeded_translations_and_turns() {
    let (w, rest, view) = sheet(4);
    let binding = &w.deforms[&10];
    let asset = &binding.asset;
    let palette: Vec<_> = binding
        .parts
        .iter()
        .map(|&id| rest.iter().position(|p| p.id == id).unwrap())
        .collect();
    let f = Framing::new(&w, |_| true);
    let mut hits = 0;
    for seed in 1..=64_u32 {
        let mut state = seed;
        let mut noise = || {
            state = state.wrapping_mul(1664525).wrapping_add(1013904223);
            state as f32 / u32::MAX as f32 * 2. - 1.
        };
        let mut bodies = rest.clone();
        for body in &mut bodies {
            body.position[0] += noise() * 0.45;
            body.position[1] += noise() * 0.35;
            body.position[2] += noise() * 1.3;
            body.rotation = (Quat::from_rotation_x(noise() * 2.5)
                * Quat::from_rotation_y(noise() * 2.5)
                * Quat::from_rotation_z(noise() * 2.5))
            .to_array();
        }
        let stop = 4. + noise();
        let shot = f.sample(&view, &bodies, &w.scene.values, [0., 0., -1.], stop, 0.);
        // Independent pose calculation using body-local offsets, followed
        // by the same two-sided ray test with no spatial rejection.
        let vertices: Vec<_> = asset
            .mesh
            .positions
            .iter()
            .enumerate()
            .map(|(i, &p)| {
                let mut out = Vec3::ZERO;
                for slot in 0..4 {
                    let j = usize::from(asset.joints[i][slot]);
                    let offset = std::array::from_fn(|k| p[k] + asset.inverse[j][12 + k]);
                    let point = bodies[palette[j]].world_point(offset);
                    out += Vec3::from_array(point) * asset.weights[i][slot];
                }
                out
            })
            .collect();
        for (i, actual) in shot.hits.into_iter().enumerate() {
            let scale = (view.fov.to_radians() * 0.5).tan();
            let ray = Ray {
                eye: Vec3::from_array(view.position),
                direction: Vec3::new(
                    ((i / 3) as f32 * 0.325 - 0.65) * scale,
                    ((i % 3) as f32 * 0.28 - 0.28) * scale,
                    -1.,
                ),
                start: 0.1,
            };
            let expected = asset
                .mesh
                .indices
                .chunks_exact(3)
                .filter_map(|t| {
                    ray.triangle(std::array::from_fn(|j| vertices[t[j] as usize]), stop)
                })
                .min_by(f32::total_cmp)
                .map(|d| d * ray.direction.length());
            assert_eq!(actual.is_some(), expected.is_some(), "seed {seed}, ray {i}");
            if let Some(h) = actual {
                hits += 1;
                assert_eq!(h.id, 10);
                assert!(
                    (h.distance - expected.unwrap()).abs() < 0.0001,
                    "seed {seed}, ray {i}: {h:?} vs {expected:?}"
                );
            }
        }
    }
    assert!((200..800).contains(&hits), "hits {hits} of 960");
}

#[test]
fn a_large_sheet_builds_its_tree_only_on_demand_and_preserves_a_small_hole() {
    let (mut w, mut b, view) = sheet(14);
    let binding = Arc::make_mut(w.deforms.get_mut(&10).unwrap());
    let mesh = &mut Arc::make_mut(&mut binding.asset).mesh;
    assert_eq!(mesh.indices.len() / 3, 13720);
    mesh.indices = mesh
        .indices
        .chunks_exact(3)
        .filter(|t| {
            t.iter().all(|&i| {
                let [x, y, _] = mesh.positions[i as usize];
                x.abs().max(y.abs()) > 0.01
            })
        })
        .flatten()
        .copied()
        .collect();
    let f = Framing::new(&w, |_| true);
    let shot =
        |b: &[BodyState], reach| f.sample(&view, b, &w.scene.values, [0., 0., -1.], reach, 0.);
    let tree = &f.skins[0].geometry.tree;
    assert_eq!(shot(&b, 3.).hits, [None; 15]);
    let mut shifted = b.clone();
    for body in &mut shifted {
        body.position[0] += 5.;
    }
    assert_eq!(shot(&shifted, 5.).hits, [None; 15]);
    assert!(tree.get().is_none());
    let hit = shot(&b, 5.);
    assert!(tree.get().is_some());
    assert_eq!(hit.hits[7], None);
    assert_eq!(hit.hits.iter().flatten().count(), 14);
    for body in &mut b {
        body.position[0] += 0.1;
    }
    assert_eq!(shot(&b, 5.).hits.iter().flatten().count(), 15);
}
