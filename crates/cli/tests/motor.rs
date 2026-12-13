//! Calibration independent of the character or its control law.
use kernel::{Edit, Input, Kernel, Scene, Snapshot};

#[test]
fn push_is_a_force_with_the_expected_impulse_and_releases() {
    for kg in [5, 25, 70] {
        let scene = Scene::parse(&format!(
            "gravity 0 0 0\nbody 1 dynamic box 1 1 1 mass {kg} load 3"
        ))
        .unwrap();
        let mut k = Kernel::new(&scene);
        let mut push = Input::default();
        push.hold(3, "force_x", 100);
        for _ in 0..15 {
            k.step(push.clone());
        }
        let v = k.bodies()[0].linear_velocity[0];
        let momentum = kg as f32 * v;
        for _ in 0..15 {
            k.step(Input::default());
        }
        println!("{kg} kg, 15 ticks at 100 N, momentum {momentum:.5} N s, velocity {v:.5} m/s");
        assert!((momentum - 25.).abs() < 0.001);
        assert!((k.bodies()[0].linear_velocity[0] - v).abs() < 0.0001);
    }
}

const HINGE: &str = "gravity 0 0 0
substeps 24
body 1 dynamic box 0.4 0.4 0.4 mass 6
body 2 dynamic box 0.4 0.4 0.4 mass 6
joint 3 revolute 1 2 axis 1 0 0 limits -1.2 1.2 motor 6 80 4 0 0";

#[test]
fn motor_caps_both_reactions_and_reloads_mid_swing() {
    let scene = Scene::parse(HINGE).unwrap();
    let mut k = Kernel::new(&scene);
    let intent = Edit::Motor(3, 1.1, 0.);
    k.apply(&[intent]).unwrap();
    let mut peak = 0_f32;
    for _ in 0..12 {
        k.step(Input::default());
        let readings = k.motor_torques();
        assert_eq!(readings.len(), 1);
        assert_eq!(readings[0].0, 3);
        peak = peak.max(readings[0].1);
        let b = k.bodies();
        let (a, c) = (b[0].angular_velocity[0], b[1].angular_velocity[0]);
        assert!((a + c).abs() < 0.0001);
        let inertia = 6. * 0.4 * 0.4 / 6.;
        assert!(
            a.abs() * inertia <= 6. * k.tick() as f32 / 60. + 0.0001,
            "{a}"
        );
    }
    let text = k.snapshot().to_text();
    let mut other = Kernel::restore(&Snapshot::parse(&text).unwrap()).unwrap();
    assert_eq!(k.state_hash(), other.state_hash());
    for _ in 0..90 {
        k.step(Input::default());
        other.step(Input::default());
        assert_eq!(k.state_hash(), other.state_hash());
    }
    let b = k.bodies();
    let delta = 4. * b[1].rotation[0].asin();
    println!("equal and opposite, peak {peak:.4}/6 Nm, target 1.1 got {delta:.4} rad");
    assert!((5.5..=6.).contains(&peak));
    assert!((delta - 1.1).abs() < 0.01);
    assert!(k.disturbed_at().is_none());
}

#[test]
fn invalid_limits_or_missing_motors_cannot_move_a_joint() {
    for field in [
        "0 4 1 0 0",
        "-1 4 1 0 0",
        "1 4 -1 0 0",
        "2 1 1 2 0",
        "1 NaN 3 0 0",
    ] {
        assert!(Scene::parse(&HINGE.replace("6 80 4 0 0", field)).is_err());
    }
    let s = Scene::parse(HINGE).unwrap();
    let mut k = Kernel::new(&s);
    let mut bad = script::Rules::load(&[(
        "bad.js".to_string(),
        "rule('bad', w=>{w.motor(3,1);w.motor(3,-2);})".into(),
    )])
    .unwrap();
    let before = k.snapshot();
    assert!(
        bad.run(&mut k, &Input::default())
            .unwrap_err()
            .to_string()
            .contains("joint 3")
    );
    assert_eq!(before, k.snapshot());
    assert!(k.apply(&[Edit::Motor(1, 0., 0.)]).is_err());
    let mut plain = Kernel::new(&Scene::parse(&HINGE.replace(" motor 6 80 4 0 0", "")).unwrap());
    assert!(plain.apply(&[Edit::Motor(3, 0., 0.)]).is_err());
}

#[test]
fn even_one_tick_of_load_after_ten_idle_seconds_takes_effect_immediately() {
    for kg in [5, 22, 70] {
        for substeps in [1, 6, 48] {
            let scene = Scene::parse(&format!(
                "gravity 0 0 0\nsubsteps {substeps}\nbody 1 dynamic box 1 1 1 mass {kg} load 3"
            ))
            .unwrap();
            let mut k = Kernel::new(&scene);
            for _ in 0..600 {
                k.step(Input::default());
            }
            let mut push = Input::default();
            push.hold(3, "force_x", 100);
            let mut last = 0.;
            for t in 1..=15 {
                k.step(push.clone());
                last = k.bodies()[0].linear_velocity[0] * kg as f32;
                assert!(
                    (last - 100. * t as f32 / 60.).abs() < 0.001,
                    "{kg} kg, {substeps} substeps after {t} ticks of the delayed load gave {last} N s"
                );
            }
            k.step(Input::default());
            assert!((last - k.bodies()[0].linear_velocity[0] * kg as f32).abs() < 0.001);
            println!("{kg} kg, {substeps} substeps, after 600 idle ticks {last:.5} N s");
        }
    }
}

#[test]
fn the_angular_impulse_of_every_tick_respects_the_cap() {
    // Includes warm-start impulses, independently of the motor's own
    // force readout. Also switch resolutions under saturated load.
    let mut peak = 0_f32;
    for n in 1..=48 {
        for sign in [-1., 1.] {
            let scene =
                Scene::parse(&HINGE.replace("substeps 24", &format!("substeps {n}"))).unwrap();
            let mut k = Kernel::new(&scene);
            k.apply(&[Edit::Motor(3, sign * 1.1, 0.)]).unwrap();
            let mut previous = [0_f32; 2];
            for t in 0..6 {
                if t == 3 {
                    k.apply(&[Edit::parse(&format!("substeps {}", 49 - n), 1).unwrap()])
                        .unwrap();
                }
                k.step(Input::default());
                for (i, b) in k.bodies().iter().enumerate() {
                    let rate = b.angular_velocity[0];
                    let torque = 0.16 * 60. * (rate - previous[i]).abs();
                    peak = peak.max(torque);
                    assert!(
                        torque <= 6.,
                        "{n} substeps tick {t} body {} torque {torque}",
                        b.id
                    );
                    previous[i] = rate;
                }
            }
        }
    }
    assert!(peak > 5.5);
    println!("peak {peak:.5}/6 Nm measured from momentum at 1..48 substeps, both signs");
}

#[test]
fn the_first_command_after_rest_works_with_either_end_fixed() {
    for fixed in [1, 2] {
        let scene = Scene::parse(&HINGE.replace(
            &format!("body {fixed} dynamic"),
            &format!("body {fixed} static"),
        ))
        .unwrap();
        let mut k = Kernel::new(&scene);
        for _ in 0..600 {
            k.step(Input::default());
        }
        k.apply(&[Edit::Motor(3, 1.1, 0.)]).unwrap();
        k.step(Input::default());
        let bodies = k.bodies();
        let impulse = 0.16 * (bodies[1].angular_velocity[0] - bodies[0].angular_velocity[0]);
        assert!(
            (0.095..=0.1).contains(&impulse),
            "fixed {fixed}, {impulse} N m s"
        );
    }
}
