//! Measurement, not a pass test: how long the judges' numbers are off after a
//! cold fork or an edit. The settle window in `judges::SETTLE_TICKS` was
//! chosen from this (docs/decisions/0002). Run with
//! `cargo test -p judges --test settle -- --ignored --nocapture`.

use judges::measure;
use kernel::{Input, Kernel};
use store::World;

fn load(name: &str, change: Option<(&str, &str)>) -> World {
    let read = |end: &str| std::fs::read_to_string(format!("../../scenes/{name}.{end}")).unwrap();
    let mut text = read("world");
    if let Some((old, new)) = change {
        assert!(text.contains(old));
        text = text.replace(old, new);
    }
    store::parse_files(&text, &read("director")).unwrap()
}

/// The judges' numbers of this tick, and the fastest body from positions.
fn numbers(k: &mut Kernel, world: &World, before: &[kernel::BodyState]) -> (Vec<f32>, f32) {
    let values = measure(k, world)
        .iter()
        .map(|m| m.value.unwrap_or(0.0))
        .collect();
    let speed = (k.bodies().iter().zip(before))
        .map(|(a, b)| {
            let d: f32 = (0..3)
                .map(|i| (a.position[i] - b.position[i]).powi(2))
                .sum();
            d.sqrt() * 60.0
        })
        .fold(0.0, f32::max);
    (values, speed)
}

/// Runs `k` for `ticks` and gives, per tick, the judges' numbers and the speed.
fn run(k: &mut Kernel, world: &World, ticks: u64) -> Vec<(Vec<f32>, f32)> {
    (0..ticks)
        .map(|_| {
            let before = k.bodies();
            k.step(Input::default());
            numbers(k, world, &before)
        })
        .collect()
}

/// The last tick (1-based, after the disturbance) at which a judge's number is
/// further from the undisturbed run than `fraction` of its tolerance, and the
/// largest such difference as a fraction of the tolerance.
fn settle(
    world: &World,
    k: &mut Kernel,
    reference: &[(Vec<f32>, f32)],
    disturbed: &[(Vec<f32>, f32)],
    fraction: f32,
) -> (usize, f32, usize, f32) {
    let tolerances: Vec<f32> = measure(k, world).iter().map(|m| m.tolerance).collect();
    let (mut last, mut worst) = (0, 0.0f32);
    let (mut last_speed, mut worst_speed) = (0, 0.0f32);
    for (t, (r, d)) in reference.iter().zip(disturbed).enumerate() {
        for ((a, b), tol) in r.0.iter().zip(&d.0).zip(&tolerances) {
            let off = (a - b).abs() / tol;
            worst = worst.max(off);
            if off > fraction {
                last = t + 1;
            }
        }
        let extra = d.1 - r.1;
        worst_speed = worst_speed.max(extra);
        if extra > 0.005 {
            last_speed = t + 1;
        }
    }
    (last, worst, last_speed, worst_speed)
}

