//! The four first judges, each on a world where the answer is known.

use judges::{Verdict, Watch};
use kernel::{Input, Kernel, Scene};
use store::World;

/// Steps `ticks` times, measuring after each, and returns the verdicts.
fn watch(world: &World, ticks: u64) -> Vec<Verdict> {
    let mut kernel = Kernel::new(&world.scene);
    let mut watch = Watch::new();
    for _ in 0..ticks {
        kernel.step(Input::default());
        watch.observe(&mut kernel, world);
    }
    watch.verdicts()
}

fn verdict(verdicts: &[Verdict], judge: &str, subject: u64) -> Verdict {
    let found = verdicts
        .iter()
        .find(|v| v.judge == judge && v.subject == subject);
    found
        .unwrap_or_else(|| panic!("no verdict of {judge} for {subject}"))
        .clone()
}

// These test strings put the director's lines after the world.
fn fixture(text: &str) -> kernel::Result<World> {
    let split = text
        .lines()
        .find(|line| line.contains(".intent ") || line.starts_with("world.joint_tolerance "))
        .map_or(text.len(), |line| text.find(line).unwrap());
    let (body, director) = text.split_at(split);
    store::parse_files(&format!("{body}world.complete\n"), director)
}

const GROUND: &str = "1.body static\n1.shape box 20 1 20\n1.position 0 -0.5 0\n";

#[test]
fn contact_distance_is_the_distance_between_the_anchor_points() {
    // Two fixed boxes 1 m apart, turned a quarter about y. The anchor of the
    // first, 0.25 along its own x, points along world -z after the turn.
    let text = format!(
        "{GROUND}2.body static\n2.shape box 0.1 0.1 0.1\n2.position 0 1 0\n2.rotation 0 0.70710677 0 0.70710677\n\
         3.body static\n3.shape box 0.1 0.1 0.1\n3.position 1 1 0\n\
         9.intent hold 2 3\n9.anchor1 0.25 0 0\n9.anchor2 0 0.5 0\n9.tolerance 0.02\n"
    );
    let v = verdict(&watch(&fixture(&text).unwrap(), 5), "contact_distance", 9);
    // From (0, 1, -0.25) to (1, 1.5, 0).
    let want = (1.0f32 + 0.25 + 0.0625).sqrt();
    assert!((v.worst.unwrap() - want).abs() < 1e-5, "{v}");
    assert!(!v.pass);
    assert_eq!(
        (v.unit, v.tolerance, v.ticks, v.measured),
        ("m", 0.02, 5, 5)
    );
}

#[test]
fn mesh_gaps_is_the_distance_between_the_surfaces() {
    // A ball of radius 0.5 whose centre is 1.2 above the top of a box.
    let text = format!(
        "world.gravity 0 0 0\n{GROUND}2.body dynamic\n2.shape ball 0.5\n2.position 0 1.2 0\n\
         9.intent touch 2 1\n9.tolerance 0.01\n"
    );
    let v = verdict(&watch(&fixture(&text).unwrap(), 5), "mesh_gaps", 9);
    assert!((v.worst.unwrap() - 0.7).abs() < 1e-5, "{v}");
    assert!(!v.pass);

    // The tolerance is the line: the same gap of 0.7 m passes a tolerance
    // just over it and fails one just under it.
    for (tolerance, pass) in [("0.71", true), ("0.69", false)] {
        let near = text.replace("9.tolerance 0.01", &format!("9.tolerance {tolerance}"));
        let v = verdict(&watch(&fixture(&near).unwrap(), 5), "mesh_gaps", 9);
        assert_eq!(v.pass, pass, "{v}");
    }

    // Resting on the box under gravity, the gap closes.
    let resting = text
        .replace("world.gravity 0 0 0\n", "")
        .replace("0 1.2 0", "0 0.5 0");
    let v = verdict(&watch(&fixture(&resting).unwrap(), 120), "mesh_gaps", 9);
    assert!(v.pass, "{v}");
}

