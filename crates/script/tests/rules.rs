//! Rules run against a kernel world, in the script runtime.

use kernel::{Edit, Fnv64, Input, InputLog, Kernel, Scene, Snapshot};
use script::{Rules, compile};
use std::path::{Path, PathBuf};

const RULES: &str = "../../scenes/m3_rules";

fn chaos() -> Scene {
    Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap()
}

fn inputs() -> InputLog {
    InputLog::load("../../scenes/m1_inputs_a.log".as_ref()).unwrap()
}

fn work(name: &str) -> PathBuf {
    Path::new(env!("CARGO_TARGET_TMPDIR")).join(name)
}

fn js(name: &str, text: &str) -> Vec<(String, String)> {
    vec![(name.to_string(), text.to_string())]
}

/// Steps with rules and the input log. Returns the hash at every tick.
fn run(kernel: &mut Kernel, rules: &mut Rules, ticks: u64) -> Vec<u64> {
    let log = inputs();
    let mut hashes = Vec::new();
    for _ in 0..ticks {
        let input = log.at(kernel.tick());
        rules.run(kernel, &input).unwrap();
        kernel.step(input);
        hashes.push(kernel.state_hash());
    }
    hashes
}

fn reference() -> Vec<u64> {
    let text = std::fs::read_to_string("../../scenes/m1_hashes_a.txt").unwrap();
    text.lines()
        .skip(1)
        .map(|l| u64::from_str_radix(l.split(' ').nth(1).unwrap(), 16).unwrap())
        .collect()
}

/// The drive rule in TypeScript does what the kernel's built-in `driven` value
/// does. With the built-in one set to a scale of 0, the world is the M1 world,
/// bit for bit, for 600 ticks: nothing is lost on the way through the script
/// runtime.
#[test]
fn a_typescript_rule_matches_the_kernels_own_bit_for_bit() {
    let mut files = compile(RULES.as_ref(), &work("bits")).unwrap();
    files.retain(|(name, _)| name == "drive.ts");
    let mut rules = Rules::load(&files).unwrap();
    assert_eq!(rules.names(), ["drive"]);
    let mut kernel = Kernel::new(&chaos());
    kernel
        .apply(&[Edit::parse("set 10 driven 0", 1).unwrap()])
        .unwrap();
    let hashes = run(&mut kernel, &mut rules, 600);
    let reference = reference();
    if let Some(tick) = (0..600).find(|&i| hashes[i] != reference[i]) {
        panic!("differs from the M1 reference at tick {}", tick + 1);
    }
}

/// Both rule files together. They change the world, and it stays the same at
/// every tick, and a snapshot must carry what the rules did.
#[test]
fn rules_give_the_recorded_world_and_snapshots_carry_their_work() {
    let files = compile(RULES.as_ref(), &work("both")).unwrap();
    let mut rules = Rules::load(&files).unwrap();
    assert_eq!(rules.names(), ["drive", "sway"]);
    let mut kernel = Kernel::new(&chaos());
    kernel
        .apply(&[Edit::parse("set 10 driven 0", 1).unwrap()])
        .unwrap();
    let mut hashes = run(&mut kernel, &mut rules, 300);

    // Restore needs no rules: their effects are in the snapshot.
    let snapshot = Snapshot::parse(&kernel.snapshot().to_text()).unwrap();
    let mut restored = Kernel::restore(&snapshot).unwrap();
    assert_eq!(restored.state_hash(), kernel.state_hash());
    // Both go on with the rules and stay equal.
    let mut rules_again = Rules::load(&files).unwrap();
    hashes.extend(run(&mut kernel, &mut rules, 300));
    let resumed = run(&mut restored, &mut rules_again, 300);
    assert_eq!(hashes[300..], resumed[..]);
    assert_ne!(hashes, reference(), "the sway rule had no effect");
    // One number for the whole run, recorded on the development machine. CI
    // compares it on three systems.
    let mut all = Fnv64::new();
    hashes.iter().for_each(|h| all.write_u64(*h));
    assert_eq!(format!("{:016x}", all.finish()), "fa3d04896c43f397");
}

#[test]
fn a_rule_that_fails_leaves_the_world_as_it_was() {
    let cases = [
        (
            "rule('a', w => { w.body(10).push(0, 1, 0); throw new Error('boom'); });",
            "rule \"a\": boom",
        ),
        (
            "rule('a', w => { w.body(10).push(0, NaN, 0); });",
            "needs three finite numbers",
        ),
        (
            "rule('a', w => { w.body(10).push(Math.random(), 0, 0); });",
            "Math.random is not available",
        ),
        (
            "rule('a', w => { w.body(10).push(Date.now(), 0, 0); });",
            "Date",
        ),
        (
            "rule('a', w => { w.body(4242).push(0, 1, 0); });",
            "rule \"a\"",
        ),
    ];
    for (text, want) in cases {
        let mut rules = Rules::load(&js("a.js", text)).unwrap();
        let mut kernel = Kernel::new(&chaos());
        let before = kernel.state_hash();
        let err = rules
            .run(&mut kernel, &Input::default())
            .unwrap_err()
            .to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
        assert_eq!(kernel.state_hash(), before);
        assert!(kernel.snapshot().edits.is_empty());
    }
}

#[test]
fn bad_rule_files_do_not_load() {
    let cases = [
        (
            "rule('a', () => {}); rule('a', () => {});",
            "rule \"a\" is defined twice",
        ),
        ("rule('a');", "needs a name and a function"),
        ("rule('a', () => {}", "a.js"),
        ("nothing_here();", "nothing_here"),
    ];
    for (text, want) in cases {
        let Err(err) = Rules::load(&js("a.js", text)) else {
            panic!("`{text}` loaded");
        };
        let err = err.to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
    }
}

#[test]
fn rules_see_the_world_and_run_in_name_order() {
    // Each rule checks what it reads; `b` is defined first but runs second.
    let text = "
        rule('b', w => { if (w.bodies.length !== 123) throw new Error('bodies ' + w.bodies.length); });
        rule('a', w => {
            const ball = w.body(10);
            if (ball.id !== 10 || ball.position.y !== Math.fround(0.6)) throw new Error('ball');
            if (w.body(11) !== undefined) throw new Error('body 11');
            if (w.tick !== 0 || w.input.x !== 3 || w.input.z !== -2) throw new Error('tick or input');
            if (w.bodies[0].id !== 1 || ball.rotation.w !== 1) throw new Error('order');
        });";
    let mut rules = Rules::load(&js("a.js", text)).unwrap();
    assert_eq!(rules.names(), ["a", "b"]);
    let mut kernel = Kernel::new(&chaos());
    rules.run(&mut kernel, &Input::xyz(3, 0, -2)).unwrap();
}

#[test]
fn type_errors_are_reported_with_file_and_line() {
    let dir = work("type_error_rules");
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    std::fs::write(
        dir.join("bad.ts"),
        "rule(\"bad\", (world) => {\n  world.body(1)?.shove(1);\n});\n",
    )
    .unwrap();
    let err = compile(&dir, &work("type_error")).unwrap_err().to_string();
    assert!(err.contains("bad.ts(2,"), "{err}");
    assert!(
        err.contains("'shove' does not exist on type 'Body'"),
        "{err}"
    );
}