#[test]
#[ignore]
fn settle_window() {
    const AFTER: u64 = 240;
    println!("cold fork of a world at rest or moving; numbers against the same world not forked");
    println!(
        "world            fork at  last tick >10% tol  worst/tol  last tick +5 mm/s  worst extra speed"
    );
    let fixed_handle = Some(("22.anchor2 0 0.3 0", "22.anchor2 0 0.03 0"));
    let fixed_reach = Some(("20.limits -2 0.1", "20.limits -2 0.5"));
    for (name, change) in [
        ("m4_handle", None),
        ("m4_handle", fixed_handle),
        ("m4_reach", None),
        ("m4_reach", fixed_reach),
    ] {
        let world = load(name, change);
        for at in [1u64, 5, 20, 60, 120, 300, 600] {
            let mut k = Kernel::new(&world.scene);
            for _ in 0..at {
                k.step(Input::default());
            }
            let mut fork = k.cold_fork();
            let reference = run(&mut k, &world, AFTER);
            let forked = run(&mut fork, &world, AFTER);
            let (last, worst, last_speed, worst_speed) =
                settle(&world, &mut k, &reference, &forked, 0.1);
            let label = format!("{name}{}", if change.is_some() { " fixed" } else { "" });
            println!(
                "{label:16} {at:7}  {last:18}  {worst:9.3}  {last_speed:17}  {worst_speed:.4} m/s"
            );
        }
    }

    // A stack of 10 boxes at rest, where a cold build is known to jolt
    // (decision 0002), with an intent of each kind between neighbours.
    let mut text = String::from(
        "world.gravity 0 -9.81 0\n1.body static\n1.shape box 60 1 60\n1.position 0 -0.5 0\n",
    );
    let mut director = String::new();
    for i in 0..10 {
        text += &format!(
            "{0}.body dynamic\n{0}.shape box 1 1 1\n{0}.position 0 {1} 0\n",
            10 + i,
            0.5 + i as f32
        );
    }
    text += "world.complete\n";
    for i in 0..9 {
        let (a, b) = (11 + i, 10 + i);
        director += &format!(
            "{0}.intent hold {a} {b}\n{0}.anchor1 0 -0.5 0\n{0}.anchor2 0 0.5 0\n",
            100 + i
        );
        director += &format!("{0}.intent touch {a} {b}\n", 200 + i);
        director += &format!("{0}.intent plant {a} {b}\n{0}.anchor1 0 -0.5 0\n", 300 + i);
        director += &format!(
            "{}.tolerance 0.02\n{}.tolerance 0.01\n{}.tolerance 0.05\n",
            100 + i,
            200 + i,
            300 + i
        );
    }
    let stack = store::parse_files(&text, &director).unwrap();
    let chaos = World::of(kernel::Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap());
    for (label, world, ats) in [
        ("stack of 10", &stack, [120u64, 300, 600, 1200]),
        ("m1 chaos", &chaos, [60, 150, 300, 600]),
    ] {
        for at in ats {
            let mut k = Kernel::new(&world.scene);
            for _ in 0..at {
                k.step(Input::default());
            }
            let mut fork = k.cold_fork();
            let reference = run(&mut k, world, AFTER);
            let forked = run(&mut fork, world, AFTER);
            let (last, worst, last_speed, worst_speed) =
                settle(world, &mut k, &reference, &forked, 0.1);
            let own_fail = forked
                .iter()
                .rposition(|r| {
                    let tolerances: Vec<f32> =
                        measure(&mut k, world).iter().map(|m| m.tolerance).collect();
                    r.0.iter().zip(&tolerances).any(|(v, t)| v > t)
                })
                .map_or(0, |t| t + 1);
            let ref_fail = reference
                .iter()
                .filter(|r| r.0.iter().any(|v| *v > 0.01))
                .count();
            println!(
                "{label:16} {at:7}  {last:18}  {worst:9.3}  {last_speed:17}  {worst_speed:.4} m/s   last tick a judge is over tolerance in the fork: {own_fail} (ticks with a number over 0.01 in the unforked run: {ref_fail})"
            );
        }
    }

    println!(
        "\nan edit to a world at rest; numbers against a world that had the value from tick 0, at the same age"
    );
    println!(
        "edit                          at   ticks until every judge passes and stays  worst/tol in ticks 1..  peak speed"
    );
    for (name, old, new) in [
        ("m4_handle", "22.anchor2 0 0.3 0", "22.anchor2 0 0.03 0"),
        ("m4_reach", "20.limits -2 0.1", "20.limits -2 0.5"),
        (
            "m4_reach",
            "5.position 0.3 1.5 0.6",
            "5.position 0.3 1.72 0.6",
        ),
    ] {
        for at in [120u64, 300, 600] {
            let (before, after) = (load(name, None), load(name, Some((old, new))));
            let mut k = Kernel::new(&before.scene);
            for _ in 0..at {
                k.step(Input::default());
            }
            k.apply(&store::edits(&before.scene, &after.scene)).unwrap();
            let run = run(&mut k, &after, 600);
            let tolerances: Vec<f32> = measure(&mut k, &after)
                .iter()
                .map(|m| m.tolerance)
                .collect();
            let over = |r: &(Vec<f32>, f32)| r.0.iter().zip(&tolerances).any(|(v, t)| v > t);
            let last_fail = run.iter().rposition(over).map_or(0, |t| t + 1);
            let peak = run.iter().map(|r| r.1).fold(0.0, f32::max);
            let peak_at = run.iter().position(|r| r.1 == peak).unwrap() + 1;
            let last_moving = run.iter().rposition(|r| r.1 > 0.05).map_or(0, |t| t + 1);
            println!(
                "{name} {new:24} {at:4}  last fail at tick {last_fail:3}  peak {peak:.3} m/s at tick {peak_at}, last tick over 0.05 m/s {last_moving}"
            );
        }
    }
}
