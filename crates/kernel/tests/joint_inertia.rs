use kernel::{Edit, Input, JointInertia, Kernel, Scene, Snapshot};
use std::{fmt::Write as _, fs, path::Path};

const CABLE: &str = "
body 1 static ball .12 at 0 7.8 0
body 2 dynamic capsule .084 1.81 at 0 6.675 0 mass 270
body 3 dynamic capsule .084 1.81 at 0 4.425 0 mass 270
body 4 dynamic capsule .084 1.81 at 0 2.175 0 mass 270
body 5 dynamic ball 1.04 at 0 0 0 mass 3600 vel 12 0 5
joint 6 distance 1 2 anchor1 0 0 0 anchor2 0 1.125 0 limits 0 .002
joint 7 distance 2 3 anchor1 0 -1.125 0 anchor2 0 1.125 0 limits 0 .002
joint 8 distance 3 4 anchor1 0 -1.125 0 anchor2 0 1.125 0 limits 0 .002
joint 9 distance 4 5 anchor1 0 -1.125 0 anchor2 0 1.05 0 limits 0 .002
";

// A passive chain with a 13 m/s sideways launch. Without conditioning,
// a link in the .084 m case reaches over 500 km/s within ten seconds.
#[test]
fn thin_links_swing_without_runaway_energy() {
    let output = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target/scale");
    fs::create_dir_all(&output).unwrap();
    for radius in [".084", ".050", ".015"] {
        let scene = Scene::parse(&CABLE.replace(".084", radius)).unwrap();
        let mut k = Kernel::new(&scene);
        k.apply(&[Edit::JointInertia(JointInertia::Axial)]).unwrap();
        let mut trace = format!("0 {:016x}\n", k.state_hash());
        let mut replay = None;
        let mut travel = 0f32;
        for tick in 1..=600 {
            k.step(Input::default());
            writeln!(trace, "{tick} {:016x}", k.state_hash()).unwrap();
            for b in k.bodies() {
                let speed = b.linear_velocity.iter().map(|x| x * x).sum::<f32>().sqrt();
                assert!(
                    speed < 15.,
                    "radius {radius}, tick {tick}, body {} speed {speed}",
                    b.id
                );
                assert!(
                    b.angular_velocity
                        .iter()
                        .chain(&b.rotation)
                        .chain(&b.position)
                        .all(|x| x.is_finite())
                );
                if b.id == 5 {
                    travel = travel.max(b.position[0].abs());
                    let [x, y, z] = b.position;
                    assert!(
                        x * x + (y - 7.8).powi(2) + z * z < 8. * 8.,
                        "tick {tick}: {b:?}"
                    );
                }
            }
            if tick == 300 {
                let snap = Snapshot::parse(&k.snapshot().to_text()).unwrap();
                replay = Some(Kernel::restore(&snap).unwrap());
            } else if let Some(other) = &mut replay {
                other.step(Input::default());
                assert_eq!(other.state_hash(), k.state_hash());
            }
        }
        assert!(travel > 4., "load did not swing across the pivot");
        fs::write(output.join(format!("axial-{}.txt", &radius[1..])), trace).unwrap();
    }
}

#[test]
fn mixed_constraints_keep_full_inertia_after_a_live_edit() {
    let source = "
body 1 static ball .12 at 0 2 0
body 2 dynamic capsule .05 1.81 at 0 0 0 mass 270 vel 1 0 2
joint 3 distance 1 2 anchor2 0 1 0 limits 0 1
";
    let scene = Scene::parse(source).unwrap();
    for extra in [
        "joint 4 distance 1 2 anchor2 .01 1 0 limits 0 1",
        "joint 4 distance 2 1 anchor1 0 1 .01 limits 0 1",
        "joint 4 revolute 1 2 anchor2 0 2 0 axis 1 0 0 limits -1 1",
    ] {
        let mut a = Kernel::new(&scene);
        let mut b = Kernel::new(&scene);
        b.apply(&[Edit::JointInertia(JointInertia::Axial)]).unwrap();
        for k in [&mut a, &mut b] {
            k.apply(&[Edit::parse(extra, 1).unwrap()]).unwrap();
        }
        for _ in 0..30 {
            a.step(Input::default());
            b.step(Input::default());
            assert_eq!(a.state_hash(), b.state_hash(), "{extra}");
        }
        for k in [&mut a, &mut b] {
            k.apply(&[Edit::Remove(4)]).unwrap();
        }
        let mut changed = false;
        for _ in 0..30 {
            a.step(Input::default());
            b.step(Input::default());
            changed |= a.state_hash() != b.state_hash();
        }
        assert!(
            changed,
            "original eligibility should return after removing {extra}"
        );
    }
}