// ---- The author API, version 2 (docs/decisions/0012) ----

const YARD: &str = "\
gravity 0 -9.81 0
body 1 static box 20 1 20 at 0 -0.5 0
body 10 dynamic ball 0.5 at 0 0.5 0
body 11 dynamic box 1 2 3 at 4 1 0
body 12 dynamic ball 0.25 at 0 6 0
value turns 0
value speed 2.5
view 50 45 at 0 5 10 target 0 0 0
";

fn yard() -> Kernel {
    Kernel::new(&Scene::parse(YARD).unwrap())
}

/// Runs one rule file for some ticks with no input.
fn play(kernel: &mut Kernel, text: &str, ticks: u64) -> kernel::Result<()> {
    let mut rules = Rules::load(&js("a.js", text)).unwrap();
    for _ in 0..ticks {
        rules.run(kernel, &Input::default())?;
        kernel.step(Input::default());
    }
    Ok(())
}

fn body(kernel: &mut Kernel, id: u64) -> kernel::BodyState {
    kernel.bodies().into_iter().find(|b| b.id == id).unwrap()
}

#[test]
fn rules_read_what_a_body_is_and_what_touches() {
    let mut kernel = yard();
    // Each check throws if it does not hold, which fails the run.
    let text = "
        const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
        rule('a', w => {
            const [floor, ball, box] = [w.body(1), w.body(10), w.body(11)];
            if (floor.moves || !ball.moves) throw new Error('moves');
            if (!same(ball.shape, { kind: 'ball', radius: 0.5 })) throw new Error('ball shape');
            if (!same(box.shape, { kind: 'box', size: { x: 1, y: 2, z: 3 } })) throw new Error('box shape');
            if (!same(floor.shape.size, { x: 20, y: 1, z: 20 })) throw new Error('floor shape');
            if (w.tick === 0) {
                // Touching is what the physics found in the tick before.
                if (ball.touching.length !== 0 || w.touching(1, 10)) throw new Error('touch at tick 0');
            } else {
                if (!same(ball.touching, [1])) throw new Error('ball touches ' + ball.touching);
                if (!same(floor.touching, [10, 11])) throw new Error('floor touches ' + floor.touching);
                if (!w.touching(1, 10) || !w.touching(10, 1) || w.touching(10, 11)) throw new Error('touching()');
                if (w.body(12).touching.length !== 0) throw new Error('the falling ball touches');
            }
        });";
    play(&mut kernel, text, 5).unwrap();
}

#[test]
fn rules_read_and_set_named_values() {
    let mut kernel = yard();
    let text = "
        rule('count', w => {
            if (w.value('speed') !== 2.5) throw new Error('speed');
            // What a rule sets is there in the next tick, not in this one.
            if (w.value('turns') !== w.tick) throw new Error('turns ' + w.value('turns'));
            w.set('turns', w.value('turns') + 1);
        });";
    play(&mut kernel, text, 7).unwrap();
    assert_eq!(kernel.structure().values["turns"], 7.0);
    assert_eq!(kernel.structure().values["speed"], 2.5);

    // A value the world file does not declare cannot be read or set, and a
    // tick in which a rule fails changes nothing.
    for (text, want) in [
        (
            "rule('a', w => { w.set('turns', 99); w.value('lives'); });",
            "no value \"lives\"",
        ),
        (
            "rule('a', w => { w.set('turns', 99); w.set('lives', 1); });",
            "no value \"lives\"",
        ),
        (
            "rule('a', w => { w.set('turns', 99); w.set('speed', NaN); });",
            "finite",
        ),
    ] {
        let before = kernel.state_hash();
        let err = play(&mut kernel, text, 1).unwrap_err().to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
        assert_eq!(kernel.state_hash(), before);
        assert_eq!(kernel.structure().values["turns"], 7.0);
    }
}

#[test]
fn one_vm_reads_each_world_afresh_including_the_sign_of_zero() {
    let files = js(
        "values.js",
        "
        rule('check', w => {
            const full = w.bodies.length === 4;
            if (w.bodies.length !== (full ? 4 : 0)) throw new Error('body count');
            if (w.value(full ? 'a' : 'b') !== Number.MIN_VALUE) throw new Error('name');
            if (w.value('large') !== Number.MAX_VALUE) throw new Error('large');
            if (!Object.is(w.value('zero'), full ? -0 : 0)) throw new Error('zero');
            if (full && w.value('zz') !== 1 + Number.EPSILON) throw new Error('ulp');
            w.report('read', full ? 4 : 0);
        });",
    );
    let mut rules = Rules::load(&files).unwrap();
    let mut full = Scene::parse(YARD).unwrap();
    full.values.clear();
    full.values.insert("a".into(), f64::from_bits(1));
    full.values.insert("large".into(), f64::MAX);
    full.values.insert("zero".into(), -0.0);
    full.values.insert("zz".into(), 1.0 + f64::EPSILON);
    let mut a = Kernel::new(&full);
    let mut b = Kernel::new(
        &Scene::parse("value b 5e-324\nvalue large 1.7976931348623157e308\nvalue zero 0\n")
            .unwrap(),
    );
    for k in [&mut a, &mut b] {
        rules.run(k, &Input::default()).unwrap();
        k.step(Input::default());
    }
    let snapshot = Snapshot::parse(&a.snapshot().to_text()).unwrap();
    let mut restored = Kernel::restore(&snapshot).unwrap();
    for k in [&mut restored, &mut b, &mut a] {
        rules.run(k, &Input::default()).unwrap();
        k.step(Input::default());
    }
    assert_eq!(a.snapshot().to_text(), restored.snapshot().to_text());
    assert_eq!(a.structure().outcome.as_ref().unwrap().score, 4.0);
    assert_eq!(b.structure().outcome.as_ref().unwrap().score, 0.0);
}

