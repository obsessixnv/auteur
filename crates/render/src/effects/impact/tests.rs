use super::{
    Blood, Layer,
    deposits::Deposit,
    flight::Flight,
    mesh::{Batch, Kind, Picture},
    receivers::Field,
    sample,
};
use crate::{Colours, Looks};
use bevy::prelude::{Quat, Vec3};
use kernel::{BodyState, Effect, EffectKind, Scene};
use std::{collections::BTreeSet, time::Instant};
use store::model::{Model, Models};

fn poses(scene: &Scene) -> Vec<BodyState> {
    scene
        .bodies
        .iter()
        .map(|b| BodyState {
            id: b.id,
            position: b.position,
            rotation: b.rotation,
            linear_velocity: b.linear_velocity,
            angular_velocity: b.angular_velocity,
        })
        .collect()
}

// The model plane straddles the diagonal of two triangles, has no collider
// and is much larger than its authored proxy sphere.
fn wall() -> (Scene, Models) {
    let mut scene = Scene::parse("body 2 static ball 0.01 at 0 1 -2").unwrap();
    scene.bodies[0].collision = false;
    let model = Model {
        revision: 1,
        positions: vec![[-1., -1., 0.], [1., -1., 0.], [1., 1., 0.], [-1., 1., 0.]],
        indices: vec![0, 1, 2, 0, 2, 3],
        ..Model::default()
    };
    (scene, Models::from([(2, model.into())]))
}

#[test]
fn rigid_triangle_receivers_are_finite_and_follow_authored_transforms() {
    let (scene, models) = wall();
    let mut states = poses(&scene);
    let colours = Colours::new();
    let mut looks = Looks::from(&colours);
    looks.models = Some(&models);
    let mut field = Field::default();
    let mut covered = BTreeSet::new();
    let p = Vec3::from_array(states[0].position);
    for angle in [0., 0.73, -1.7] {
        let q = Quat::from_rotation_y(angle);
        let n = q * Vec3::Z;
        states[0].rotation = q.to_array();
        assert!(field.update(&scene, &states, &looks, &covered));
        assert!(!field.update(&scene, &states, &looks, &covered));
        let near = p + (q * Vec3::X) * 0.84;
        let hit = field.cast(near + n * 1.35, near - n * 2.7).unwrap();
        assert!((hit.point - near).length() < 1e-5);
        assert!(hit.normal.dot(n) > 0.99999);
        assert!((hit.fraction - 1. / 3.).abs() < 1e-5);
        let miss = p + (q * Vec3::X) * 1.01;
        assert!(field.cast(miss + n, miss - n).is_none());
    }
    covered.insert(2);
    assert!(field.update(&scene, &states, &looks, &covered));
    assert!(field.cast(p + Vec3::Z, p - Vec3::Z).is_none());
}