#[test]
fn foot_sliding_is_the_speed_over_the_ground_while_touching() {
    let world = |position: &str, velocity: &str| {
        let text = format!(
            "{GROUND}2.body dynamic\n2.shape box 0.12 0.08 0.28\n2.position {position}\n2.velocity {velocity}\n\
             9.intent plant 2 1\n9.anchor1 0 -0.04 0\n9.tolerance 0.05\n"
        );
        fixture(&text).unwrap()
    };
    // At rest on the ground: measured at every tick, and passes.
    let v = verdict(&watch(&world("0 0.04 0", "0 0 0"), 60), "foot_sliding", 9);
    // Measured from the second tick on: the first has no tick before it.
    assert!(v.pass && v.measured == 59 && v.worst.unwrap() < 0.01, "{v}");

    // Thrown along the ground at 2 m/s: it slides, and the judge says how fast.
    let v = verdict(&watch(&world("0 0.04 0", "2 0 0"), 10), "foot_sliding", 9);
    assert!(!v.pass && (1.5..=2.0).contains(&v.worst.unwrap()), "{v}");

    // In the air, moving: there is nothing to measure. That is no evidence
    // that the foot is planted, so it is a fail, and the line says why.
    let v = verdict(&watch(&world("0 3 0", "2 0 0"), 10), "foot_sliding", 9);
    assert!(!v.pass && v.no_evidence() && v.worst.is_none(), "{v}");
    assert_eq!(
        v.to_string(),
        "FAIL foot_sliding 9: no evidence, tolerance 0.05 m/s, measured at 0 of 10 ticks"
    );
}

#[test]
fn joint_limits_is_how_far_past_its_limits_a_joint_is() {
    // The 18 joints of the M1 scene, while 100 boxes fall around them. The
    // solver is soft: under impacts a joint goes a little past its limits
    // (0.06 rad at worst here), which is what this judge is for. The revolute
    // limits are not symmetric (-0.6 to 0.9), so a judge that measured the
    // angle with the wrong sign would report far more.
    let chaos = World::of(Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap());
    let verdicts = watch(&chaos, 600);
    assert_eq!(verdicts.len(), 18);
    for v in &verdicts {
        println!("{v}");
        assert!(v.judge == "joint_limits" && v.worst.unwrap() < 0.1, "{v}");
    }

    // A world as it is built, before any step: the numbers are exact.
    let at_start = |text: &str| {
        let world = fixture(text).unwrap();
        let mut kernel = Kernel::new(&world.scene);
        let mut watch = Watch::new();
        watch.observe(&mut kernel, &world);
        verdict(&watch.verdicts(), "joint_limits", 9)
    };

    // A revolute joint to a body turned 0.5 rad about the hinge, with limits
    // of -0.2 to 0.2: 0.3 rad past. Turned the other way with limits of -0.2
    // to 0.9, it is 0.3 past the lower one.
    let (s, c) = (0.25f32.sin(), 0.25f32.cos());
    for (sign, limits) in [(1.0, "-0.2 0.2"), (-1.0, "-0.2 0.9")] {
        let text = format!(
            "2.body static\n2.shape box 1 1 1\n2.position 0 0 0\n\
             3.body dynamic\n3.shape box 1 1 1\n3.position 0 0 2\n3.rotation {} 0 0 {c}\n\
             9.joint revolute 2 3\n9.anchor1 0 0 1\n9.anchor2 0 0 -1\n9.axis 1 0 0\n9.limits {limits}\n",
            sign * s
        );
        let v = at_start(&text);
        assert!(
            (v.worst.unwrap() - 0.3).abs() < 1e-4 && !v.pass && v.unit == "rad",
            "{v}"
        );
    }

    // A distance joint with limits of 0.5 to 1 between points 1.4 apart.
    let text = "2.body static\n2.shape ball 0.1\n2.position 0 0 0\n\
                3.body dynamic\n3.shape ball 0.1\n3.position 0 1.4 0\n\
                9.joint distance 2 3\n9.limits 0.5 1\nworld.joint_tolerance 0.5\n";
    let v = at_start(text);
    assert!(
        (v.worst.unwrap() - 0.4).abs() < 1e-5 && v.unit == "m",
        "{v}"
    );
    // The tolerance comes from the file: 0.4 m past passes a tolerance of 0.5.
    assert!(v.pass && v.tolerance == 0.5, "{v}");
}

