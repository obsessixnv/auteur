//! Do the math functions of a runtime give the same bits on every machine?
//!
//! A rule may call `Math.sin` and the like. If a runtime hands those calls to
//! the C library of the system, the last bit of a result can differ between
//! systems, and with it the world. This test hashes the raw bits of 240 000
//! results and compares the hash with the one recorded on the development
//! machine (Linux x86-64). CI runs it on three systems.

use script::{Engine, probe};

const PROBE: &str = r#"
(() => {
  const view = new DataView(new ArrayBuffer(8));
  const PRIME = 0x100000001b3n, MASK = (1n << 64n) - 1n;
  let hash = 0xcbf29ce484222325n;
  const add = (x) => {
    view.setFloat64(0, x);
    hash = ((hash ^ view.getBigUint64(0)) * PRIME) & MASK;
  };
  for (let i = 1; i <= 20000; i++) {
    const x = i * 0.37 - 3000.1;
    add(Math.sin(x)); add(Math.cos(x)); add(Math.tan(x));
    add(Math.exp(x * 0.01)); add(Math.log(i * 0.731));
    add(Math.pow(1.0001 + i * 1e-4, x * 0.01));
    add(Math.atan2(x, i)); add(Math.sqrt(i * 0.3)); add(Math.cbrt(x));
    add(Math.sinh(x * 0.001)); add(Math.asin((i % 2000) / 2000)); add(Math.hypot(x, i));
  }
  return hash.toString(16);
})()
"#;

/// Recorded on Linux x86-64.
const RECORDED: [(Engine, &str); 2] = [
    (Engine::V8, "1dbc80662b4ce7be"),
    (Engine::QuickJs, "f767ff5b56253c98"),
];

#[test]
fn math_functions_give_the_recorded_bits() {
    let mut failed = Vec::new();
    for (engine, recorded) in RECORDED {
        let got = probe(engine, PROBE).unwrap();
        println!("math bits {}: {got}", engine.name());
        if got != recorded {
            failed.push(format!("{}: got {got}, recorded {recorded}", engine.name()));
        }
    }
    assert!(failed.is_empty(), "{failed:?}");
}