#[test]
fn narrow_inlays_cannot_consume_the_whole_mark_before_the_centre_is_visited() {
    // The top and bottom lips barely overlap the projection. The central
    // twelve tiles can fit in the face budget even when both lips cannot.
    let (scene, _) = wall();
    let mut model = Model {
        revision: 1,
        ..Model::default()
    };
    for x in 0..=12 {
        for y in [-1., -0.17, 0.17, 1.] {
            model.positions.push([x as f32 / 6. - 1., y, 0.]);
        }
        if x < 12 {
            for y in 0..3 {
                let i = x * 4 + y;
                model.indices.extend([i, i + 4, i + 5, i, i + 5, i + 1]);
            }
        }
    }
    let models = Models::from([(2, model.into())]);
    let colours = Colours::new();
    let mut looks = Looks::from(&colours);
    looks.models = Some(&models);
    let mut field = Field::default();
    field.update(&scene, &poses(&scene), &looks, &BTreeSet::new());
    let hit = field.cast(Vec3::Y, Vec3::new(0., 1., -3.)).unwrap();
    let velocity = Vec3::new(8., 0., -1.);
    let footprint = super::deposits::Stroke::new(hit.point, hit.normal, velocity, 0.1, 5);
    let stain = Deposit::new(
        &field,
        hit,
        velocity,
        Vec3::ZERO,
        0.1,
        5,
        EffectKind::Pigment,
    );
    let mut batch = Batch::default();
    stain.draw(&mut batch, 1., 30.);
    let mut area = 0.;
    let (triangles, extra) = batch.indices.as_chunks::<3>();
    assert!(extra.is_empty());
    for triangle in triangles {
        let p = |i: usize| Vec3::from_array(batch.xyz[triangle[i] as usize]);
        area += (p(1) - p(0)).cross(p(2) - p(0)).z * 0.5;
    }
    let visible = area / (4. * footprint.half[0] * footprint.half[1]);
    assert!(
        (0.82..=1.00001).contains(&visible),
        "projected area {visible}"
    );
    // Every selected triangle emits its own polygon. Each convex polygon
    // contributes two more vertices than triangles.
    assert_eq!(batch.xyz.len() - batch.indices.len() / 3, 32 * 2);
}

#[test]
fn gravity_drives_wall_runs_and_drying_reduces_specular_without_leaking_past_the_edge() {
    let (scene, models) = wall();
    let colours = Colours::new();
    let mut looks = Looks::from(&colours);
    looks.models = Some(&models);
    let mut field = Field::default();
    field.update(&scene, &poses(&scene), &looks, &BTreeSet::new());
    let p = Vec3::new(0.94, 1.94, -2.);
    let hit = field.cast(p + Vec3::Z, p - Vec3::Z).unwrap();
    let seed = (0..100).find(|&s| sample(s, 23) > 0.21).unwrap();
    let mark = Deposit::new(
        &field,
        hit,
        Vec3::new(0.7, -0.6, -4.),
        Vec3::NEG_Y * 9.81,
        0.038,
        seed,
        EffectKind::Pigment,
    );
    let draw = |age| {
        let mut batch = Batch::default();
        mark.draw(&mut batch, age, 60. - age);
        assert!(batch.xyz.len() >= 4);
        for &[x, y, z] in &batch.xyz {
            assert!(x.abs() <= 1.00001 && (-0.00001..=2.00001).contains(&y));
            assert!((0.0004..0.002).contains(&(z + 2.)), "wall depth {z}");
        }
        batch
    };
    let lower = |b: &Batch| b.xyz.iter().map(|p| p[1]).fold(f32::INFINITY, f32::min);
    let first = draw(0.15);
    let run = draw(3.9);
    let dry = draw(49.);
    assert!(lower(&first) - lower(&run) > 0.08);
    assert!(run.finish[0][0] + 0.18 < dry.finish[0][0]);
    assert!(run.colours[0][0] > 1.8 * dry.colours[0][0]);
    assert_eq!(draw(0.15), first);
}

fn launch(tick: u64, kind: EffectKind) -> Effect {
    Effect {
        tick,
        kind,
        origin: [0., 1.4, 0.],
        normal: [2., 0.2, -11.],
    }
}

fn room() -> Scene {
    Scene::parse(
        "body 1 static box 20 .2 20 at 0 -.1 0
                  body 2 static box 8 4 .012 at 0 2 -1.5
                  body 3 dynamic box 1 1 1 at 0 1.4 -.52",
    )
    .unwrap()
}