/// The M4 test world has one planted fault: the hand is off the handle. Two
/// judges see it, and no other judge fails.
#[test]
fn the_planted_fault_is_seen_by_the_judges_that_should_see_it() {
    let world = store::load("../../scenes/m4_handle.world".as_ref()).unwrap();
    let verdicts = watch(&world, 240);
    for v in &verdicts {
        println!("{v}");
    }
    let failed: Vec<(&str, u64)> = (verdicts.iter())
        .filter(|v| !v.pass)
        .map(|v| (v.judge, v.subject))
        .collect();
    assert_eq!(failed, [("contact_distance", 30), ("mesh_gaps", 31)]);
}

#[test]
fn judging_does_not_change_the_world() {
    let world = store::load("../../scenes/m4_handle.world".as_ref()).unwrap();
    let mut plain = Kernel::new(&world.scene);
    let mut judged = Kernel::new(&world.scene);
    let mut watch = Watch::new();
    for _ in 0..120 {
        plain.step(Input::default());
        judged.step(Input::default());
        watch.observe(&mut judged, &world);
        assert_eq!(plain.state_hash(), judged.state_hash());
    }
    assert_eq!(plain.snapshot().to_text(), judged.snapshot().to_text());
}

/// Every judge fails when it has measured nothing, whatever it is.
#[test]
fn a_judge_with_no_samples_has_no_evidence_and_fails() {
    let world = store::load("../../scenes/m4_handle.world".as_ref()).unwrap();
    let mut kernel = Kernel::new(&world.scene);
    kernel.step(Input::default());
    let mut all = judges::measure(&mut kernel, &world);
    let judges: std::collections::BTreeSet<_> = all.iter().map(|m| m.judge).collect();
    assert_eq!(
        judges.into_iter().collect::<Vec<_>>(),
        [
            "contact_distance",
            "foot_sliding",
            "joint_limits",
            "mesh_gaps"
        ]
    );
    // The same measures with their numbers taken away.
    all.iter_mut().for_each(|m| m.value = None);
    let mut watch = Watch::new();
    for tick in 1..=5 {
        watch.record(tick, &all);
    }
    let verdicts = watch.verdicts();
    assert_eq!(verdicts.len(), 6);
    for v in verdicts {
        assert!(!v.pass && v.no_evidence(), "{v}");
        assert!(
            v.to_string().starts_with("FAIL ") && v.to_string().contains(": no evidence, "),
            "{v}"
        );
    }
}

/// A body at rest can report a velocity far from its motion (decision 0009):
/// an arm on a hinge that rests on a bar stays where it is, and the simulation
/// says it turns at more than 2 rad/s. The judge measures motion from positions,
/// so it is not misled.
#[test]
fn foot_sliding_is_measured_from_positions_not_from_reported_velocity() {
    let world = fixture(
        "1.body static\n1.shape box 0.5 0.8 0.3\n1.position 0 1.5 0\n\
         2.body dynamic\n2.shape box 0.1 0.1 0.6\n2.position 0.5 1.8 0.3\n\
         3.body static\n3.shape box 0.4 0.06 0.06\n3.position 0.3 1.68 0.6\n\
         4.joint revolute 1 2\n4.anchor1 0.5 0.3 0\n4.anchor2 0 0 -0.3\n4.axis 1 0 0\n4.limits -2 2\n\
         9.intent plant 2 3\n9.anchor1 0.05 -0.05 0.3\n9.tolerance 0.05\n",
    )
    .unwrap();
    let mut kernel = Kernel::new(&world.scene);
    for _ in 0..300 {
        kernel.step(Input::default());
    }
    let arm = |k: &mut Kernel| k.bodies().into_iter().find(|b| b.id == 2).unwrap();
    let before = arm(&mut kernel);
    let mut watch = Watch::new();
    for _ in 0..300 {
        kernel.step(Input::default());
        watch.observe(&mut kernel, &world);
    }
    let after = arm(&mut kernel);

    // It does not turn: 5 seconds apart, the same pose to 0.002.
    for (a, b) in before.rotation.iter().zip(&after.rotation) {
        assert!((a - b).abs() < 2e-3, "{before:?} {after:?}");
    }
    // What the simulation reports for it. At the anchor, 0.07 m from the
    // arm's long axis, this would be a sliding speed over the tolerance.
    let reported = after.angular_velocity[2].abs();
    println!("reported angular velocity about the arm's long axis: {reported} rad/s");
    assert!(reported > 1.0, "{after:?}");
    assert!(reported * 0.07 > 0.05);

    let v = verdict(&watch.verdicts(), "foot_sliding", 9);
    println!("{v}");
    // From positions the anchor moves under a millimetre a tick: a jitter,
    // a quarter of what the reported velocity says.
    assert!(v.pass && v.measured == 299, "{v}");
    assert!(v.worst.unwrap() < reported * 0.07 / 3.0, "{v}");
}

