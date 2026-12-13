//! A1. Validate the load, reactions, full 30 s run and recovery, not just
//! the final pose. The two signs are separate cold starts.
use judges::Watch;
use kernel::{BodyKind, Edit, InputLog, Kernel};
use std::collections::BTreeMap;
use std::fmt::Write as _;
use std::path::Path;

fn trial(sign: i32, powered: bool, feedback: bool) -> f32 {
    println!("powered {powered}, roll feedback {feedback}, sign {sign}");
    let dir = Path::new("../../scenes/body");
    let mut world = store::load(&dir.join("brace.world")).unwrap();
    let input = InputLog::load(&dir.join("push.log")).unwrap();
    let motor_limits: BTreeMap<_, _> = [
        (40, 78.),
        (41, 15.),
        (50, 140.),
        (51, 125.),
        (52, 95.),
        (53, 45.),
        (54, 32.),
        (60, 140.),
        (61, 125.),
        (62, 95.),
        (63, 45.),
        (64, 32.),
    ]
    .into_iter()
    .collect();
    let scene = &mut world.scene;
    assert_eq!(scene.gravity, [0., -9.81, 0.]);
    assert_eq!(scene.bodies.len(), 14);
    let mut kg = 0.;
    for b in &scene.bodies {
        assert_eq!(b.kind == BodyKind::Static, b.id == 1);
        assert!(b.driven.is_none());
        assert_eq!(b.load, (b.id == 10).then_some(2));
        if b.id != 1 {
            kg += b.mass.unwrap();
        }
    }
    assert!((kg - 70.).abs() < 0.001);
    assert_eq!(scene.joints.len(), 12);
    for j in &mut scene.joints {
        assert!(j.body1 != 1 && j.body2 != 1);
        assert_eq!(j.motor.unwrap().max_torque, motor_limits[&j.id]);
        if !powered {
            j.motor = None
        }
    }
    let rules = script::compile(
        &dir.join("balance"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join(if feedback {
            "balance"
        } else {
            "balance-neutral"
        }),
    )
    .unwrap();
    let mut rules = script::Rules::load(&rules).unwrap();
    let mut k = Kernel::new(scene);
    k.keep_edits();
    let mut trace = format!("0 {:016x}\n", k.state_hash());
    let mut watch = Watch::new();
    let (mut low, mut upright, mut deflection, mut settled, mut speed, mut slide) =
        (2.0_f32, 1_f32, 0_f32, 0_f32, 0_f32, 0_f32);
    let mut soles = [0; 2];
    let mut max = BTreeMap::new();
    let mut newton_ticks = 0;
    let mut peak_time = 0;
    for tick in 0..1800 {
        let mut sample = input.at(tick);
        let force = sample.value(2, "force_x");
        assert_eq!(force, if (600..615).contains(&tick) { 100 } else { 0 });
        newton_ticks += force;
        sample.hold(2, "force_x", sign * force);
        if feedback {
            rules.run(&mut k, &sample).unwrap();
        }
        assert!(k.take_edits().iter().all(|e| matches!(e, Edit::Motor(..))));
        k.step(sample);
        assert_eq!(k.disturbed_at(), None);
        let bodies = k.bodies();
        let body = |id| bodies.iter().find(|b| b.id == id).unwrap();
        let chest = body(10);
        let [x, y, z] = chest.position;
        let [a, _, b, _] = chest.rotation;
        low = low.min(y);
        upright = upright.min(1. - 2. * (a * a + b * b));
        if !powered && y < 0.7 {
            break;
        }
        if !powered {
            continue;
        }
        writeln!(trace, "{} {:016x}", k.tick(), k.state_hash()).unwrap();
        let torques = k.motor_torques();
        assert_eq!(torques.len(), motor_limits.len());
        for (n, v) in torques {
            assert!(
                v.is_finite() && v >= 0. && v <= motor_limits[&n],
                "{n} exceeded its cap at {tick}: {v}"
            );
            let entry = max.entry(n).or_insert(0_f32);
            *entry = entry.max(v);
        }
        let contacts = k.touching();
        for (side, id) in [22, 32].into_iter().enumerate() {
            if contacts.contains(&(1, id)) {
                soles[side] += 1;
            }
            let init = world
                .scene
                .bodies
                .iter()
                .find(|b| b.id == id)
                .unwrap()
                .position;
            let [u, _, v] = body(id).position;
            slide = slide.max((u - init[0]).hypot(v - init[2]));
        }
        if (600..665).contains(&tick) && x * sign as f32 > deflection {
            deflection = x * sign as f32;
            peak_time = tick + 1;
        }
        if tick >= 735 || (120..599).contains(&tick) {
            settled = settled.max(x.hypot(z)).max(2. * a.abs()).max(2. * b.abs());
            for v in chest.linear_velocity {
                speed = speed.max(v.abs());
            }
        }
        if matches!(
            tick,
            1 | 60 | 300 | 599 | 608 | 614 | 625 | 660 | 735 | 1200 | 1799
        ) {
            println!(
                "{}: chest {x:.5} {y:.5} {z:.5}, qx {a:.4} qz {b:.4}",
                tick + 1
            );
        }
        watch.observe(&mut k, &world);
    }
    if !powered {
        println!(
            "unpowered control, lowest chest {low:.4} by tick {}",
            k.tick()
        );
        return low;
    }
    println!(
        "signed load {sign}, {kg} kg, 1800 ticks, lowest {low:.4} m up {upright:.5}, peak {deflection:.5} m at {peak_time}, residual {settled:.5} speed {speed:.5}, sole drift {slide:.5} m floor ticks {soles:?}"
    );
    println!(
        "peak mean torques Nm {max:.2?}, hash {:016x}",
        k.state_hash()
    );
    let readings = watch.verdicts();
    for r in &readings {
        println!("{r}");
    }
    assert_eq!(newton_ticks, 1500);
    assert!(low > 1.17 && upright > 0.90);
    assert!(deflection > 0.003 && peak_time > 600 && max[&40] > 2.);
    assert!(settled < 0.025 && speed < 0.04);
    assert!(slide < 0.03 && soles == [1800, 1800]);
    assert_eq!(readings.len(), 16);
    for r in readings {
        assert!(
            r.pass
                && r.measured
                    == if r.judge == "foot_sliding" {
                        1799
                    } else {
                        1800
                    },
            "{r}"
        );
    }
    // Compare every tick in the same CI job that checks the scale worlds.
    let traces = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target/scale");
    std::fs::create_dir_all(&traces).unwrap();
    let side = if sign > 0 { "right" } else { "left" };
    if feedback {
        std::fs::write(traces.join(format!("brace-{side}.txt")), trace).unwrap();
    }
    low
}

#[test]
fn thirty_seconds_standing_with_a_quarter_second_side_load() {
    trial(1, true, true);
    trial(-1, true, true);
    assert!(trial(1, false, false) < 0.7);
}

#[test]
fn the_neutral_servos_also_recover_without_a_balance_rule() {
    trial(1, true, false);
    trial(-1, true, false);
}