#[test]
fn trajectories_stop_on_the_first_drawable_face_and_hard_materials_rebound() {
    let scene = room();
    let colours = Colours::new();
    let mut field = Field::default();
    field.update(
        &scene,
        &poses(&scene),
        &Looks::from(&colours),
        &BTreeSet::new(),
    );
    let gravity = Vec3::from_array(scene.gravity);
    let axis = Vec3::from_array(launch(0, EffectKind::Water).normal).normalize();
    for kind in [
        EffectKind::Pigment,
        EffectKind::Water,
        EffectKind::HotMetal,
        EffectKind::Chips,
    ] {
        let flight = Flight::new(launch(0, kind), &field, gravity, Blood::Full);
        let mut wall_hits = 0;
        let mut rebounds = 0;
        for f in &flight.fragments {
            assert!(f.path.speed(0.).dot(axis) > 0.);
            let Some(hit) = f.path.hit else {
                continue;
            };
            assert!(f.path.end <= f.life);
            if hit.normal.z > 0.999 {
                wall_hits += 1;
                assert!((hit.point.z + 1.494).abs() < 0.0001);
                assert!((hit.point - f.path.at(f.path.end)).length() < 0.003);
            } else {
                assert!(hit.normal.y > 0.999 && hit.point.y.abs() < 0.0001);
            }
            if let Some(b) = f.bounce {
                rebounds += 1;
                assert!(b.speed(0.).dot(hit.normal) > 0.);
            }
        }
        println!("{kind:?} {wall_hits} wall hits and {rebounds} rebounds");
        assert!(wall_hits >= 3);
        assert_eq!(
            rebounds > 0,
            matches!(kind, EffectKind::Chips | EffectKind::HotMetal)
        );
    }
}

fn picture(layer: &mut Layer, scene: &Scene, tick: u64) -> Picture {
    let colours = Colours::new();
    let looks = Looks::from(&colours).at_tick(tick);
    layer
        .picture(scene, &poses(scene), &looks, &BTreeSet::new())
        .unwrap_or_default()
}

#[test]
fn direct_transfer_selects_only_the_named_part_and_follows_its_full_pose() {
    let mut scene = Scene::parse(
        "body 7 static box .2 .16 .03 collision off
         body 8 dynamic box .2 .16 .03",
    )
    .unwrap();
    scene.effects.push(Effect {
        tick: 0,
        kind: EffectKind::Stain(8),
        origin: [0.02, 0., 0.02],
        normal: [2., 1., -7.],
    });
    let mut layer = Layer::default();
    let mut local = picture(&mut layer, &scene, 15);
    assert!(local.batch(Kind::Solid).xyz.is_empty());
    assert!(layer.flights.is_empty());
    let before = local.batch(Kind::Stain);
    assert!(before.xyz.len() >= 4);
    assert!(
        before.xyz.iter().all(|p| p[0].abs() <= 0.10001
            && p[1].abs() <= 0.08001
            && (0.015..0.017).contains(&p[2]))
    );
    let offset = Vec3::new(1.6, 0.37, -2.54);
    for angle in [0.23, -1.7, 2.37, -3.1] {
        let rotation = Quat::from_rotation_x(angle) * Quat::from_rotation_z(1.4);
        scene.bodies[1].position = offset.to_array();
        scene.bodies[1].rotation = rotation.to_array();
        let mut moved = picture(&mut layer, &scene, 15);
        assert_eq!(moved, picture(&mut Layer::default(), &scene, 15));
        let after = moved.batch(Kind::Stain);
        assert_eq!(before.xyz.len(), after.xyz.len());
        assert_eq!(before.finish, after.finish);
        assert_eq!(before.indices, after.indices);
        for (i, p) in before.xyz.iter().enumerate() {
            let expected = offset + rotation * Vec3::from_array(*p);
            assert!(Vec3::from_array(after.xyz[i]).distance(expected) < 1e-5);
            assert!(Vec3::from_array(after.normals[i]).dot(rotation * Vec3::Z) > 0.99999);
        }
    }
    let mut dry = picture(&mut layer, &scene, 2500);
    assert!(before.finish[0][0] + 0.18 < dry.batch(Kind::Stain).finish[0][0]);
    layer.blood = Blood::Reduced;
    let mut small = picture(&mut layer, &scene, 15);
    assert_ne!(small, Picture::default());
    let width = |b: &Batch| {
        b.xyz
            .iter()
            .map(|p| Vec3::from_array(*p).distance(Vec3::from_array(b.xyz[0])))
            .fold(0., f32::max)
    };
    assert!(width(small.batch(Kind::Stain)) < width(before) * 0.4);
    assert_eq!(picture(&mut layer, &scene, 120), Picture::default());
    layer.blood = Blood::Off;
    assert_eq!(picture(&mut layer, &scene, 15), Picture::default());
    layer.blood = Blood::Full;
    assert_eq!(picture(&mut layer, &scene, 2500), dry);
    assert_eq!(picture(&mut layer, &scene, 3601), Picture::default());
}