/// After a cold fork or an edit that can move bodies the judges take no
/// numbers for `SETTLE_TICKS`: the ticks are counted and not measured.
#[test]
fn judges_take_no_numbers_in_the_settle_window() {
    let text = format!(
        "world.gravity 0 -9.81 0\n{GROUND}\
         2.body dynamic\n2.shape box 0.2 0.2 0.2\n2.position 0 0.1 0\n\
         9.intent touch 2 1\n9.tolerance 0.01\n\
         8.intent plant 2 1\n8.anchor1 0 -0.1 0\n8.tolerance 0.05\n"
    );
    let world = fixture(&text).unwrap();
    let settle = judges::SETTLE_TICKS;
    let run = |kernel: &mut Kernel, ticks: u64| {
        let mut watch = Watch::new();
        for _ in 0..ticks {
            kernel.step(Input::default());
            watch.observe(kernel, &world);
        }
        let v = watch.verdicts();
        [verdict(&v, "mesh_gaps", 9), verdict(&v, "foot_sliding", 8)]
    };
    let counts = |v: &[Verdict; 2]| [(v[0].measured, v[0].ticks), (v[1].measured, v[1].ticks)];

    let mut kernel = Kernel::new(&world.scene);
    assert_eq!(counts(&run(&mut kernel, 60)), [(60, 60), (59, 60)]);

    // A cold fork: nothing in the window, everything after it.
    let mut fork = kernel.cold_fork();
    let inside = run(&mut fork, settle);
    assert_eq!(counts(&inside), [(0, settle), (0, settle)]);
    assert!(!inside[0].pass && inside[0].to_string().contains("no evidence"));
    assert_eq!(counts(&run(&mut fork, 10)), [(10, 10), (9, 10)]);
    // A window in the middle of a run takes its ticks out of the count.
    let mut fork = fork.cold_fork();
    let across = run(&mut fork, settle + 20);
    assert_eq!(counts(&across), [(20, settle + 20), (19, settle + 20)]);
    assert!(across[0].pass && across[1].pass);

    // An edit that moves a body opens the window; an edit of velocity alone
    // does not.
    let lift = kernel::Edit::parse("set 2 at 0 0.5 0", 1).unwrap();
    kernel.apply(&[lift]).unwrap();
    assert_eq!(
        counts(&run(&mut kernel, settle + 5)),
        [(5, settle + 5), (4, settle + 5)]
    );
    let push = kernel::Edit::parse("set 2 vel 0 0 0", 1).unwrap();
    kernel.apply(&[push]).unwrap();
    assert_eq!(counts(&run(&mut kernel, 5)), [(5, 5), (4, 5)]);
}

