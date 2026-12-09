//! Do the math functions of a runtime give the same bits on every machine?
//!
//! A rule may call `Math.sin` and the like. If a runtime hands those calls to
//! the C library of the system, the last bit of a result can differ between
//! systems, and with it the world. For each function this test hashes the raw
//! bits of 20 000 results and compares the hash with the one recorded on the
//! development machine (Linux x86-64, glibc 2.42).
//!
//! It fails on other systems, for both runtimes: see decision 0006. It is
//! ignored in the normal test run and run by CI in a step of its own, so the
//! list of functions that differ is in every CI log.
//! Run with: cargo test -p script --test math -- --ignored --nocapture

use script::{Engine, probe};

const PROBE: &str = r#"
(() => {
  const view = new DataView(new ArrayBuffer(8));
  const PRIME = 0x100000001b3n, MASK = (1n << 64n) - 1n;
  const functions = {
    sin: (x, i) => Math.sin(x), cos: (x, i) => Math.cos(x), tan: (x, i) => Math.tan(x),
    asin: (x, i) => Math.asin((i % 2000) / 1000 - 1), acos: (x, i) => Math.acos((i % 2000) / 1000 - 1),
    atan: (x, i) => Math.atan(x), atan2: (x, i) => Math.atan2(x, i),
    sinh: (x, i) => Math.sinh(x * 0.001), cosh: (x, i) => Math.cosh(x * 0.001), tanh: (x, i) => Math.tanh(x * 0.001),
    asinh: (x, i) => Math.asinh(x), acosh: (x, i) => Math.acosh(i * 0.37), atanh: (x, i) => Math.atanh((i % 2000) / 1001 - 0.999),
    exp: (x, i) => Math.exp(x * 0.01), expm1: (x, i) => Math.expm1(x * 0.0001),
    log: (x, i) => Math.log(i * 0.731), log1p: (x, i) => Math.log1p(i * 0.0001), log2: (x, i) => Math.log2(i * 0.731), log10: (x, i) => Math.log10(i * 0.731),
    pow: (x, i) => Math.pow(1.0001 + i * 1e-4, x * 0.01), sqrt: (x, i) => Math.sqrt(i * 0.3),
    cbrt: (x, i) => Math.cbrt(x), hypot: (x, i) => Math.hypot(x, i),
  };
  const lines = [];
  for (const [name, f] of Object.entries(functions)) {
    let hash = 0xcbf29ce484222325n;
    for (let i = 1; i <= 20000; i++) {
      view.setFloat64(0, f(i * 0.37 - 3000.1, i));
      hash = ((hash ^ view.getBigUint64(0)) * PRIME) & MASK;
    }
    lines.push(name + " " + hash.toString(16));
  }
  return lines.join("\n");
})()
"#;

/// Recorded on the development machine, one `function hash` per line.
const RECORDED: [(Engine, &str); 2] = [
    (Engine::V8, include_str!("math_v8.txt")),
    (Engine::QuickJs, include_str!("math_quickjs.txt")),
];

#[test]
#[ignore]
fn math_functions_give_the_recorded_bits() {
    let mut failed = false;
    for (engine, recorded) in RECORDED {
        let got = probe(engine, PROBE).unwrap();
        if std::env::var_os("ENG_RECORD_MATH").is_some() {
            let file = format!("tests/math_{}.txt", engine.name());
            std::fs::write(file, format!("{got}\n")).unwrap();
            continue;
        }
        let differ: Vec<&str> = (got.lines().zip(recorded.lines()))
            .filter(|(g, r)| g != r)
            .map(|(g, _)| g.split(' ').next().unwrap())
            .collect();
        println!(
            "math bits {}: {} of {} functions differ from the recorded bits: {}",
            engine.name(),
            differ.len(),
            got.lines().count(),
            differ.join(" ")
        );
        failed |= !differ.is_empty();
    }
    assert!(!failed, "math functions differ from the recorded bits");
}