#[test]
fn contact_uses_small_render_triangles_and_rejects_missing_or_overloaded_surfaces() {
    let (mut scene, _) = wall();
    scene.effects.push(Effect {
        tick: 5,
        kind: EffectKind::Stain(2),
        origin: [0.052, 0., 0.024],
        normal: [3., 1., -8.],
    });
    let draw = |layer: &mut Layer, revision, z, copies, covered| {
        let colours = Colours::new();
        let model = Model {
            revision,
            positions: vec![
                [-0.05, -0.02, z],
                [0.05, -0.02, z],
                [0.05, 0.02, z],
                [-0.05, 0.02, z],
            ],
            indices: [0, 1, 2, 0, 2, 3].repeat(copies),
            ..Model::default()
        };
        let models = Models::from([(2, model.into())]);
        let mut looks = Looks::from(&colours).at_tick(25);
        looks.models = Some(&models);
        layer
            .picture(&scene, &poses(&scene), &looks, &covered)
            .unwrap_or_default()
    };
    let mut layer = Layer::default();
    let mut film = draw(&mut layer, 1, 0., 1, BTreeSet::new());
    let batch = film.batch(Kind::Stain);
    assert!(batch.xyz.len() >= 3);
    for &[x, y, z] in &batch.xyz {
        assert!(x.abs() <= 0.05001 && (y - 1.).abs() <= 0.02001 && (-2.0..-1.998).contains(&z));
    }
    // Skin or deformation owns this pivot. Never mark its hidden proxy.
    assert_eq!(
        draw(&mut layer, 1, 0., 1, BTreeSet::from([2])),
        Picture::default()
    );
    assert_eq!(draw(&mut layer, 1, 0., 1, BTreeSet::new()), film);
    assert_eq!(
        draw(&mut layer, 2, -0.2, 1, BTreeSet::new()),
        Picture::default()
    );
    assert_eq!(
        draw(&mut layer, 3, 0., 2049, BTreeSet::new()),
        Picture::default()
    );
    assert_eq!(
        draw(&mut layer, 4, 0., 32769, BTreeSet::new()),
        Picture::default()
    );
    assert_eq!(draw(&mut layer, 1, 0., 1, BTreeSet::new()), film);
}