#[test]
fn the_figure_stands_on_both_feet_and_carries_a_free_handle_for_ten_seconds() {
    let path = "../../scenes/stand.world".as_ref();
    let w = store::load(path).unwrap();
    assert_eq!(w.scene.gravity, [0., -9.81, 0.]);
    for body in &w.scene.bodies {
        assert_eq!(body.kind == kernel::BodyKind::Static, body.id == 1);
    }
    assert!(w.scene.joints.iter().all(|j| j.body1 != 1 && j.body2 != 1));
    let mut game = Kernel::new(&w.scene);
    let mut watch = Watch::new();
    let mut low = f32::INFINITY;
    let mut farthest = 0_f32;
    for t in 1..=600 {
        game.step(Input::default());
        watch.observe(&mut game, &w);
        let bodies = game.bodies();
        let body = |id| bodies.iter().find(|b| b.id == id).unwrap();
        let torso = body(10);
        low = low.min(torso.position[1]);
        let [x, _, z, _] = torso.rotation;
        // Y component of the rotated local up vector. No falling or
        // hanging from a fixed handle, and no walking across the floor.
        assert!(
            1. - 2. * (x * x + z * z) > 0.98 && low > 1.10,
            "torso at {t}: {torso:?}"
        );
        assert!(body(17).position[1] > 1., "handle dropped at {t}");
        for (id, x0) in [(15, -0.119), (16, 0.119)] {
            let [x, _, z] = body(id).position;
            farthest = farthest.max((x - x0).hypot(z));
        }
    }
    println!("minimum torso y {low:.5}, maximum horizontal drift of a leg {farthest:.5} m");
    assert!(farthest < 0.05);
    let vs = watch.verdicts();
    assert_eq!(vs.len(), 13);
    for v in &vs {
        println!("{v}");
        assert!(v.pass, "{v}");
        assert_eq!(
            v.measured,
            if v.judge == "foot_sliding" { 599 } else { 600 }
        );
    }
    for (judge, id) in [
        ("contact_distance", 30),
        ("mesh_gaps", 31),
        ("foot_sliding", 32),
        ("foot_sliding", 33),
        ("mesh_gaps", 34),
        ("mesh_gaps", 35),
    ] {
        assert!(verdict(&vs, judge, id).pass);
    }
}

#[test]
fn without_the_drive_the_same_director_checks_detect_a_dropped_handle() {
    let w = store::load("../../scenes/stand.world".as_ref()).unwrap();
    let passive = store::director_text(&w).replace("30.drive 26\n", "");
    let w = store::parse_files(&store::to_text(&w), &passive).unwrap();
    let vs = watch(&w, 120);
    let contact = verdict(&vs, "contact_distance", 30);
    println!("control {contact}");
    assert!(!contact.pass && contact.worst.unwrap() > 0.5);
    assert!(!verdict(&vs, "mesh_gaps", 31).pass);
}

/// A director sees a verdict for the whole interval. A good ending
/// must not erase a short violation anywhere inside the recording.
#[test]
fn an_early_miss_survives_later_good_and_missing_measurements() {
    let mut watch = Watch::new();
    for (tick, value) in [
        (380, Some(0.01)),
        (381, Some(0.12)),
        (382, None),
        (383, Some(0.04)),
        (384, Some(0.05)),
    ] {
        watch.record(
            tick,
            &[judges::Measure {
                judge: "contact_distance",
                subject: 9,
                value,
                unit: "m",
                tolerance: 0.05,
            }],
        );
    }
    let v = verdict(&watch.verdicts(), "contact_distance", 9);
    assert!(!v.pass, "the hand missed at 381: {v}");
    assert_eq!((v.worst, v.worst_tick), (Some(0.12), 381));
    assert_eq!((v.measured, v.ticks), (4, 5));
}

/// The plant needs two observations on successive ticks. A watch
/// resumed after a gap must first establish a new contact position.
#[test]
fn observations_several_ticks_apart_cannot_establish_a_planted_foot() {
    let world = fixture(&format!(
        "{GROUND}2.body dynamic\n2.shape box 0.12 0.08 0.28\n\
        2.position 0 0.04 0\n9.intent plant 2 1\n9.anchor1 0 -0.04 0\n9.tolerance 0.05\n"
    ))
    .unwrap();
    let mut kernel = Kernel::new(&world.scene);
    let mut watch = Watch::new();
    for tick in 1..=12 {
        kernel.step(Input::default());
        if tick == 1 || tick == 12 {
            watch.observe(&mut kernel, &world);
        }
    }
    let gap = verdict(&watch.verdicts(), "foot_sliding", 9);
    assert!(gap.no_evidence() && !gap.pass, "{gap}");
    assert_eq!((gap.measured, gap.ticks), (0, 2));
    kernel.step(Input::default());
    watch.observe(&mut kernel, &world);
    let pair = verdict(&watch.verdicts(), "foot_sliding", 9);
    assert!(pair.pass && pair.measured == 1 && pair.ticks == 3, "{pair}");
}
