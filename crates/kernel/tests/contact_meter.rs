use kernel::{Input, Kernel, Scene};

#[test]
fn weight_slide_and_impact_match_the_change_in_momentum() {
    let mut worst = 0_f32;
    for n in [1, 2, 6, 12, 24, 48] {
        for kg in [5, 20] {
            for id in [1, 10] {
                let scene = Scene::parse(&format!(
                    "gravity 0 -9.81 0\nsubsteps {n}
body {id} static box 20 1 20 at 0 -0.5 0
body 5 dynamic box 0.6 0.4 0.3 at 0 0.5 0 vel 1 -0.5 0.35 mass {kg} load 3"
                ))
                .unwrap();
                let mut k = Kernel::with_epoch_ticks(&scene, 37);
                let mut reference = Kernel::with_epoch_ticks(&scene, 37);
                assert!(k.impulse_on(5, id).is_none());
                k.watch_contacts();
                let mut last = [1., -0.5, 0.35];
                let mut hit = false;
                let mut slide = false;
                for t in 1..=90 {
                    // Keep the drop under load even after it would sleep.
                    // Subtract the known horizontal impulse as well as gravity.
                    let mut input = Input::default();
                    input.hold(3, "force_x", 1);
                    k.step(input.clone());
                    reference.step(input);
                    assert_eq!(k.state_hash(), reference.state_hash());
                    let v = k
                        .bodies()
                        .into_iter()
                        .find(|b| b.id == 5)
                        .unwrap()
                        .linear_velocity;
                    let p = k.impulse_on(5, id).unwrap();
                    assert_eq!(p, k.impulse_on(id, 5).unwrap().map(|x| -x));
                    let expected: [f32; 3] = std::array::from_fn(|i| {
                        kg as f32 * (v[i] - last[i] + if i == 1 { 9.81 / 60. } else { 0. })
                            - if i == 0 { 1. / 60. } else { 0. }
                    });
                    for i in 0..3 {
                        let error = (p[i] - expected[i]).abs();
                        worst = worst.max(error);
                        assert!(
                            error < 0.003,
                            "n {n} kg {kg} tick {t}: {p:?} vs {expected:?}"
                        );
                    }
                    hit |= p[1] > 2. * kg as f32;
                    slide |= p[0].abs() > 0.01 && p[2].abs() > 0.01;
                    last = v;
                }
                assert!(hit && slide);
            }
        }
    }
    println!(
        "24 drops, slide and rest, epoch boundaries included, largest momentum residual {worst:.7} N s"
    );
}

#[test]
fn no_solver_means_no_impulse_and_waking_measures_again() {
    // At tick 69 this unforced version of the drop has gone to sleep.
    let scene = Scene::parse(
        "gravity 0 -9.81 0\nsubsteps 1
body 1 static box 20 1 20 at 0 -0.5 0
body 5 dynamic box 0.6 0.4 0.3 at 0 0.5 0 vel 1 -0.5 0.35 mass 5 load 3",
    )
    .unwrap();
    let mut k = Kernel::with_epoch_ticks(&scene, 37);
    k.watch_contacts();
    for _ in 0..69 {
        k.step(Input::default());
    }
    assert!(k.touching().contains(&(1, 5)));
    // Sleep freezes the last solver values, including residual velocity.
    let sleeping = k.bodies();
    assert_eq!(k.impulse_on(5, 1), Some([0.; 3]));
    for _ in 0..3 {
        k.step(Input::default());
        assert_eq!(k.bodies(), sleeping);
        assert_eq!(k.impulse_on(5, 1), Some([0.; 3]));
    }
    let mut input = Input::default();
    input.hold(3, "force_y", -5);
    k.step(input);
    let p = k.impulse_on(5, 1).unwrap()[1];
    let expected =
        5. * (k.bodies()[1].linear_velocity[1] - sleeping[1].linear_velocity[1] + 10.81 / 60.);
    assert!(
        (p - expected).abs() < 0.003 && p > 0.85,
        "{p} vs {expected}"
    );
}

#[test]
fn opting_into_mass_or_load_while_asleep_is_effective_on_the_first_tick() {
    // Drop the floor away and measure free fall. No contact impulse can
    // disguise an extra acceleration on the first step out of sleep.
    for field in ["mass 5", "load 3"] {
        for edit_at_wake in [false, true] {
            let from_start = if edit_at_wake { "" } else { field };
            let scene = Scene::parse(&format!(
                "gravity 0 -9.81 0\nsubsteps 1
body 1 static box 20 1 20 at 0 -0.5 0
body 5 dynamic box 1 1 1 at 0 0.5 0 {from_start}"
            ))
            .unwrap();
            let mut k = Kernel::new(&scene);
            for _ in 0..120 {
                k.step(Input::default());
            }
            let asleep = k.bodies();
            for _ in 0..10 {
                k.step(Input::default());
                assert_eq!(asleep, k.bodies());
            }
            let mut edits = vec![kernel::Edit::Remove(1)];
            if edit_at_wake {
                edits.push(kernel::Edit::parse(&format!("set 5 {field}"), 1).unwrap());
            }
            k.apply(&edits).unwrap();
            k.step(Input::default());
            let dv = k.bodies()[0].linear_velocity[1] - asleep[1].linear_velocity[1];
            println!("{field}, edit at wake {edit_at_wake}, free fall {dv:.7} m/s");
            assert!((dv + 9.81 / 60.).abs() < 1e-6);
            let mut restored = Kernel::restore(&k.snapshot()).unwrap();
            assert_eq!(k.state_hash(), restored.state_hash());
        }
    }
}