#[test]
fn a_rigid_mount_uses_parent_metres_even_when_the_joint_is_covered() {
    use std::sync::Arc;
    use store::{lighting::Lighting, mount::Mount};

    let (mut scene, mut models) = wall();
    // A small steel plate. Force the stroke to clip at its outer edge
    // as well as across the shared diagonal.
    for p in &mut Arc::make_mut(models.get_mut(&2).unwrap()).positions {
        p[0] *= 0.064;
        p[1] *= 0.081;
    }
    scene.effects.push(Effect {
        tick: 5,
        kind: EffectKind::Stain(2),
        origin: [0.23, -0.12, 0.41],
        normal: [3., 1., -8.],
    });
    let mut lighting = Lighting::default();
    let mount = |z| {
        Arc::new(Mount {
            parent: 2,
            model: models[&2].clone(),
            position: [0.23, -0.12, z],
            slide: vec![],
            rotate: vec![],
            span: None,
            show: None,
            appearance: Default::default(),
        })
    };
    lighting.mounts.insert(3, mount(0.39));
    lighting.mounts.insert(4, mount(0.41));
    lighting.opacities.insert(2, "conceal_proxy".into());
    let colours = Colours::new();
    let covered = BTreeSet::from([2]);
    let draw =
        |layer: &mut Layer, light: &Lighting, states: &[BodyState], hidden: &BTreeSet<u64>| {
            let mut looks = Looks::from(&colours).at_tick(17);
            looks.lighting = Some(light);
            layer
                .picture(&scene, states, &looks, hidden)
                .unwrap_or_default()
        };
    let mut layer = Layer::default();
    let mut states = poses(&scene);
    let bare = BTreeSet::new();
    assert_eq!(
        draw(&mut layer, &lighting, &states, &covered),
        Picture::default()
    );
    lighting.stain_mounts.insert(2, 3);
    let mut drawn = draw(&mut layer, &lighting, &states, &covered);
    assert_eq!(drawn, draw(&mut layer, &lighting, &states, &bare));
    let before = drawn.batch(Kind::Stain);
    assert!(before.xyz.len() >= 6);
    // The chosen face is 20 mm farther away than the sibling.
    assert!(
        before
            .xyz
            .iter()
            .all(|&[x, y, z]| (x - 0.23).abs() < 0.06401
                && (y - 0.88).abs() < 0.08101
                && (-1.61..-1.608).contains(&z))
    );
    assert!(before.xyz.iter().any(|p| (p[0] - 0.294).abs() < 0.00001));
    // Baking the attachment offset into an ordinary rigid model gives
    // the same clipped polygons down to ten micrometres.
    let mut translated = models.clone();
    let offset = Vec3::from_array(lighting.mounts[&3].position);
    for p in &mut Arc::make_mut(translated.get_mut(&2).unwrap()).positions {
        *p = (Vec3::from_array(*p) + offset).to_array();
    }
    let mut direct = Looks::from(&colours).at_tick(17);
    direct.models = Some(&translated);
    let mut plain = Layer::default()
        .picture(&scene, &states, &direct, &bare)
        .unwrap();
    let expected = plain.batch(Kind::Stain);
    assert_eq!(before.xyz.len(), expected.xyz.len());
    for &p in &before.xyz {
        assert!(
            expected
                .xyz
                .iter()
                .any(|&v| Vec3::from_array(p).distance(Vec3::from_array(v)) < 0.00001)
        );
    }
    let q = Quat::from_rotation_y(1.37);
    let from = Vec3::from_array(states[0].position);
    states[0].position = [1., 0., 0.];
    states[0].rotation = q.to_array();
    let mut turned = draw(&mut layer, &lighting, &states, &covered);
    let after = turned.batch(Kind::Stain);
    assert_eq!(before.xyz.len(), after.xyz.len());
    for (&a, &b) in before.xyz.iter().zip(&after.xyz) {
        let expected = Vec3::X + q * (Vec3::from_array(a) - from);
        assert!(expected.distance(Vec3::from_array(b)) < 0.00001);
    }
    // Same geometry and revision, but an offset edit invalidates the patch.
    lighting.mounts.insert(3, mount(0.26));
    assert_eq!(
        draw(&mut layer, &lighting, &states, &covered),
        Picture::default()
    );
    lighting.stain_mounts.insert(2, 4);
    let fresh = draw(&mut Layer::default(), &lighting, &states, &covered);
    assert_ne!(fresh, Picture::default());
    assert_eq!(draw(&mut layer, &lighting, &states, &covered), fresh);
    // A selected attachment never becomes a ballistic receiver.
    let mut looks = Looks::from(&colours);
    looks.lighting = Some(&lighting);
    let mut field = Field::default();
    assert!(!field.update(&scene, &states, &looks, &bare));
}

