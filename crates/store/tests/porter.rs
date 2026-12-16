//! Exercise the path from an artist file to the actual colliders and
//! joint anchors, including the director's protection during live reloads.
use kernel::{Kernel, Shape};
use std::{
    fs,
    path::{Path, PathBuf},
};
use store::{Store, World, load, parse_in, to_text};

const DIR: &str = "../../scenes/body/porter";
const SOURCE: &str = include_str!("../../../scenes/body/porter/game.world");
const RECIPE: &str = include_str!("../../../scenes/body/porter/mara.recipe");

fn asset_fixture(name: &str) -> PathBuf {
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("porter-{name}"));
    fs::create_dir_all(&dir).unwrap();
    for file in [
        "mara.gltf",
        "mara.recipe",
        "mara.png",
        "mara-relief.png",
        "mara-finish.png",
        "game.world",
    ] {
        fs::copy(Path::new(DIR).join(file), dir.join(file)).unwrap();
    }
    fs::write(dir.join("game.director"), "").unwrap();
    dir
}

fn scale(dir: &Path, s: f32) {
    fs::write(
        dir.join("mara.recipe"),
        RECIPE.replace("scale 1\n", &format!("scale {s}\n")),
    )
    .unwrap();
}

fn round_trip(dir: &Path, w: &World) {
    let text = to_text(w);
    assert_eq!(text.matches(".shape bone\n").count(), 13);
    assert!(!text.contains(".anchor1 ") && !text.contains(".anchor2 "));
    assert_eq!(text.matches(".skin mara.gltf ").count(), 1);
    let restored = parse_in(dir, &text, &store::director_text(w)).unwrap();
    assert_eq!(restored.scene, w.scene);
    assert!(restored == *w, "world changed after saving");
}

#[test]
fn the_import_recovers_the_actual_steerable_body() {
    let source = Path::new(DIR);
    let w = load(&source.join("game.world")).unwrap();
    let control = load(Path::new("../../scenes/body/helm/game.world")).unwrap();
    assert_eq!(w.scene.bodies, control.scene.bodies);
    assert_eq!(w.scene.joints, control.scene.joints);
    assert_eq!(w.rigs[&10].mesh.revision, control.rigs[&10].mesh.revision);
    assert_eq!(w.scene.values, control.scene.values);
    assert_eq!(w.fixed, control.fixed);
    assert!(!to_text(&w).contains("12.position "));
    round_trip(source, &w);
    let empty = World::of(w.scene.clone());
    let mut a = Kernel::new(&w.scene);
    let mut b = Kernel::new(&empty.scene);
    for _ in 0..=60 {
        assert_eq!(a.state_hash(), b.state_hash());
        a.step(Default::default());
        b.step(Default::default());
    }
}

fn dimensions(shape: Shape) -> [f32; 3] {
    match shape {
        Shape::Box(d) => d,
        Shape::Capsule { radius, length } => [radius, length, radius],
        Shape::Ball(r) => [r; 3],
    }
}

fn close(a: [f32; 3], b: [f32; 3]) {
    for (x, y) in a.into_iter().zip(b) {
        assert!((x - y).abs() < 0.000003, "{a:?} differs from {b:?}");
    }
}

#[test]
fn pelvis_yaw_turns_a_fitted_skeleton_about_its_root() {
    let dir = asset_fixture("heading");
    for (i, (y, w)) in [(1., 0.), (0.6, 0.8), (-0.8, 0.6), (-1., 0.)]
        .into_iter()
        .enumerate()
    {
        scale(&dir, 0.87 + i as f32 * 0.08);
        let positioned = if i % 2 == 0 {
            SOURCE.to_owned()
        } else {
            format!("12.position 4 1.23 -7\n{SOURCE}")
        };
        let rest = parse_in(&dir, &positioned, "").unwrap();
        let source = format!("12.rotation 0 {y} 0 {w}\n{positioned}");
        let turned = parse_in(&dir, &source, "").unwrap();
        round_trip(&dir, &turned);
        assert_eq!(to_text(&turned).matches(".rotation ").count(), 1);
        assert_eq!(turned.skins, rest.skins);
        assert_eq!(turned.scene.joints, rest.scene.joints);
        let root = rest
            .scene
            .bodies
            .iter()
            .find(|b| b.id == 12)
            .unwrap()
            .position;
        let (cos, sin) = (w * w - y * y, 2. * w * y);
        for (now, before) in turned.scene.bodies.iter().zip(&rest.scene.bodies) {
            if !turned.skins[&10].parts.contains(&now.id) {
                assert_eq!(now, before);
                continue;
            }
            assert_eq!(now.rotation, [0., y, 0., w]);
            let [x, h, z] = before.position;
            let (dx, dz) = (x - root[0], z - root[2]);
            close(
                now.position,
                [
                    root[0] + cos * dx + sin * dz,
                    h,
                    root[2] + cos * dz - sin * dx,
                ],
            );
        }
        let mut a = Kernel::new(&turned.scene);
        let mut b = Kernel::new(&parse_in(&dir, &to_text(&turned), "").unwrap().scene);
        for _ in 0..30 {
            a.step(Default::default());
            b.step(Default::default());
            assert_eq!(a.state_hash(), b.state_hash());
        }
    }
}

