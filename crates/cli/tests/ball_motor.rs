//! Measure the couple independently of the motor's own readout.
use kernel::{Edit, Input, Kernel, Scene, Snapshot};

const TWO: &str = "gravity 0 0 0
substeps 48
body 1 dynamic box 0.4 0.4 0.4 mass 6
body 2 dynamic box 0.4 0.4 0.4 mass 6
joint 3 spherical 1 2 swing -1.5 1.5 twist -1.5 1.5 ball_motor 6 80 4 0 0 0 1 0 0 0";

fn length([x, y, z]: [f32; 3]) -> f32 {
    x.hypot(y).hypot(z)
}

#[test]
fn the_diagonal_limit_applies_to_the_whole_couple_even_after_sleep() {
    let mut peak = 0_f32;
    for n in 1..=48 {
        let scene = Scene::parse(&TWO.replace("substeps 48", &format!("substeps {n}"))).unwrap();
        let mut k = Kernel::new(&scene);
        if n == 1 || n == 48 {
            for _ in 0..600 {
                k.step(Input::default());
            }
        }
        let mut last = [[0.; 3]; 2];
        for t in 0..8 {
            if t == 0 || t == 4 {
                let sign = if t == 0 { 1. } else { -1. };
                k.apply(&[Edit::BallMotor(
                    3,
                    [0., 0., 0., 1.],
                    [100. * sign, -50. * sign, 100. * sign],
                )])
                .unwrap();
            }
            k.step(Input::default());
            let readings = k.motor_torques();
            assert!(
                readings.len() == 1 && (5.90..=6.).contains(&readings[0].1),
                "{readings:?}"
            );
            let bodies = k.bodies();
            let [a, b] = [bodies[0].angular_velocity, bodies[1].angular_velocity];
            assert!(length(std::array::from_fn(|i| a[i] + b[i])) < 0.0001);
            for (prev, current) in last.iter_mut().zip([a, b]) {
                // Inertia 6 kg * (0.4 m)^2 / 6 = 0.16 kg m^2.
                let torque = 0.16 * 60. * length(std::array::from_fn(|i| current[i] - prev[i]));
                assert!(
                    (5.90..=6.).contains(&torque),
                    "{n} substeps tick {t} gave {torque}"
                );
                *prev = current;
                peak = peak.max(torque);
            }
        }
    }
    println!("peak resultant from angular momentum {peak:.5}/6 Nm at 1..48 substeps");
}

#[test]
fn a_relative_target_survives_a_restore_and_a_sign_flip() {
    let scene = Scene::parse(TWO).unwrap();
    let mut k = Kernel::new(&scene);
    let goal = [0.2, 0.3, -0.1, 0.86_f32.sqrt()];
    k.apply(&[Edit::BallMotor(3, goal, [0.; 3])]).unwrap();
    for _ in 0..7 {
        k.step(Input::default());
    }
    let saved = k.snapshot().to_text();
    let mut other = Kernel::restore(&Snapshot::parse(&saved).unwrap()).unwrap();
    assert_eq!(k.state_hash(), other.state_hash());
    other
        .apply(&[Edit::BallMotor(3, goal.map(|v| -v), [0.; 3])])
        .unwrap();
    for _ in 0..90 {
        k.step(Input::default());
        other.step(Input::default());
        assert_eq!(k.state_hash(), other.state_hash());
    }
    let b = k.bodies();
    let [x, y, z, w] = b[1].rotation;
    // Identical inertias, opposite rotations. Square body two's rotation.
    let actual = [2. * x * w, 2. * y * w, 2. * z * w, 2. * w * w - 1.];
    println!("servo goal {goal:?}, measured {actual:?}");
    assert!(
        actual
            .into_iter()
            .zip(goal)
            .all(|(a, b)| (a - b).abs() < 0.001)
    );
    assert!(k.disturbed_at().is_none());
}

#[test]
fn a_malformed_goal_does_not_replace_a_drive() {
    let scene = Scene::parse(TWO).unwrap();
    assert_eq!(scene, Scene::parse(&scene.to_text()).unwrap());
    for line in [
        TWO.replace("ball_motor 6", "ball_motor 0"),
        TWO.replace("6 80 4", "6 -1 4"),
        TWO.replace("0 0 0 1 0 0 0", "0 0 0 0 0 0 0"),
        TWO.replace(
            "spherical 1 2 swing -1.5 1.5 twist",
            "revolute 1 2 axis 1 0 0 limits",
        ),
    ] {
        assert!(Scene::parse(&line).is_err(), "{line}");
    }
    let mut k = Kernel::new(&scene);
    let saved = k.snapshot();
    for bad in [
        Edit::BallMotor(3, [0.; 4], [0.; 3]),
        Edit::BallMotor(3, [0., 0., 0., 1.], [f32::NAN; 3]),
        Edit::Motor(3, 0., 0.),
    ] {
        assert!(k.apply(&[bad]).is_err());
        assert_eq!(k.snapshot(), saved);
    }
}

#[test]
fn opposite_encodings_of_a_half_turn_choose_the_same_direction() {
    let scene = Scene::parse(TWO).unwrap();
    for axis in [
        [1., 0., 0., 0.],
        [0., 1., 0., 0.],
        [0., 0., 1., 0.],
        [-0.6, 0.8, 0., 0.],
    ] {
        let mut a = Kernel::new(&scene);
        let mut b = Kernel::new(&scene);
        a.apply(&[Edit::BallMotor(3, axis, [0.; 3])]).unwrap();
        b.apply(&[Edit::BallMotor(3, axis.map(|v| -v), [0.; 3])])
            .unwrap();
        for tick in 1..=41 {
            a.step(Input::default());
            b.step(Input::default());
            assert_eq!(a.state_hash(), b.state_hash(), "axis {axis:?} tick {tick}");
        }
    }
}