#[test]
fn rules_place_turn_stop_add_and_remove_bodies() {
    let mut kernel = yard();
    let text = "
        rule('a', w => {
            if (w.tick !== 0) return;
            w.body(10).place(3, 0.5, 3);
            w.body(11).turn(0, 0, 2, 2);
            w.body(12).stop();
            w.remove(12);
            w.add({ id: 30, shape: { kind: 'box', size: { x: 1, y: 1, z: 1 } }, moves: false, position: { x: -5, y: 0.5, z: 0 } });
            w.add({ id: 31, shape: { kind: 'ball', radius: 0.2 }, moves: true,
                    position: { x: 0, y: 3, z: 0 }, velocity: { x: 6, y: 0, z: 0 } });
        });";
    play(&mut kernel, text, 1).unwrap();
    let placed = body(&mut kernel, 10);
    assert!((placed.position[0] - 3.0).abs() < 1e-3 && (placed.position[2] - 3.0).abs() < 1e-3);
    // The rotation was given with length 2.83 and is stored with length 1.
    let turned = body(&mut kernel, 11).rotation;
    assert!(
        (turned[2] - 0.5f32.sqrt()).abs() < 1e-3 && (turned[3] - 0.5f32.sqrt()).abs() < 1e-3,
        "{turned:?}"
    );
    let ids: Vec<u64> = kernel.structure().bodies.iter().map(|b| b.id).collect();
    assert_eq!(ids, [1, 10, 11, 30, 31]);
    // The new ball moves at once with the velocity it was given.
    let ball = body(&mut kernel, 31);
    assert!((ball.position[0] - 0.1).abs() < 1e-3, "{:?}", ball.position);

    // What cannot be done is refused, and the tick changes nothing.
    for (text, want) in [
        (
            "rule('a', w => { w.remove(77); });",
            "body 77, which does not exist",
        ),
        (
            "rule('a', w => { w.add({ id: 10, shape: { kind: 'ball', radius: 1 }, moves: true, position: { x: 0, y: 9, z: 0 } }); });",
            "10",
        ),
        (
            "rule('a', w => { w.add({ id: 40, shape: { kind: 'cone' }, moves: true, position: { x: 0, y: 9, z: 0 } }); });",
            "a box or a ball",
        ),
        (
            "rule('a', w => { w.add({ id: 40, shape: { kind: 'ball', radius: -1 }, moves: true, position: { x: 0, y: 9, z: 0 } }); });",
            "not valid",
        ),
        (
            "rule('a', w => { w.body(10).turn(0, 0, 0, 0); });",
            "no length",
        ),
        (
            "rule('a', w => { w.body(10).place(0, Infinity, 0); });",
            "finite",
        ),
        ("rule('a', w => { w.report('Won'); });", "lower-case"),
    ] {
        let before = kernel.state_hash();
        let bodies = kernel.structure().bodies.len();
        let err = play(&mut kernel, text, 1).unwrap_err().to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
        assert_eq!(kernel.state_hash(), before, "{text}");
        assert_eq!(kernel.structure().bodies.len(), bodies);
    }
}

#[test]
fn commands_are_applied_in_a_fixed_order_whatever_order_the_rules_run_in() {
    // Rule `a` runs before rule `z`. The order the commands are made in is
    // against the fixed order in every pair: push before stop, set before a
    // second set, a body used again after it was removed and added.
    let text = "
        rule('z', w => {
            if (w.tick !== 0) return;
            w.remove(12);
            w.body(10).stop();
            w.body(10).place(1, 0.5, 0);
            w.set('turns', 5);
        });
        rule('a', w => {
            if (w.tick !== 0) return;
            w.report('won', 3);
            w.view(50).look({ x: 1, y: 2, z: 3 }, { x: 0, y: 0, z: 0 });
            w.set('turns', 4);
            w.body(10).push(6, 0, 0);
            w.add({ id: 12, shape: { kind: 'ball', radius: 0.25 }, moves: true, position: { x: 9, y: 0.25, z: 9 } });
        });";
    let mut kernel = yard();
    play(&mut kernel, text, 1).unwrap();
    // Remove came before add, though it was asked for later: body 12 is the
    // new one.
    let new = body(&mut kernel, 12);
    assert!((new.position[0] - 9.0).abs() < 1e-2, "{:?}", new.position);
    // Place, then stop, then push: the ball is at 1 m and one tick of 6 m/s on.
    let ball = body(&mut kernel, 10);
    assert!((ball.position[0] - 1.1).abs() < 5e-3, "{:?}", ball.position);
    // Two rules set one value: the one made later stands.
    assert_eq!(kernel.structure().values["turns"], 5.0);
    assert_eq!(kernel.structure().views[0].position, [1.0, 2.0, 3.0]);
    let outcome = kernel.structure().outcome.clone().unwrap();
    assert_eq!((outcome.result.as_str(), outcome.score), ("won", 3.0));

    // The same commands from rules whose names put them in the other order
    // give the same world, bit for bit.
    let swapped = text.replace("rule('z'", "rule('0'");
    let mut other = yard();
    play(&mut other, &swapped, 1).unwrap();
    assert_ne!(
        Rules::load(&js("a.js", &swapped)).unwrap().names(),
        ["a", "z"]
    );
    // Only the value differs: there the later rule is the other one.
    assert_eq!(other.structure().values["turns"], 4.0);
    other
        .apply(&[Edit::parse("value turns 5", 1).unwrap()])
        .unwrap();
    assert_eq!(other.state_hash(), kernel.state_hash());
}

#[test]
fn a_rule_can_change_the_lens_and_keep_it_when_it_next_moves_the_eye() {
    let text = "
        rule('camera', w => {
            const v = w.view(50);
            if (v.fov !== [45, 31.25, 31.25, 53][w.tick]) throw new Error('lens');
            if (w.tick === 0) v.look(v.position, v.target, 31.25);
            if (w.tick === 1) v.look({ x:1, y:5, z:9 }, v.target);
            if (w.tick === 2) v.look(v.position, v.target, 53);
            if (w.tick === 3) {
                v.look(v.position, v.target, 74);
                v.look(v.position, v.target);
            }
        });";
    let mut kernel = yard();
    play(&mut kernel, text, 4).unwrap();
    let view = &kernel.structure().views[0];
    assert_eq!(view.fov, 53.);
    assert_eq!(view.position, [1., 5., 9.]);
    let mut expected = yard();
    expected
        .apply(&[Edit::parse("view 50 53 at 1 5 9 target 0 0 0", 1).unwrap()])
        .unwrap();
    for _ in 0..4 {
        expected.step(Input::default());
    }
    assert_eq!(expected.state_hash(), kernel.state_hash());
}

#[test]
fn invalid_lenses_cannot_leave_other_edits_or_advance_the_tick() {
    // Include valid doubles that narrow to 0 and 180 at kernel precision.
    for angle in [
        "0",
        "180",
        "-1",
        "1e-50",
        "179.9999999",
        "NaN",
        "Infinity",
        "'31'",
    ] {
        let text = format!(
            "rule('camera',w=>{{
            w.set('turns',7);
            const v=w.view(50);
            v.look(v.position,v.target,{angle});
        }});"
        );
        let mut kernel = yard();
        let before = kernel.state_hash();
        assert!(play(&mut kernel, &text, 1).is_err(), "{angle}");
        assert_eq!(before, kernel.state_hash(), "{angle}");
    }
}