#[test]
fn only_the_pelvis_may_author_a_whole_figure_yaw() {
    let dir = Path::new(DIR);
    for extra in [
        "12.rotation 1 0 0 0",
        "12.rotation 0 0 1 0",
        "12.rotation 0 2 0 0",
        "12.rotation 0 NaN 0 1",
        "12.rotation 0 1 0",
        "12.rotation 0 1 0 0 at 1 2 3",
        "20.rotation 0 1 0 0",
        "12.rotation 0 1 0 0\n11.rotation 0 0 0 1",
    ] {
        assert!(
            parse_in(dir, &format!("{extra}\n{SOURCE}"), "").is_err(),
            "{extra}"
        );
    }
    let explicit = parse_in(
        dir,
        &format!("12.rotation 0 0 0 1\n10.rotation 0 0 0 1\n{SOURCE}"),
        "",
    )
    .unwrap();
    assert_eq!(explicit.scene, parse_in(dir, SOURCE, "").unwrap().scene);
}

#[test]
fn twenty_sizes_and_placements_reach_every_shape_and_joint() {
    let dir = asset_fixture("sized");
    let base = load(Path::new("../../scenes/body/helm/game.world")).unwrap();
    let mut rng = 0x5c71_d68au32;
    let mut next = || {
        rng = rng.wrapping_mul(1664525).wrapping_add(1013904223);
        (rng >> 16) as f32 / 65536.
    };
    let mut heights = std::collections::BTreeSet::new();
    for id in 0..20 {
        let s = 0.82 + (id as f32 + next()) * 0.018;
        let x = (next() - 0.5) * 8.;
        let z = (next() - 0.5) * 8.;
        scale(&dir, s);
        let text = SOURCE.replace(
            "12.shape bone",
            &format!("12.shape bone\n12.position {x} {} {z}", 0.985 * s),
        );
        let c = parse_in(&dir, &text, "").unwrap();
        round_trip(&dir, &c);
        let parts = c.skins[&10].parts;
        for (now, orig) in c.scene.bodies.iter().zip(&base.scene.bodies) {
            assert_eq!(now.id, orig.id);
            if !parts.contains(&now.id) {
                assert_eq!(now, orig);
                continue;
            }
            close(dimensions(now.shape), dimensions(orig.shape).map(|v| s * v));
            let [u, v, w] = orig.position;
            close(now.position, [x + u * s, v * s, z + w * s]);
            assert_eq!(now.mass, orig.mass);
            if now.id == 20 {
                assert!(heights.insert(dimensions(now.shape)[1].to_bits()));
            }
        }
        let centre = |id| c.scene.bodies.iter().find(|b| b.id == id).unwrap().position;
        for (now, orig) in c.scene.joints.iter().zip(&base.scene.joints) {
            close(now.anchor1, orig.anchor1.map(|v| s * v));
            close(now.anchor2, orig.anchor2.map(|v| s * v));
            assert_eq!(now.motor, orig.motor);
            assert_eq!(now.ball_motor, orig.ball_motor);
            let a = centre(now.body1);
            let b = centre(now.body2);
            close(
                std::array::from_fn(|i| a[i] + now.anchor1[i]),
                std::array::from_fn(|i| b[i] + now.anchor2[i]),
            );
        }
    }
    println!(
        "20 sizes and placements, 260 colliders and 240 pairs of anchors, exact text round trips"
    );
}

#[test]
fn same_name_asset_edits_obey_shape_anchor_position_and_skin_locks() {
    let dir = asset_fixture("locks");
    let file = dir.join("game.world");
    let mut count = 0;
    for key in [
        "10.skin",
        "20.shape",
        "24.position",
        "40.anchor2",
        "52.anchor1",
        "33",
        "54",
    ] {
        fs::write(dir.join("game.director"), format!("80.fixed {key}\n")).unwrap();
        scale(&dir, 1.);
        let mut store = Store::open(&file).unwrap();
        let approved = store.world().clone();
        let mut k = Kernel::new(&approved.scene);
        k.step(Default::default());
        let hash = k.state_hash();
        for s in [1.01, 0.98, 1.12] {
            scale(&dir, s);
            let err = store.sync(&mut k).unwrap_err().to_string();
            assert!(err.contains("fixed by 80") && err.contains(key), "{err}");
            assert_eq!(hash, k.state_hash());
            assert!(store.world() == &approved);
            count += 1;
        }
    }
    assert_eq!(count, 21);
    println!("21/21 indirect fixed edits refused without touching the live world");
}

