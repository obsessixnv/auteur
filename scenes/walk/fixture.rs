//! The walking test reuses the standing rig, including all six hinges,
//! the director's grip, both sole anchors and their tolerances. Walking
//! adds a clearance trajectory for each sole in place of standing still.
use std::{fs, path::Path};
use store::{IntentKind, World};

pub const STEPS: u64 = 5;
pub const REST: u64 = 12;
pub const TRANSFER: u64 = 54;
pub const RISE: u64 = 36;
pub const SWING: u64 = 48;
pub const PERIOD: u64 = 2 * (REST + TRANSFER + RISE) + SWING;
pub const ROLL: f64 = 0.16;
pub const TRANSFER_ANGLE: f64 = 0.055;

pub fn build(standing: &World, out: &Path) -> World {
    let source = store::to_text(standing);
    let mut walk = store::parse_files(&source, include_str!("walk.director")).unwrap();
    // Exactly the same floor, gravity, substeps, grip and body geometry.
    assert_eq!(walk.scene, standing.scene);
    assert_eq!(walk.joint_tolerance, standing.joint_tolerance);
    assert_eq!(walk.intents.len(), 4);
    for intent in &walk.intents {
        assert!(standing.intents.contains(intent));
    }
    assert_eq!(
        walk.intents
            .iter()
            .filter(|i| i.kind == IntentKind::Plant)
            .count(),
        2
    );
    let hip = walk.scene.joints.iter().find(|j| j.id == 20).unwrap();
    let kernel::SceneJointKind::Revolute { limits, .. } = hip.kind else {
        panic!("hip")
    };
    let leg = walk
        .scene
        .bodies
        .iter()
        .find(|b| b.id == hip.body2)
        .unwrap();
    let pelvis = leg.position[1] + hip.anchor2[1];
    let params = &mut walk.scene.values;
    for (name, value) in [
        ("hip", f64::from(hip.anchor1[0].abs())),
        ("pitch", f64::from(limits[1]) * 0.9),
        ("roll", ROLL),
        ("transfer_angle", TRANSFER_ANGLE),
        ("rest", REST as f64),
        ("transfer", TRANSFER as f64),
        ("rise", RISE as f64),
        ("swing", SWING as f64),
        ("steps", STEPS as f64),
        ("landed", 0.0),
    ] {
        params.insert(name.into(), value);
    }
    for id in [10, 11, 12, 13, 14] {
        let [x, y, z] = walk
            .scene
            .bodies
            .iter()
            .find(|b| b.id == id)
            .unwrap()
            .position;
        for (axis, v) in [("x", x), ("y", y - pelvis), ("z", z)] {
            params.insert(format!("{axis}_{id}"), f64::from(v));
        }
    }
    walk.scene.views.push(kernel::View {
        id: 51,
        position: [-0.28, 0.008, 1.90],
        target: [0., 0.12, 0.11],
        fov: 15.,
    });
    fs::create_dir_all(out).unwrap();
    let file = out.join("walk.world");
    fs::write(&file, store::to_text(&walk)).unwrap();
    fs::write(store::director_path(&file), store::director_text(&walk)).unwrap();
    let loaded = store::load(&file).unwrap();
    assert_eq!(walk, loaded);
    loaded
}
