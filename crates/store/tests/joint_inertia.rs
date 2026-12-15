use kernel::{Edit, JointInertia, Scene, Snapshot};
use store::{changes, edits, parse, to_text};

#[test]
fn axial_is_opt_in_and_survives_round_trip_and_diff() {
    let parse_mode = |line: &str| parse(&format!("world.substeps 12\n{line}world.complete\n"));
    let old = parse_mode("").unwrap();
    assert_eq!(parse_mode("world.joint_inertia standard\n").unwrap(), old);
    assert!(!to_text(&old).contains("joint_inertia"));
    let line = "joint_inertia axial";
    let next = parse_mode(&format!("world.{line}\n")).unwrap();
    assert_eq!(parse(&to_text(&next)).unwrap(), next);
    assert_eq!(next.scene, Scene::parse(&next.scene.to_text()).unwrap());
    assert_eq!(next.scene.joint_inertia, JointInertia::Axial);
    assert_eq!(
        changes(&old, &next)[0].to_string(),
        format!("+ world.{line}")
    );
    for (a, b) in [(&old, &next), (&next, &old)] {
        let edit = Edit::JointInertia(b.scene.joint_inertia);
        assert_eq!(Edit::parse(&edit.to_text(), 1).unwrap(), edit);
        assert_eq!(edits(&a.scene, &b.scene), [edit]);
    }
    for bad in ["", "other", "axial standard", "axial\njoint_inertia axial"] {
        let text = format!("joint_inertia {bad}\n");
        assert!(Scene::parse(&text).is_err());
        assert!(Snapshot::parse(&format!("eng-snapshot 1\nepoch 0\ntick 0\n{text}")).is_err());
        assert!(parse_mode(&text.replace("joint_inertia", "world.joint_inertia")).is_err());
    }
}