#[test]
fn rules_see_the_view_the_outcome_and_what_each_player_holds() {
    let text = "
        rule('a', w => {
            const view = w.view(50);
            if (w.view(51) !== undefined || view.fov !== 45) throw new Error('view');
            if (w.tick === 0 && (view.position.z !== 10 || w.outcome !== undefined)) throw new Error('start');
            if (w.tick === 1 && (view.position.z !== 4 || w.outcome.result !== 'lost' || w.outcome.score !== 0)) throw new Error('tick 1');
            view.look({ x: 0, y: 5, z: 4 }, view.target);
            w.report('lost');

            const [one, two] = [w.player(1), w.player(2)];
            const held = [one.held('jump'), one.pressed('jump'), one.released('jump'), two.value('aim')];
            const want = [
                [true, true, false, 110],
                [true, false, false, 110],
                [false, false, true, -3],
                [false, false, false, 0],
            ][w.tick];
            if (JSON.stringify(held) !== JSON.stringify(want)) throw new Error('tick ' + w.tick + ': ' + held);
            if (w.tick === 0 && (w.players.join() !== '1,2' || one.actions.join() !== 'jump')) throw new Error('players');
            if (w.tick === 2 && (!two.pressed('fire') || one.value('jump') !== 0)) throw new Error('fire');
            if (w.tick === 3 && (!two.released('aim') || !two.released('fire') || w.player(9).held('x'))) throw new Error('released');
        });";
    let log =
        InputLog::parse("0 1 +jump\n0 2 +aim=110\n2 1 -jump\n2 2 +aim=-3 +fire\n3 2 -aim -fire\n")
            .unwrap();
    let mut rules = Rules::load(&js("a.js", text)).unwrap();
    let mut kernel = yard();
    for _ in 0..4 {
        let input = log.at(kernel.tick());
        rules.run(&mut kernel, &input).unwrap();
        kernel.step(input);
    }
}

#[test]
fn a_world_with_values_replays_forks_and_restores_the_same() {
    // A rule that depends on a value it changes, and on touching.
    let text = "
        rule('bounce', w => {
            const ball = w.body(12);
            if (ball.touching.length > 0 && ball.velocity.y < 0.5) {
                ball.push(0, w.value('speed'), 0);
                w.set('turns', w.value('turns') + 1);
                if (w.value('turns') === 3) w.report('done', w.tick);
            }
        });";
    let run = |kernel: &mut Kernel, ticks: u64| {
        let mut rules = Rules::load(&js("a.js", text)).unwrap();
        let mut hashes = Vec::new();
        for _ in 0..ticks {
            rules.run(kernel, &Input::default()).unwrap();
            kernel.step(Input::default());
            hashes.push(kernel.state_hash());
        }
        hashes
    };
    let mut kernel = Kernel::with_epoch_ticks(&Scene::parse(YARD).unwrap(), 70);
    let first = run(&mut kernel, 400);
    assert!(
        kernel.structure().values["turns"] >= 4.0,
        "{:?}",
        kernel.structure().values
    );
    assert_eq!(kernel.structure().outcome.as_ref().unwrap().result, "done");
    // The same run again.
    let mut again = Kernel::with_epoch_ticks(&Scene::parse(YARD).unwrap(), 70);
    assert_eq!(run(&mut again, 400), first);
    // Stopped at tick 150, saved as text, read back, and run on.
    let mut half = Kernel::with_epoch_ticks(&Scene::parse(YARD).unwrap(), 70);
    run(&mut half, 150);
    let snapshot = Snapshot::parse(&half.snapshot().to_text()).unwrap();
    let mut restored = Kernel::restore(&snapshot).unwrap();
    assert_eq!(restored.state_hash(), half.state_hash());
    let resumed = run(&mut restored, 250);
    let differs = (0..250).find(|&i| resumed[i] != first[150 + i]);
    assert_eq!(differs, None, "the first tick after 150 that differs");
    // Two forks of that world have its values and go the same way as each
    // other. (A cold fork is a new timeline: decision 0002.)
    let (mut fork, mut other) = (half.cold_fork(), half.cold_fork());
    assert_eq!(fork.structure().values, half.structure().values);
    assert_eq!(fork.state_hash(), other.state_hash());
    let forked = run(&mut fork, 250);
    assert_eq!(forked, run(&mut other, 250));
    assert_eq!(fork.structure().outcome.as_ref().unwrap().result, "done");
}

#[test]
fn rule_files_share_code_through_reference_lines() {
    let dir = work("shared_rules");
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(dir.join("game/rules")).unwrap();
    std::fs::create_dir_all(dir.join("lib")).unwrap();
    std::fs::write(
        dir.join("lib/steps.ts"),
        "/// <reference path=\"./size.ts\" />\nfunction step(world: World): number {\n  return world.value(\"turns\") + SIZE;\n}\n",
    )
    .unwrap();
    std::fs::write(dir.join("lib/size.ts"), "const SIZE = 2;\n").unwrap();
    // Two rule files take in the same file; it is loaded once.
    for name in ["a", "b"] {
        std::fs::write(
            dir.join(format!("game/rules/{name}.ts")),
            format!("/// <reference path=\"../../lib/steps.ts\" />\nrule(\"{name}\", (world) => {{\n  if (world.tick === {}) world.set(\"turns\", step(world));\n}});\n", if name == "a" { 0 } else { 1 }),
        )
        .unwrap();
    }
    let files = compile(&dir.join("game/rules"), &work("shared_out")).unwrap();
    let names: Vec<&str> = files.iter().map(|(name, _)| name.as_str()).collect();
    assert_eq!(
        names,
        ["size.ts", "steps.ts", "a.ts", "b.ts"],
        "a file comes after the files it refers to"
    );
    let mut rules = Rules::load(&files).unwrap();
    let mut kernel = yard();
    for _ in 0..2 {
        rules.run(&mut kernel, &Input::default()).unwrap();
        kernel.step(Input::default());
    }
    assert_eq!(kernel.structure().values["turns"], 4.0);

    // An error in a shared file is reported at that file and line.
    std::fs::write(
        dir.join("lib/size.ts"),
        "const SIZE = 2;\nconst WRONG: number = \"two\";\n",
    )
    .unwrap();
    let err = compile(&dir.join("game/rules"), &work("shared_out"))
        .unwrap_err()
        .to_string();
    assert!(err.contains("size.ts(2,"), "{err}");
    std::fs::write(dir.join("lib/size.ts"), "const SIZE = 2;\n").unwrap();

    // What cannot be taken in is refused: a file that is not there, two
    // files of one name, a file that refers to itself through another.
    std::fs::write(
        dir.join("game/rules/c.ts"),
        "/// <reference path=\"./gone.ts\" />\n",
    )
    .unwrap();
    let err = compile(&dir.join("game/rules"), &work("shared_out"))
        .unwrap_err()
        .to_string();
    assert!(err.contains("gone.ts"), "{err}");
    std::fs::create_dir_all(dir.join("other")).unwrap();
    std::fs::write(dir.join("other/size.ts"), "const OTHER = 3;\n").unwrap();
    std::fs::write(
        dir.join("game/rules/c.ts"),
        "/// <reference path=\"../../other/size.ts\" />\n",
    )
    .unwrap();
    let err = compile(&dir.join("game/rules"), &work("shared_out"))
        .unwrap_err()
        .to_string();
    assert!(
        err.contains("size.ts") && err.contains("are named"),
        "{err}"
    );
    std::fs::write(
        dir.join("game/rules/c.ts"),
        "/// <reference path=\"../../lib/loop.ts\" />\n",
    )
    .unwrap();
    std::fs::write(
        dir.join("lib/loop.ts"),
        "/// <reference path=\"./loop2.ts\" />\n",
    )
    .unwrap();
    std::fs::write(
        dir.join("lib/loop2.ts"),
        "/// <reference path=\"./loop.ts\" />\nconst LOOP = 1;\n",
    )
    .unwrap();
    // Two files that refer to each other are each loaded once.
    std::fs::remove_file(dir.join("other/size.ts")).unwrap();
    let files = compile(&dir.join("game/rules"), &work("shared_out")).unwrap();
    assert_eq!(
        files.len(),
        7,
        "{:?}",
        files.iter().map(|f| &f.0).collect::<Vec<_>>()
    );
}

