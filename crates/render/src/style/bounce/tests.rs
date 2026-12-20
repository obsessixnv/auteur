use super::*;
use bevy::math::Vec2;
use tree::{Face, Tree};

const FLOOR: &str = "world.skylight 0
world.sun 0 1 .01 1 1 1 2400
world.ambient 0 0 0 0
1.body static
1.shape box 2000 .2 2000
1.position 0 -.1 0
1.colour 1 .5 0
";
fn scene(extra: &str) -> World {
    store::parse(&format!("{FLOOR}{extra}world.complete")).unwrap()
}

fn plan() -> Plan {
    Plan {
        min: [-1., 0.2, -1.],
        max: [1., 1.8, 1.],
        size: [1; 3],
        samples: 1024,
        include: vec![[1, 99]],
    }
}

#[test]
fn the_sunlit_plane_matches_the_lambertian_integral_and_an_overhang_blocks_it() {
    let world = scene("");
    let out = bake(&world, plan(), 1).unwrap();
    let expected = 2400. / (PI * (1.0001_f32).sqrt());
    let cube = out.field.cubes[0];
    println!("red floor {cube:?} normal {expected}");
    assert!((cube[3][0] - expected).abs() < 0.1);
    assert!((cube[3][1] - expected * 0.21404114).abs() < 0.1);
    assert_eq!(cube[3][2], 0.);
    assert_eq!(cube[2], [0.; 3]);
    for i in [0, 1, 4, 5] {
        assert!((cube[i][0] - expected * 0.5).abs() < expected * 0.012);
    }
    let roof = scene("2.body static\n2.shape box 3000 .2 3000\n2.position 0 2.2 0\n");
    let dark = bake(&roof, plan(), 2).unwrap();
    assert_eq!(dark.field.cubes[0], [[0.; 3]; 6]);
    assert_ne!(dark.field.source, out.field.source);
    assert_eq!(signature(&roof, &plan()).unwrap(), dark.field.source);
}

#[test]
fn turning_a_sky_detail_invalidates_the_bake_even_with_the_same_pixels() {
    let mut world = scene("");
    let texture = store::model::Texture {
        width: 2,
        height: 2,
        rgba: [255; 16].into(),
        base_level_only: true,
    };
    world.lighting.horizon = Some(store::lighting::Horizon {
        file: "sky.png".into(),
        revision: 1,
        full: true,
        row: 0.5,
        yaw: 0.,
        blend: 0.,
        texture: texture.clone(),
        detail: None,
    });
    let plain = signature(&world, &plan()).unwrap();
    let mut keys = std::collections::BTreeSet::from([plain]);
    for angles in [[0., 0., 12.], [1., 0., 12.], [0., 1., 12.], [0., 0., 13.]] {
        world.lighting.horizon.as_mut().unwrap().detail = Some(store::lighting::SkyDetail {
            file: "moon.png".into(),
            angles,
            texture: texture.clone(),
        });
        assert!(keys.insert(signature(&world, &plan()).unwrap()));
    }
}

#[test]
fn face_scheduling_is_irrelevant_and_a_camera_does_not_invalidate_lighting() {
    let w = scene("2.body static\n2.shape ball .2\n2.position .3 1 0\n2.light 0 .4 1 500 2\n");
    let p = Plan {
        size: [9, 5, 7],
        samples: 96,
        ..plan()
    };
    let a = bake(&w, p.clone(), 1).unwrap();
    let b = bake(&w, p.clone(), 6).unwrap();
    assert!(a.field.encode().unwrap() == b.field.encode().unwrap());
    assert_eq!(a.lights, 1);
    assert_eq!(a.embedded, a.filled);
    assert!(a.embedded > 0);
    let mut other = w.clone();
    other.scene.views.push(crate::View {
        id: 4,
        position: [0., 0., 5.],
        target: [0.; 3],
        fov: 36.,
    });
    assert_eq!(signature(&other, &p).unwrap(), a.field.source);
    other.colours.insert(1, [0., 1., 0.]);
    assert_ne!(signature(&other, &p).unwrap(), a.field.source);
    let mut moved = w.clone();
    moved.scene.bodies[0].position[0] = 1.;
    assert_ne!(signature(&moved, &p).unwrap(), a.field.source);
    let mut dusk = w.clone();
    dusk.lighting.environment.sun.as_mut().unwrap()[6] = 1.;
    assert_ne!(signature(&dusk, &p).unwrap(), a.field.source);
}

