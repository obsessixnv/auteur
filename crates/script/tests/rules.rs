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
        rules.run(kernel, input).unwrap();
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
            .run(&mut kernel, Input::default())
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
    rules.run(&mut kernel, Input { x: 3, y: 0, z: -2 }).unwrap();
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