#[test]
fn the_type_checker_has_no_date_constructor_or_date_type() {
    let dir = work("no_date");
    std::fs::create_dir_all(&dir).unwrap();
    std::fs::write(dir.join("clock.ts"), "rule('clock', w => {\n  const now: Date = new Date();\n  w.report('wrong', Date.now());\n});").unwrap();
    let err = compile(&dir, &work("no_date_out")).unwrap_err().to_string();
    println!("{err}");
    for line in ["clock.ts(2,", "clock.ts(3,"] {
        assert!(
            err.lines().any(|e| e.contains(line) && e.contains("Date")),
            "{err}"
        );
    }
}

#[test]
fn an_endless_rule_is_interrupted_by_name_without_committing_the_tick() {
    let mut kernel = yard();
    let before = kernel.state_hash();
    let mut rules = Rules::load(&js(
        "loop.js",
        "
        rule('a', w => w.set('turns', 42));
        rule('endless', w => { try { for (;;) {} } catch (e) {} });
        rule('z', w => w.report('wrong'));
    ",
    ))
    .unwrap();
    let err = rules
        .run(&mut kernel, &Input::default())
        .unwrap_err()
        .to_string();
    println!("{err}");
    assert!(
        err.contains("rule \"endless\"") && err.contains("budget"),
        "{err}"
    );
    assert_eq!(kernel.tick(), 0);
    assert_eq!(kernel.state_hash(), before);
    assert!(kernel.snapshot().edits.is_empty());
    // Termination must be cleared on this same isolate.
    play(&mut kernel, "rule('fixed', w => w.set('turns', 7));", 1).unwrap();
    assert_eq!(kernel.structure().values["turns"], 7.0);
}

#[test]
fn outside_state_is_refused_when_the_set_loads_including_shared_files() {
    for source in [
        "let count = 0; rule('a', w => w.set('turns', ++count));",
        "var count; rule('a', w => { count = w.tick; });",
        "const box = { n: 0 }; rule('a', w => { box.n++; });",
        "const stack = []; rule('a', w => stack.push(w.tick));",
        "const data = { scores: [] }; rule('a', w => { const alias = data.scores; alias.push(w.tick); });",
        "const run = (() => { let n = 0; return w => n++; })(); rule('a', run);",
        "rule('a', w => { globalThis.state = w.tick; });",
        "rule('a', w => { Math.saved = w.tick; });",
        "function escape() { let n = 0; return () => n++; } rule('a', escape());",
    ] {
        let Err(err) = Rules::load(&js("bad.js", source)) else {
            panic!("loaded {source}")
        };
        assert!(err.to_string().contains("outside a rule"), "{err}");
    }
    let mut files = js("library.js", "const shared = {n: 0};");
    files.extend(js("game.js", "rule('a', w => { shared.n = w.tick; });"));
    let Err(err) = Rules::load(&files) else {
        panic!("mutable shared data loaded")
    };
    assert!(
        err.to_string().contains("game.js") && err.to_string().contains("outside state"),
        "{err}"
    );

    // Local variables, literal constants, helpers and misleading comments are fine.
    let mut kernel = yard();
    play(
        &mut kernel,
        "/* let saved = 0 */ const rates = [1, 2]; function add(x) { let y = x; return ++y; }
        rule('a', w => { let n = 0; for (const r of rates) n += r; w.set('turns', add(n)); });",
        2,
    )
    .unwrap();
    assert_eq!(kernel.structure().values["turns"], 4.0);
}

#[test]
fn writing_a_shadowed_local_does_not_change_the_shared_binding() {
    let globals = js(
        "library.js",
        "function turn(a) { return a * 2; } const pose = { x: 3 };",
    );
    let mut files = globals.clone();
    files.extend(js(
        "game.js",
        "function bone(turn) { turn -= 1; return turn; }
         rule('move', w => {
           let turn = bone(5);
           { const pose = { x: 6 }; pose.x++; turn += pose.x; }
           w.set('turns', turn + pose.x);
         });",
    ));
    let mut rules = Rules::load(&files).unwrap();
    let mut kernel = yard();
    for _ in 0..3 {
        rules.run(&mut kernel, &Input::default()).unwrap();
        kernel.step(Input::default());
        assert_eq!(kernel.structure().values["turns"], 14.);
    }
    for source in [
        "rule('a', w => { { let turn = 3; turn++; } turn = w.tick; });",
        "rule('a', w => { { const pose = { x: 1 }; pose.x++; } pose.x = w.tick; });",
        "rule('a', w => { const turn = pose; turn.x = w.tick; });",
        "rule('a', w => { const turn = pose; { let turn = 2; turn++; } turn.x++; });",
    ] {
        let mut files = globals.clone();
        files.extend(js("game.js", source));
        let Err(error) = Rules::load(&files) else {
            panic!("loaded {source}")
        };
        assert!(error.to_string().contains("outside state"), "{error}");
    }
}

#[test]
fn a_rule_reads_linear_and_angular_velocity_separately() {
    let mut kernel = yard();
    kernel
        .apply(&[kernel::Edit::parse("set 12 vel 1 -2 3 angvel -4 5 -6", 1).unwrap()])
        .unwrap();
    play(
        &mut kernel,
        "
        rule('spin', w => {
            const {velocity: v, angularVelocity: a} = w.body(12);
            if (v.x !== 1 || v.y !== -2 || v.z !== 3) throw new Error('velocity');
            if (a.x !== -4 || a.y !== 5 || a.z !== -6) throw new Error('angular velocity');
        });
    ",
        1,
    )
    .unwrap();
}