#[test]
fn the_grid_is_local_and_rejects_empty_embedded_or_moving_sources() {
    let world = scene("10.body dynamic\n10.shape box 2 2 2\n10.position 1 0 0\n");
    assert!(bake(&world, plan(), 1).is_err());
    let p = Plan {
        include: vec![[1, 1]],
        ..plan()
    };
    let f = bake(&world, p.clone(), 2).unwrap();
    assert_eq!(
        f.field.cubes,
        bake(&scene(""), p.clone(), 1).unwrap().field.cubes
    );
    for jobs in [0, 33] {
        assert!(bake(&world, p.clone(), jobs).is_err())
    }
    let embedded = Plan {
        min: [-1., -0.15, -1.],
        max: [1., -0.05, 1.],
        ..p.clone()
    };
    assert!(bake(&world, embedded, 4).is_err());
    let empty = Plan {
        include: vec![[1, 1], [9, 9]],
        ..p
    };
    assert!(signature(&world, &empty).is_err());
}

#[test]
fn a_visible_point_lamp_changes_the_bounce_but_direct_light_is_never_baked() {
    let mut w =
        scene("2.body static\n2.shape ball .02\n2.position 0 1.8 0\n2.light 1 1 1 15000 8\n");
    w.lighting.environment.sun.as_mut().unwrap()[6] = 0.;
    let bright = bake(&w, plan(), 1).unwrap();
    let cube = bright.field.cubes[0];
    assert!(cube[3][0] > 10.);
    assert_eq!(cube[3][2], 0.);
    assert_eq!(cube[2], [0.; 3]);
    w.lighting.bodies.get_mut(&2).unwrap().light = None;
    assert_eq!(bake(&w, plan(), 1).unwrap().field.cubes[0], [[0.; 3]; 6]);
}

#[test]
fn equal_planes_parallel_rays_and_seams_pick_the_closest_surface() {
    let mut faces = Vec::new();
    for k in 0..300u32 {
        let d = -(1. + (k / 2) as f32);
        for (i, p) in [
            [[-1., -1., d], [1., -1., d], [1., 1., d]],
            [[-1., -1., d], [1., 1., d], [-1., 1., d]],
        ]
        .iter()
        .enumerate()
        {
            faces.push(
                Face::new(
                    p.map(Vec3::from_array),
                    [Vec2::ZERO, Vec2::X, Vec2::ONE],
                    k,
                    2 * k + i as u32,
                )
                .unwrap(),
            );
        }
    }
    let tree = Tree::new(faces);
    let hit = tree.first(Vec3::ZERO, Vec3::NEG_Z).unwrap();
    assert_eq!(hit.face.material, 0);
    assert_eq!(hit.distance, 1.);
    assert_eq!(hit.face.coord(hit.uv), Vec2::splat(0.5));
    assert!(tree.first(Vec3::ZERO, Vec3::Y).is_none());
    assert!(!tree.blocked(Vec3::ZERO, Vec3::NEG_Z, 0.99, u32::MAX));
    assert!(tree.blocked(Vec3::ZERO, Vec3::NEG_Z, 1.01, 0));
    assert!(tree.first(Vec3::new(1.01, 0., 0.), Vec3::NEG_Z).is_none());
}

