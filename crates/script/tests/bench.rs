//! Measurements for the choice of script runtime (decision 0006).
//! Run with: cargo test -p script --test bench -- --ignored --nocapture

use kernel::{Input, Kernel, Scene};
use script::{Engine, Rules};
use std::time::Instant;

fn chaos() -> Scene {
    Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap()
}

/// Rule sets, from nothing to far more script than a tick should hold.
fn cases() -> Vec<(&'static str, String)> {
    let one =
        "rule('one', w => { const b = w.body(10); if (b.position.y < -100) b.push(0, 1, 0); });";
    let push = "rule('push', w => { w.body(10).push(0.001, 0, 0); });";
    let all = "rule('all', w => { let s = 0; for (const b of w.bodies) { const p = b.position, v = b.velocity; s += p.x * v.x + p.y * v.y + p.z * v.z; } if (s > 1e30) w.body(10).push(0, 1, 0); });";
    let many: String = (0..100)
        .map(|i| format!("rule('r{i:03}', w => {{ const b = w.body({}); if (b && b.position.y < -100) b.push(0, 1, 0); }});\n", 100 + i))
        .collect();
    let math = "rule('math', w => { let s = 0; for (let i = 1; i <= 20000; i++) { s += Math.sin(i * 0.001) * Math.sqrt(i) / (1 + (i % 7)); } if (s > 1e30) w.body(10).push(0, 1, 0); });";
    vec![
        ("1 rule, reads 1 body", one.to_string()),
        ("1 rule, pushes 1 body", push.to_string()),
        ("1 rule, reads all 123 bodies", all.to_string()),
        ("100 rules, each reads 1 body", many),
        ("1 rule, 20 000 steps of math", math.to_string()),
    ]
}

fn median(mut v: Vec<f64>) -> f64 {
    v.sort_by(f64::total_cmp);
    v[v.len() / 2]
}

#[test]
#[ignore]
fn runtimes() {
    // The cost of a tick of physics, to compare with.
    let mut kernel = Kernel::new(&chaos());
    let start = Instant::now();
    for _ in 0..600 {
        kernel.step(Input::default());
    }
    println!(
        "physics alone: {:.0} us per tick (first 600 ticks)",
        start.elapsed().as_secs_f64() * 1e6 / 600.0
    );

    for engine in Engine::ALL {
        let start = Instant::now();
        let first = Rules::load(engine, &[]).unwrap();
        println!(
            "{}: first context in this process {:.2} ms",
            engine.name(),
            start.elapsed().as_secs_f64() * 1e3
        );
        drop(first);
    }
    println!();
    println!(
        "{:<32} {:>8} {:>12} {:>12} {:>12}",
        "rules", "runtime", "load ms", "first us", "tick us"
    );
    for (name, js) in cases() {
        let files = vec![("bench.js".to_string(), js)];
        for engine in Engine::ALL {
            let loads: Vec<f64> = (0..20)
                .map(|_| {
                    let start = Instant::now();
                    let rules = Rules::load(engine, &files).unwrap();
                    let took = start.elapsed().as_secs_f64() * 1e3;
                    drop(rules);
                    took
                })
                .collect();
            let mut rules = Rules::load(engine, &files).unwrap();
            let mut kernel = Kernel::new(&chaos());
            let mut times = Vec::new();
            for _ in 0..2000 {
                let start = Instant::now();
                rules.run(&mut kernel, Input::default()).unwrap();
                times.push(start.elapsed().as_secs_f64() * 1e6);
            }
            let first = times[0];
            println!(
                "{:<32} {:>8} {:>12.3} {:>12.1} {:>12.2}",
                name,
                engine.name(),
                median(loads),
                first,
                median(times.split_off(1000))
            );
        }
    }
}