#[test]
fn rules_can_create_and_measure_a_capsule() {
    let mut k = yard();
    play(&mut k,r#"
        rule("pill", w => {
          if (w.tick === 0) {
            w.add({id: 55, moves: true, position: {x:-4, y:0.75, z:0},
                   shape: { kind:"capsule", radius:0.25, length:1 }});
            return;
          }
          const s = w.body(55).shape;
          if (s.kind !== "capsule" || s.length !== 1 || s.radius !== 0.25) throw Error("capsule shape");
          if (w.tick > 2 && !w.touching(55, 1)) throw Error("no floor contact");
        });
    "#,12).unwrap();
}

#[test]
fn a_sound_is_published_only_after_the_entire_tick_is_valid() {
    for (bad, expected) in [
        ("w.sound('missing')", "unknown sound `missing`"),
        ("w.sound('not a name')", "expected a lower-case name"),
        ("w.remove(999)", "999"),
        ("throw Error('abort')", "abort"),
    ] {
        let text = format!("rule('bells',w=>{{w.set('turns',7);w.sound('high'); {bad};}});");
        let mut rules = Rules::load(&js("sound.js", &text)).unwrap();
        let mut kernel = yard();
        let start = kernel.state_hash();
        let err = rules
            .run_with_sounds(&mut kernel, &Input::default(), |name| name == "high")
            .unwrap_err()
            .to_string();
        assert!(err.contains(expected), "{bad}: {err}");
        assert_eq!(kernel.tick(), 0);
        assert_eq!(kernel.state_hash(), start);
    }
    let mut kernel = yard();
    let mut rules = Rules::load(&js(
        "notes.js",
        "rule('z',w=>w.sound('low'));rule('a',w=>{w.sound('high');w.sound('high');});",
    ))
    .unwrap();
    let cues = rules
        .run_with_sounds(&mut kernel, &Input::default(), |_| true)
        .unwrap();
    assert_eq!(
        cues.iter().map(|c| c.to_string()).collect::<Vec<_>>(),
        ["sound 0 high", "sound 0 high", "sound 0 low"]
    );
}

#[test]
fn controls_use_one_players_edges_and_survive_a_snapshot_between_characters() {
    let code = r#"
        rule("ui", w => {
            if (w.tick > 3) return;
            const entered = w.textField("user","A # B", { x:0, y:0, width:100, height:20 }, 2);
            if (entered.submitted && entered.text === "A 🚲#") w.report("signed", 7);
            if (w.button("ok", "Go", { x:100, y:0, width:80, height:20 }, 2)) {
                w.set("hits", w.value("hits")+1);
            }
        });
    "#;
    let mut rules = Rules::load(&js("ui.js", code)).unwrap();
    let mut k = Kernel::new(&Scene::parse("value hits 0").unwrap());
    let mut step = |k: &mut Kernel, line: &str| {
        let input = Input::parse(line).unwrap();
        rules.run(k, &input).unwrap();
        k.step(input);
    };
    step(
        &mut k,
        "1:pointer_click 1:text_0=97 2:pointer_down 2:pointer_x=100",
    );
    assert_eq!(k.structure().values["hits"], 1.);
    assert!(!k.structure().typing(2));
    step(&mut k, "2:pointer_down 2:pointer_x=101");
    assert_eq!(k.structure().values["hits"], 1.);
    step(
        &mut k,
        "2:pointer_click 2:text_0=65 2:text_1=32 2:text_2=120",
    );
    assert!(k.structure().typing(2));
    assert_eq!(k.structure().controls["user"].text.as_deref(), Some("A x"));
    let snapshot = Snapshot::parse(&k.snapshot().to_text()).unwrap();
    let mut copy = Kernel::restore(&snapshot).unwrap();
    assert_eq!(copy.state_hash(), k.state_hash());
    let mut changed = k.structure().clone();
    changed.controls.get_mut("user").unwrap().text = Some("B".into());
    assert_ne!(Kernel::new(&changed).state_hash(), k.state_hash());
    for k in [&mut k, &mut copy] {
        step(k, "2:text_0=-1 2:text_1=128690 2:text_2=35 2:text_3=-2");
        assert_eq!(k.structure().outcome.as_ref().unwrap().score, 7.);
        assert!(!k.structure().typing(2));
        step(k, "1:x");
        assert!(k.structure().controls.is_empty());
    }
    assert_eq!(copy.state_hash(), k.state_hash());
}

#[test]
fn broken_controls_cannot_leave_partial_ui_or_overlapping_focus() {
    for (second, want) in [
        ("w.button('first','x',r)", "unique name"),
        ("w.button('other','x',{...r,x:640})", "bounds"),
        ("w.textField('second','b',r)", "overlapping fields"),
    ] {
        let text = format!(
            "rule('ui',w=>{{const r={{x:0,y:0,width:20,height:30}}; w.textField('first','a',r); {second};}});"
        );
        let mut rules = Rules::load(&js("test.js", &text)).unwrap();
        let mut k = Kernel::new(&Scene::default());
        let hash = k.state_hash();
        let err = rules
            .run(&mut k, &Input::parse("1:pointer_click").unwrap())
            .unwrap_err();
        assert!(err.to_string().contains(want), "{err}");
        assert_eq!(k.state_hash(), hash);
        assert!(k.structure().controls.is_empty());
    }
}

#[test]
fn spins_accumulate_after_stop_without_changing_a_pose_or_resetting_the_judges() {
    let code = "rule('motor', w => {
        const b = w.body(11);
        b.spin(0.5, 0, 0.25);
        if (!w.tick) { b.stop(); b.push(0, 0.2, 0); }
        b.spin(0.5, 0, -0.25);
    });";
    let mut rules = Rules::load(&js("motor.js", code)).unwrap();
    let mut k = yard();
    let state = |k: &mut Kernel| k.bodies().into_iter().find(|b| b.id == 11).unwrap();
    let start = state(&mut k);
    rules.run(&mut k, &Input::default()).unwrap();
    let b = state(&mut k);
    assert_eq!(b.position, start.position);
    assert_eq!(b.rotation, start.rotation);
    assert_eq!(b.angular_velocity, [1., 0., 0.]);
    assert_eq!(b.linear_velocity, [0., 0.2, 0.]);
    k.step(Input::default());
    let before = state(&mut k).angular_velocity;
    rules.run(&mut k, &Input::default()).unwrap();
    assert_eq!(
        state(&mut k).angular_velocity,
        [before[0] + 1., before[1], before[2]]
    );
    assert!(k.disturbed_at().is_none());
    let hash = k.state_hash();
    let mut bad = Rules::load(&js(
        "bad.js",
        "rule('bad', w => w.body(11).spin(1, NaN, 0));",
    ))
    .unwrap();
    assert!(
        bad.run(&mut k, &Input::default())
            .unwrap_err()
            .to_string()
            .contains("finite")
    );
    assert_eq!(k.state_hash(), hash);
}

/// A snapshot right at the epoch boundary has no replay inputs.
/// The previous tick is still needed for edges, even for one held key.
#[test]
fn a_single_held_action_keeps_its_edges_over_an_empty_epoch() {
    let code = r#"
        rule("edges", w => {
            const p = w.player(2);
            if (p.pressed("pick")) w.set("picks",w.value("picks")+1);
            if (p.released("pick")) w.set("drops",w.value("drops")+1);
        });
    "#;
    let scene = Scene::parse("value picks 0\nvalue drops 0").unwrap();
    let mut k = Kernel::with_epoch_ticks(&scene, 2);
    let mut rules = Rules::load(&js("edges.js", code)).unwrap();
    let mut step = |k: &mut Kernel, line: &str| {
        let input = Input::parse(line).unwrap();
        rules.run(k, &input).unwrap();
        k.step(input);
    };
    step(&mut k, "1:look");
    step(&mut k, "2:pick");
    let text = k.snapshot().to_text();
    for (next, picks, drops) in [("2:pick", 1., 0.), ("1:look", 1., 1.)] {
        let mut copy = Kernel::restore(&Snapshot::parse(&text).unwrap()).unwrap();
        step(&mut copy, next);
        let counts = &copy.structure().values;
        assert_eq!(
            (counts["picks"], counts["drops"]),
            (picks, drops),
            "{next} after {text}"
        );
    }
}