#[test]
fn cold_seek_reverse_edits_and_expiry_recreate_the_same_geometry() {
    let mut scene = room();
    scene.effects.push(launch(0, EffectKind::Pigment));
    let mut layer = Layer::default();
    let mut early = picture(&mut layer, &scene, 4);
    assert!(early.batch(Kind::Solid).xyz.len() > 100);
    let mut late = picture(&mut layer, &scene, 156);
    assert!(late.batch(Kind::Solid).xyz.is_empty());
    assert!(late.batch(Kind::Stain).xyz.len() > 45);
    assert_eq!(late, picture(&mut Layer::default(), &scene, 156));
    assert_eq!(early, picture(&mut layer, &scene, 4));
    scene.bodies[1].position[2] -= 0.8;
    let moved = picture(&mut layer, &scene, 156);
    assert_ne!(late, moved);
    assert_eq!(moved, picture(&mut Layer::default(), &scene, 156));
    assert_eq!(picture(&mut layer, &scene, 3601), Picture::default());
    assert_eq!(picture(&mut layer, &scene, 0), Picture::default());
}

#[test]
fn local_preferences_filter_only_pigment_and_can_change_during_a_seek() {
    let mut scene = room();
    scene.effects.push(launch(0, EffectKind::Pigment));
    let mut layer = Layer::default();
    let mut air = picture(&mut layer, &scene, 5);
    let mut wet = picture(&mut layer, &scene, 42);
    layer.blood = Blood::Reduced;
    let mut beads = picture(&mut layer, &scene, 5);
    let mut spots = picture(&mut layer, &scene, 42);
    assert!(!beads.batch(Kind::Solid).xyz.is_empty());
    assert!(beads.batch(Kind::Solid).xyz.len() * 5 < air.batch(Kind::Solid).xyz.len());
    assert!(!spots.batch(Kind::Stain).xyz.is_empty());
    assert!(spots.batch(Kind::Stain).xyz.len() * 5 < wet.batch(Kind::Stain).xyz.len());
    assert_eq!(picture(&mut layer, &scene, 120), Picture::default());
    layer.blood = Blood::Full;
    assert_eq!(picture(&mut layer, &scene, 42), wet);
    layer.blood = Blood::Off;
    assert_eq!(picture(&mut layer, &scene, 42), Picture::default());
    assert_eq!(picture(&mut layer, &scene, 5), Picture::default());
    layer.blood = Blood::Full;
    assert_eq!(picture(&mut layer, &scene, 5), air);

    scene.effects.clear();
    for kind in [EffectKind::Water, EffectKind::HotMetal, EffectKind::Chips] {
        scene.effects.push(launch(0, kind));
    }
    let reference = picture(&mut Layer::default(), &scene, 6);
    assert_ne!(reference, Picture::default());
    layer.blood = Blood::Reduced;
    assert_eq!(picture(&mut layer, &scene, 6), reference);
    scene.effects.push(launch(0, EffectKind::Pigment));
    layer.blood = Blood::Off;
    assert_eq!(picture(&mut layer, &scene, 6), reference);
}

#[test]
fn sustained_launch_pressure_has_finite_geometry_and_a_fixed_budget() {
    let mut scene = room();
    let mut layer = Layer::default();
    let start = Instant::now();
    for tick in 0..96 {
        for kind in [
            EffectKind::Pigment,
            EffectKind::Pigment,
            EffectKind::Pigment,
            EffectKind::Water,
            EffectKind::Water,
            EffectKind::Chips,
            EffectKind::HotMetal,
            EffectKind::HotMetal,
        ] {
            scene.effects.push(launch(tick, kind));
        }
    }
    let mut result = picture(&mut layer, &scene, 96);
    assert!(layer.flights.len() <= 167);
    let mut total = 0;
    for kind in [
        Kind::Solid,
        Kind::Stain,
        Kind::Water,
        Kind::Puddle,
        Kind::Metal,
    ] {
        let b = result.batch(kind);
        assert!(b.xyz.iter().flatten().all(|n| n.is_finite()));
        assert!(b.indices.iter().all(|&i| (i as usize) < b.xyz.len()));
        assert_eq!(b.xyz.len(), b.normals.len());
        assert_eq!(b.xyz.len(), b.colours.len());
        assert_eq!(b.indices.len() % 3, 0);
        total += b.xyz.len();
    }
    println!(
        "{} launches, {total} vertices in {:?}",
        layer.flights.len(),
        start.elapsed()
    );
    assert!((5000..350_000).contains(&total));
    assert!(start.elapsed().as_secs() < 5);
}

