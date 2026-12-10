//! The math functions of rules give the same bits on every machine.
//!
//! V8's own `Math.tanh` and `Math.pow` do not, and the C library's functions
//! do not (decision 0006), so rules get the host's, from the `libm` crate.
//! For each function this test hashes the raw, unrounded bits of 20 000
//! results and compares the hash with the one recorded on the development
//! machine (Linux x86-64). CI runs it on Linux, Windows and macOS ARM64.
//!
//! To record again: ENG_RECORD_MATH=1 cargo test -p script --test math

use script::{compile, probe};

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
    cbrt: (x, i) => Math.cbrt(x), hypot: (x, i) => Math.hypot(x, i), hypot3: (x, i) => Math.hypot(x, i, 0.5),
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
const RECORDED: &str = include_str!("math_bits.txt");

#[test]
fn math_functions_give_the_recorded_bits_on_every_machine() {
    let got = probe(PROBE).unwrap();
    if std::env::var_os("ENG_RECORD_MATH").is_some() {
        std::fs::write("tests/math_bits.txt", format!("{got}\n")).unwrap();
        return;
    }
    let names: Vec<&str> = got.lines().map(|l| l.split(' ').next().unwrap()).collect();
    assert_eq!(names.len(), 24);
    assert!(names.contains(&"tanh") && names.contains(&"pow"));
    let differ: Vec<&str> = (got.lines().zip(RECORDED.lines()))
        .filter(|(g, r)| g != r)
        .map(|(g, _)| g.split(' ').next().unwrap())
        .collect();
    println!(
        "math bits: {} of {} functions differ from the recorded bits: {}",
        differ.len(),
        names.len(),
        differ.join(" ")
    );
    assert!(differ.is_empty() && got.lines().count() == RECORDED.lines().count());
}

/// Which functions of `Math` are still the engine's own: only those that are
/// exact by definition. A function of the host has no name, one of V8 has. If
/// a later V8 adds a function to `Math`, it shows up here.
#[test]
fn only_exact_math_functions_are_the_engines_own() {
    let own = probe(
        "Object.getOwnPropertyNames(Math).filter(n => typeof Math[n] === 'function' && Math[n].name !== '').sort().join(' ')",
    )
    .unwrap();
    // All of these are exact: IEEE operations, rounding, integer work.
    assert_eq!(
        own,
        "abs ceil clz32 f16round floor fround imul max min round sign sqrt sumPrecise trunc"
    );
}

#[test]
fn the_hosts_math_keeps_javascripts_edge_cases() {
    let cases = [
        ("String(Math.pow(1, NaN))", "NaN"),
        ("String(Math.pow(-1, Infinity))", "NaN"),
        ("String(Math.pow(2, 10))", "1024"),
        ("String(Math.pow(-8, 1 / 3))", "NaN"),
        ("String(Math.pow(0, 0))", "1"),
        ("String(Math.hypot())", "0"),
        ("String(Math.hypot(3, 4))", "5"),
        ("String(Math.hypot(NaN, Infinity))", "Infinity"),
        ("String(Math.hypot(1, NaN))", "NaN"),
        ("String(Math.sin('0'))", "0"),
        ("String(Object.is(Math.sin(-0), -0))", "true"),
        ("typeof globalThis.__math", "undefined"),
    ];
    for (js, want) in cases {
        assert_eq!(probe(js).unwrap(), want, "{js}");
    }
}

/// `a ** b` cannot be replaced at run time, so the compile step must turn it
/// into `Math.pow(a, b)`.
#[test]
fn the_power_operator_goes_through_the_hosts_pow() {
    let dir = std::path::Path::new(env!("CARGO_TARGET_TMPDIR")).join("math_power");
    std::fs::create_dir_all(&dir).unwrap();
    std::fs::write(
        dir.join("power.ts"),
        "rule(\"power\", (world) => {\n  let x = world.tick ** 0.37;\n  x **= 1.5;\n  world.body(10)?.push(x, 0, 0);\n});\n",
    )
    .unwrap();
    let files = compile(&dir, &dir.join("work")).unwrap();
    let js = &files[0].1;
    assert!(!js.contains("**"), "{js}");
    assert_eq!(js.matches("Math.pow(").count(), 2, "{js}");
}