/// Refuse storage at declaration time, even without an obvious write
/// in the rule. A separate assignment check already catches ++count.
#[test]
fn the_declaration_alone_makes_a_mutable_outer_binding_invalid() {
    for keyword in ["let", "var"] {
        let source = format!("{keyword} amount = 3; rule('score', w => w.set('turns', amount));");
        let Err(err) = Rules::load(&js("outside.js", &source)) else {
            panic!("accepted a mutable {keyword} binding outside the rule")
        };
        let text = err.to_string();
        assert!(
            text.contains("outside.js") && text.contains("mutable outside state"),
            "{text}"
        );
    }
    let mut kernel = yard();
    play(
        &mut kernel,
        "const amount = 3; rule('score', w => w.set('turns', amount));",
        1,
    )
    .unwrap();
    assert_eq!(kernel.structure().values["turns"], 3.);
}

/// V8 strings are UTF-16. The UI limit and Backspace count Unicode scalars.
#[test]
fn one_backspace_deletes_a_non_bmp_character_across_a_saved_frame() {
    let mut rules = Rules::load(&js(
        "whole.js",
        r#"
        rule("whole", w => {
            const field = w.textField("line","Type",{x:0,y:0,width:140,height:24});
            if (field.submitted && field.text === "AZ") w.report("won");
        });
    "#,
    ))
    .unwrap();
    let mut k = Kernel::new(&Scene::parse("value answers 0").unwrap());
    let mut step = |k: &mut Kernel, line: &str| {
        let input = Input::parse(line).unwrap();
        rules.run(k, &input).unwrap();
        k.step(input);
    };
    step(&mut k, "1:pointer_click 1:text_0=65 1:text_1=128690");
    assert_eq!(k.structure().controls["line"].text.as_deref(), Some("A🚲"));
    let mut restored = Kernel::restore(&Snapshot::parse(&k.snapshot().to_text()).unwrap()).unwrap();
    for world in [&mut k, &mut restored] {
        step(world, "1:text_0=-1");
        assert_eq!(
            world.structure().controls["line"].text.as_deref(),
            Some("A")
        );
        step(world, "1:text_0=90 1:text_1=-2");
        assert_eq!(world.structure().outcome.as_ref().unwrap().result, "won");
    }
    assert_eq!(k.state_hash(), restored.state_hash());
}

#[test]
fn seeded_sound_rules_keep_order_and_leave_physics_unchanged() {
    let dir = work("sound_rules");
    std::fs::create_dir_all(&dir).unwrap();
    std::fs::write(
        dir.join("score.ts"),
        r#"
        rule("z_stop", w => {
            w.music(null);
            w.ambience(null, 0);
        });
        rule("a_play", w => {
            const { x, y, z } = w.input;
            const gain = Math.abs(y) % 1001 / 1000;
            const position: Vec3 = { x: x / 1000, y: y / 1000, z: z / 1000 };
            w.sound("bell");
            w.soundAt("hit", position, gain);
            w.music("theme", gain);
            w.ambience("rain", 1 - gain);
            if (!w.tick) {
                w.soundAt("hit", { x: -0.0005, y: 0.0005, z: 0.00049 });
                w.soundAt("hit", { x: -2147483.648, y: 2147483.647, z: 1.2346 }, 0.1235);
                w.music("theme");
                w.ambience("rain");
            }
        });
    "#,
    )
    .unwrap();
    let files = compile(&dir, &work("sound_rules_out")).unwrap();
    let mut rules = Rules::load(&files).unwrap();
    for seed in 1..=20_u32 {
        let mut state = seed;
        let mut next = || {
            state = state.wrapping_mul(1664525).wrapping_add(1013904223);
            state as i32
        };
        let (mut world, mut silent) = (yard(), yard());
        for tick in 0..10 {
            let (x, y, z) = (next(), next(), next());
            let input = Input::xyz(x, y, z);
            let cues = rules
                .run_with_sounds(&mut world, &input, |name| {
                    matches!(name, "bell" | "hit" | "theme" | "rain")
                })
                .unwrap();
            let gain = y.unsigned_abs() % 1001;
            let mut expected = vec![
                format!("sound {tick} bell"),
                format!("sound {tick} hit at {x} {y} {z} {gain}"),
                format!("sound {tick} theme music {gain}"),
                format!("sound {tick} rain ambience {}", 1000 - gain),
            ];
            if tick == 0 {
                expected.extend(
                    [
                        "sound 0 hit at -1 1 0 1000",
                        "sound 0 hit at -2147483648 2147483647 1235 124",
                        "sound 0 theme music 1000",
                        "sound 0 rain ambience 1000",
                    ]
                    .map(str::to_owned),
                );
            }
            expected.push(format!("sound {tick} - music 0"));
            expected.push(format!("sound {tick} - ambience 0"));
            assert_eq!(cues.len(), expected.len(), "seed {seed}, tick {tick}");
            for (cue, line) in cues.into_iter().zip(expected) {
                assert_eq!(cue.to_string(), line, "seed {seed}, tick {tick}");
                assert_eq!(script::Sound::parse(&line).unwrap(), cue);
            }
            silent.step(input.clone());
            world.step(input);
            assert_eq!(
                world.state_hash(),
                silent.state_hash(),
                "seed {seed}, tick {tick}"
            );
        }
    }
}