#[test]
fn an_opted_in_opening_warms_zero_area_geometry_before_real_launches() {
    use bevy::prelude::{Assets, Image, Mesh, StandardMaterial, World};

    let mut world = World::new();
    world.init_resource::<Assets<Mesh>>();
    world.init_resource::<Assets<Image>>();
    world.init_resource::<Assets<StandardMaterial>>();
    world.insert_non_send(crate::WindowInput::default());
    let mut layer = Layer::default();
    let mut display = store::parse("1.body static\n1.shape box 1 1 1\nworld.complete").unwrap();
    let states = poses(&display.scene);
    let covered = BTreeSet::new();
    let mut show = |world: &mut World, display: &store::World, tick| {
        layer.draw(
            world,
            &display.scene,
            &states,
            &Looks::from(display).at_tick(tick),
            &covered,
            false,
        );
    };
    world.non_send_mut::<crate::WindowInput>().preparing = true;
    show(&mut world, &display, 0);
    assert!(world.resource::<Assets<Mesh>>().is_empty());
    display.lighting.environment.impact_warmup = true;
    show(&mut world, &display, 0);
    show(&mut world, &display, 0);
    let meshes = world.resource::<Assets<Mesh>>();
    assert_eq!(meshes.len(), 5);
    for (_, mesh) in meshes.iter() {
        let p = mesh
            .attribute(Mesh::ATTRIBUTE_POSITION)
            .unwrap()
            .as_float3()
            .unwrap();
        assert_eq!(p, &[[0.; 3]; 3]);
    }
    world.non_send_mut::<crate::WindowInput>().preparing = false;
    show(&mut world, &display, 0);
    display.scene.effects.push(launch(0, EffectKind::Pigment));
    show(&mut world, &display, 6);
    assert_eq!(world.resource::<Assets<StandardMaterial>>().len(), 5);
}

#[test]
fn splash_length_tracks_obliqueness_even_when_the_impact_is_fast() {
    use super::deposits::Stroke;
    let at = Vec3::new(0.7, 1.0, -0.5);
    for seed in 0..96 {
        let strike = |v, r| Stroke::new(at, Vec3::Y, v, r, seed);
        let aspect = |s: &Stroke| s.half[0] / s.half[1];
        let normal = strike(-Vec3::Y * 12., 0.02);
        let steep = strike(Vec3::new(3., -9., 1.), 0.02);
        let shallow = strike(Vec3::new(8., -1., 0.), 0.02);
        let bead = strike(Vec3::new(8., -1., 0.), 0.003);
        assert!(normal.tile < 6 && steep.tile < 6);
        assert!((6..10).contains(&shallow.tile));
        assert!((10..12).contains(&bead.tile));
        assert!((1.0..=1.2).contains(&aspect(&normal)));
        assert!((aspect(&normal)..=1.3).contains(&aspect(&steep)));
        assert!((3.0..=4.02).contains(&aspect(&shallow)));
        assert!((1.0..=2.0).contains(&aspect(&bead)));
        for s in [&normal, &steep, &shallow, &bead] {
            let contact = s.centre - super::atlas::ADVANCE * s.half[0] * s.along;
            assert!(contact.distance(at) < 1e-6);
            assert!(s.along.is_normalized() && s.along.y.abs() < 1e-6);
        }
    }
}