#[test]
fn geometry_changes_but_recipe_metadata_cannot_move_a_body() {
    let dir = asset_fixture("unlocked");
    let mut store = Store::open(&dir.join("game.world")).unwrap();
    let mut k = Kernel::new(&store.world().scene);
    let mut before = k.state_hash();
    for i in 1..=20 {
        fs::write(
            dir.join("mara.recipe"),
            RECIPE.replace("seed 51015", &format!("seed {}", 50000 + i)),
        )
        .unwrap();
        let changed = store.sync(&mut k).unwrap();
        assert_eq!(changed.len(), 1);
        assert_eq!(changed[0].key, "10.skin");
        assert_eq!(k.state_hash(), before);
        k.step(Default::default());
        before = k.state_hash();
    }
    scale(&dir, 1.1);
    let changes = store.sync(&mut k).unwrap();
    for key in [
        "10.skin",
        "11.shape",
        "24.position",
        "54.anchor1",
        "54.anchor2",
    ] {
        assert!(changes.iter().any(|c| c.key == key), "{key}");
    }
    assert_ne!(before, k.state_hash());
    let actual = k.world();
    for b in &actual.bodies {
        let planned = store
            .world()
            .scene
            .bodies
            .iter()
            .find(|t| t.id == b.id)
            .unwrap();
        assert_eq!(b.shape, planned.shape);
    }
    let valid = store.world().clone();
    let hash = k.state_hash();
    for i in 0..20 {
        fs::write(dir.join("mara.gltf"), "{".repeat(i + 1)).unwrap();
        assert!(store.sync(&mut k).is_err());
        assert_eq!(hash, k.state_hash());
        assert!(store.world() == &valid);
    }
    println!(
        "20 metadata updates without physics changes, 1 refit and 20/20 broken reloads contained"
    );
}

#[test]
fn no_second_instruction_can_override_fitted_values() {
    let dir = asset_fixture("inject");
    let file = dir.join("game.world");
    let mut store = Store::open(&file).unwrap();
    let approved = store.world().clone();
    let mut k = Kernel::new(&approved.scene);
    k.step(Default::default());
    let hash = k.state_hash();
    let mut seed = 0xa59fd64eu32;
    for _ in 0..20 {
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        let id = approved.skins[&10].parts[seed as usize % 13];
        let anchor = 1 + (seed >> 31);
        let height = seed % 200 + 1;
        for text in [
            SOURCE.replace(
                &format!("{id}.shape bone"),
                &format!("{id}.shape bone\n{id}.velocity 0 0 0 at 0 {height} 0"),
            ),
            SOURCE.replace(
                "40.axis 0 0 1",
                &format!("40.axis 0 0 1 anchor{anchor} 0 {height} 0"),
            ),
            SOURCE.replace(
                "50.swing -2.28 2.28",
                &format!("50.swing -2.28 2.28 anchor{anchor} {height} 0 0"),
            ),
        ] {
            fs::write(&file, text).unwrap();
            let err = store.sync(&mut k).unwrap_err().to_string();
            assert!(err.contains("one field per line"), "{err}");
            assert!(store.world() == &approved);
            assert_eq!(k.state_hash(), hash);
        }
    }
    println!("60/60 second instructions refused before changing the live rig");
}

#[test]
fn pinning_the_current_pelvis_survives_reload_and_resize() {
    let dir = asset_fixture("pin");
    let file = dir.join("game.world");
    let mut store = Store::open(&file).unwrap();
    let mut k = Kernel::new(&store.world().scene);
    let hash = k.state_hash();
    let pinned = SOURCE.replace("12.shape bone", "12.shape bone\n12.position 0 0.985 0");
    for i in 0..20 {
        fs::write(&file, &pinned).unwrap();
        let delta = store.sync(&mut k).unwrap();
        assert_eq!(delta.len(), 1);
        assert_eq!(delta[0].key, "12.position");
        assert_eq!(delta[0].old, None);
        assert_eq!(k.state_hash(), hash);
        let text = to_text(store.world());
        assert!(text.contains("12.position 0 0.985 0\n"));
        scale(&dir, 0.9 + i as f32 * 0.011);
        let resized = parse_in(&dir, &text, "").unwrap();
        assert_eq!(
            resized
                .scene
                .bodies
                .iter()
                .find(|b| b.id == 12)
                .unwrap()
                .position[1],
            0.985
        );
        scale(&dir, 1.);
        fs::write(&file, SOURCE).unwrap();
        let delta = store.sync(&mut k).unwrap();
        assert_eq!(delta.len(), 1);
        assert_eq!(delta[0].new, None);
        assert!(!to_text(store.world()).contains("12.position "));
    }
    println!("20/20 pinned resizes, unpin restored the automatic pelvis");
}