#[test]
fn invalid_cues_discard_every_rule_and_do_not_leak_into_a_retry() {
    let cases = [
        ("w.soundAt('missing', p)", "unknown sound"),
        ("w.music('missing', 0)", "unknown sound"),
        ("w.ambience('missing')", "unknown sound"),
        ("w.music('')", "lower-case name"),
        ("w.ambience('-')", "lower-case name"),
        ("w.music('bell\\nsound hit')", "lower-case name"),
        ("w.soundAt(null, p)", "lower-case name"),
        ("w.ambience(undefined)", "lower-case name"),
        ("w.soundAt('hit', null)", "needs"),
        ("w.soundAt('hit', {x: 1, y: 2})", "finite"),
        ("w.soundAt('hit', {x: '1', y: 2, z: 3})", "finite"),
        ("w.soundAt('hit', {x: NaN, y: 2, z: 3})", "finite"),
        ("w.soundAt('hit', {x: 0, y: -Infinity, z: 3})", "finite"),
        (
            "w.soundAt('hit', {x: 0, y: 0, z: -2147483.649})",
            "millimetres",
        ),
        (
            "w.soundAt('hit', {x: 2147483.648, y: 0, z: 3})",
            "millimetres",
        ),
        ("w.soundAt('hit', p, -0.00001)", "gain"),
        ("w.soundAt('hit', p, null)", "finite"),
        ("w.music('bell', 1.00001)", "gain"),
        ("w.ambience('bell', '0')", "finite"),
        ("w.ambience(null, Infinity)", "finite"),
        ("w.music(null, NaN)", "finite"),
        ("w.music('bell', 1, 0)", "too many"),
        (
            "try { w.music('bell', 2); } catch (e) {}",
            "command that cannot be read",
        ),
    ];
    let mut code = String::from(
        r#"
        rule("a", w => { w.set("turns", 9); w.sound("bell"); w.music(null); });
        rule("b", w => {
            const p = { x: 1, y: 0, z: 2 };
            switch (w.input.x) {
    "#,
    );
    for (i, (bad, _)) in cases.iter().enumerate() {
        code.push_str(&format!("case {i}: {bad}; break;\n"));
    }
    code.push_str("} w.ambience('bell', 0); });");
    let mut rules = Rules::load(&js("bad_cues.js", &code)).unwrap();
    let mut kernel = yard();
    let before = kernel.snapshot().to_text();
    let known = |name: &str| matches!(name, "hit" | "bell");
    for (i, (bad, expected)) in cases.iter().enumerate() {
        let input = Input::xyz(i as i32, 0, 0);
        let err = rules
            .run_with_sounds(&mut kernel, &input, known)
            .unwrap_err();
        assert!(err.to_string().contains(expected), "{bad}: {err}");
        assert_eq!(kernel.snapshot().to_text(), before, "{bad}");
    }
    let cues = rules
        .run_with_sounds(&mut kernel, &Input::xyz(-1, 0, 0), known)
        .unwrap();
    assert_eq!(kernel.structure().values["turns"], 9.);
    assert_eq!(
        cues.iter().map(ToString::to_string).collect::<Vec<_>>(),
        [
            "sound 0 bell",
            "sound 0 - music 0",
            "sound 0 bell ambience 0"
        ]
    );
}

#[test]
fn packed_poses_and_text_observations_commit_the_same_mixed_edits() {
    // At low body counts the numeric budget fills after the first few
    // calls. A later text call must still win, in the same rule or later.
    let script = r#"
        rule("arm", w => {
            const b=w.body(7);
            b.place(-0, 1.0000000596046448, -1.0000000596046448);
            b.turn(0, -0, 0, 1);
            w.set("n", -0);
            w.sound("bell");
            if (w.tick%2===0) {
                for (let i=0;i<5;i++){
                    b.place(i, i/3, i/11);
                    w.set("n",i+0.125);
                }
            }
        });
        rule("hand", w => {
            const b=w.body(7);
            if (w.tick%2===0) b.turn(0.13,0.2,-0.5,0.478);
            w.set("tiny",5e-324);
            w.sound("end");
        });
    "#;
    let files = js("poses.js", script);
    let mut fast = Rules::load(&files).unwrap();
    let mut text = Rules::load(&files).unwrap();
    let scene =
        Scene::parse("body 7 static ball 1 collision off\nvalue n 1\nvalue tiny 1\n").unwrap();
    let mut a = Kernel::new(&scene);
    let mut b = Kernel::new(&scene);
    let pad = Input::default();
    for tick in 0..24 {
        let hash = a.state_hash();
        if tick == 0 {
            assert!(
                fast.run_with_sounds(&mut a, &pad, |name| name == "bell")
                    .is_err()
            );
            assert_eq!(a.state_hash(), hash);
        }
        text.observe_next();
        let sounds = fast.run_with_sounds(&mut a, &pad, |_| true).unwrap();
        let other = text.run_with_sounds(&mut b, &pad, |_| true).unwrap();
        assert_eq!(sounds, other);
        assert!(fast.take_requests().is_none());
        let requests = text.take_requests().unwrap();
        assert_eq!(
            requests[0].commands[0],
            "place 7 0 1.0000000596046448 -1.0000000596046448"
        );
        assert_eq!(requests[0].commands[1], "turn 7 0 0 0 1");
        assert_eq!(requests[0].commands[2], "set n 0");
        assert_eq!(requests[1].commands.last().unwrap(), "sound end");
        assert_eq!(a.snapshot(), b.snapshot());
        assert_eq!(a.state_hash(), b.state_hash());
        assert_eq!(a.structure().values["tiny"].to_bits(), 1);
        assert_eq!(
            a.structure().values["n"].to_bits(),
            if tick % 2 == 0 { 4.125f64.to_bits() } else { 0 }
        );
        a.step(pad.clone());
        b.step(pad.clone());
    }
}

#[test]
fn repeated_column_counts_survive_a_failed_tick_and_a_mixed_command_tail() {
    // All three worlds have the same number of columns. A changed key
    // must reach this same VM even if the previous tick threw.
    let files = js(
        "column_order.js",
        r#"
        rule("hinge", w => {
            const name = w.bodies.length === 0 ? "west" : "east";
            const n = w.value(name);
            if (n < 0) throw new Error("blocked");
            if (w.bodies.length) {
                const b = w.body(1);
                // One body and one value allow eleven numerical fields.
                // Two placements leave three. The turn needs five so
                // goes through text. A set still fits after it.
                b.place(0, 0, 0);
                b.place(1, 2, 3);
                b.turn(0, 0, 1, 0);
            }
            w.set(name, n+1);
            w.set(name, n+2);
        });"#,
    );
    let mut vm = Rules::load(&files).unwrap();
    let mut a = Kernel::new(&Scene::parse("value west 7").unwrap());
    let mut bad =
        Kernel::new(&Scene::parse("body 1 static ball 1 collision off\nvalue east -1").unwrap());
    let mut b =
        Kernel::new(&Scene::parse("body 1 static ball 1 collision off\nvalue east 40").unwrap());
    let input = Input::default();
    vm.run(&mut a, &input).unwrap();
    assert_eq!(a.structure().values["west"], 9.0);
    vm.observe_next();
    let before = bad.snapshot();
    let err = vm.run(&mut bad, &input).unwrap_err();
    assert!(err.to_string().contains("blocked"), "{err}");
    assert!(vm.take_requests().is_none());
    assert_eq!(bad.snapshot(), before);
    vm.run(&mut b, &input).unwrap();
    assert_eq!(b.structure().values["east"], 42.0);
    assert_eq!(b.structure().bodies[0].position, [1., 2., 3.]);
    assert_eq!(b.structure().bodies[0].rotation, [0., 0., 1., 0.]);
    assert!(vm.take_requests().is_none());
    vm.observe_next();
    vm.run(&mut a, &input).unwrap();
    assert_eq!(a.structure().values["west"], 11.0);
    assert_eq!(
        vm.take_requests().unwrap()[0].commands,
        ["set west 10", "set west 11"]
    );
}