#[test]
fn a_wide_cone_and_an_isotropic_source_agree_at_equal_peak_candela() {
    // At 3 m above a floor and 5 m range the furthest lit point lies
    // 53.14 degrees from the axis, within the full-strength region.
    let paint = |s: &str| {
        let mut w = scene(s);
        w.lighting.environment.sun.as_mut().unwrap()[6] = 0.;
        bake(&w, plan(), 1).unwrap().field.cubes[0]
    };
    let cone = paint("2.spot 1 1 1 10000 5 60 70 .01\n2.position 0 3 0\n2.target 0 0 0\n");
    let point = paint(&format!(
        "2.body static\n2.shape ball .01\n2.position 0 3 0\n2.light 1 1 1 {} 5\n",
        10000. * 4. * PI
    ));
    assert!(point[3][0] > 50.);
    for (a, b) in cone.iter().flatten().zip(point.iter().flatten()) {
        assert!((a - b).abs() < 0.01, "{cone:?} vs {point:?}");
    }
}

#[test]
fn the_spot_only_bounces_from_visible_faces_in_its_cone() {
    let source = "2.spot 1 0 0 120000 8 15 30 .1 shadow .05\n2.position 0 3 0\n2.target 0 0 0\n";
    let aim = |s: &str| {
        let mut w = scene(s);
        w.lighting.environment.sun.as_mut().unwrap()[6] = 0.;
        w
    };
    let floor = aim(source);
    let lamp = bake(&floor, plan(), 1).unwrap();
    let c = lamp.field.cubes[0];
    println!("aimed down {c:?}");
    assert!(c[3][0] > 28. && c[3][1] == 0. && c[3][2] == 0.);
    assert_eq!(c[2], [0.; 3]);
    assert_eq!(lamp.lights, 1);
    let away = aim(&source.replace("target 0 0 0", "target 0 7 0"));
    let up = bake(&away, plan(), 3).unwrap();
    assert_eq!(up.field.cubes[0], [[0.; 3]; 6]);
    assert_ne!(lamp.field.source, up.field.source);
    let cutoff = Plan {
        include: vec![[1, 1]],
        ..plan()
    };
    assert_eq!(
        signature(&floor, &cutoff).unwrap(),
        signature(&away, &cutoff).unwrap()
    );
    assert_eq!(
        bake(&floor, cutoff, 1).unwrap().field.cubes[0],
        [[0.; 3]; 6]
    );
    let cover = aim(&format!(
        "{source}3.body static\n3.shape box 6 .1 6\n3.position 0 2 0\n"
    ));
    let occluded = bake(&cover, plan(), 2).unwrap();
    assert_eq!(occluded.field.cubes[0], [[0.; 3]; 6]);
    let cone = aim(&source.replace("15 30", "2 4"));
    let narrow = bake(&cone, plan(), 1).unwrap();
    assert!(narrow.field.cubes[0][3][0] < c[3][0] * 0.22);
    assert_eq!(signature(&cone, &plan()).unwrap(), narrow.field.source);
    assert_ne!(lamp.field.source, narrow.field.source);
}

#[test]
fn painted_sunlit_floor_tints_the_bounce_in_linear_light() {
    // Put the painted triangles after another object so their face serials
    // are nonzero even before the acceleration tree reorders them.
    let mut w = scene("2.body static\n2.shape box 1 1 1\n2.position 0 0 0\n2.colour 1 1 1\n");
    let mut floor = crate::survey::primitive_model(kernel::Shape::Box([1900., 0.2, 1900.]));
    for p in &mut floor.positions {
        p[1] += 0.4;
    }
    floor.colours = vec![[0.25, 0., 0.5]; floor.positions.len()];
    w.models.insert(2, floor.into());
    let mut p = plan();
    p.min[1] = 0.7;
    let lit = bake(&w, p, 2).unwrap();
    let [red, green, blue] = lit.field.cubes[0][3];
    assert!(blue > 10.);
    assert_eq!(green, 0.);
    assert_eq!(red * 2., blue);
}
