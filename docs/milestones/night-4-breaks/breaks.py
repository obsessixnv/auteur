"""Run from the main checkout. All deliberate edits stay in an archive.

See README.md for preparing an independent target/night4/e4/repo.
The control runs use the union of the targets used in every experiment.
"""
from pathlib import Path
import collections
import os
import re
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / "target/night4/e4"
REPO = DIR / "repo"
BASE = "b01d547"
CASES = [
    # 01  Cap each torque component separately
    ("crates/kernel/src/ball_motor.rs", "ball_motor",
     "demand.clamp_length_max(self.max_torque * 0.99)",
     "demand.clamp(Vec3::splat(-self.max_torque * 0.99), Vec3::splat(self.max_torque * 0.99))"),
    # 02  Discard one held action on serialising the previous input
    ("crates/kernel/src/snapshot.rs", "capture values rules",
     "if !self.last.is_empty() {",
     "if self.last.iter().count() > 1 {"),
    # 03  Drop the last visible tick of every burst
    ("crates/kernel/src/effect.rs", "effects",
     "age <= self.kind.ticks()",
     "age < self.kind.ticks()"),
    # 04  Let a final good sample erase an earlier failure
    ("crates/judges/src/lib.rs", "judges",
     "v.measured += 1;",
     "v.measured += 1;\n            v.pass = true;"),
    # 05  Charge a gap between observations as one tick of foot motion
    ("crates/judges/src/lib.rs", "judges",
     "before_tick + 1 == tick",
     "before_tick < tick"),
    # 06  Transform normals like positions under unequal node scales
    ("crates/store/src/model/gltf.rs", "models",
     "n[i] /= size[i];",
     "n[i] *= size[i];"),
    # 07  Forget to check the depth of a joint anchor
    ("crates/store/src/skin.rs", "skins",
     "(first..3).any",
     "(first..2).any"),
    # 08  Treat a mutable top-level binding as constant
    ("crates/script/src/rule_check.mjs", "rules",
     "if (!(s.declarationList.flags & NodeFlags.Const)) reject(s, \"mutable outside state\");",
     "if (!s.declarationList) reject(s, \"mutable outside state\");"),
    # 09  Backspace a UTF-16 code unit instead of a character
    ("crates/script/src/prelude.js", "rules",
     "const chars = [...before];",
     "const chars = before.split(\"\");"),
    # 10  Allow changed pending evidence through the director decision
    ("crates/mcp/src/review/record.rs", "m4",
     "if id(&facts) != key {",
     "if id(&facts).len() != key.len() {"),
    # 11  Show the sample count in place of the worst tick
    ("crates/mcp/src/queue.rs", "m4",
     "\"worstTick\":v.worst_tick",
     "\"worstTick\":v.measured"),
    # 12  Drop the final spin component from delta detection
    ("crates/net/src/state.rs", "--lib",
     "for k in 0..13 {",
     "for k in 0..12 {"),
    # 13  Leave guests on the last scheduled sample
    ("crates/net/src/host.rs", "local",
     "&& !peer.states.sent(tick) {",
     "&& peer.states.sent(tick) {"),
    # 14  Allow movement before the first usable state is received
    ("crates/net/src/client.rs", "jitter",
     "if self.world.is_none() || self.newest.is_none() {",
     "if self.world.is_none() {"),
    # 15  Apply a positive rest translation to the skin
    ("crates/render/src/skin.rs", "--lib",
     "Mat4::from_translation(-Vec3::from_array(p))",
     "Mat4::from_translation(Vec3::from_array(p))"),
    # 16  Aim every burst up even on a side wall
    ("crates/render/src/effects.rs", "--lib",
     "let n = Vec3::from_array(e.normal).normalize();",
     "let n = Vec3::Y;"),
    # 17  Ignore the horizontal inset when fitting the caption
    ("crates/render/src/controls.rs", "--lib",
     "(f32::from(width) - 8.)",
     "f32::from(width)"),
    # 18  Start the audio a tick late
    ("crates/cli/src/highlight/soundtrack.rs", "--bin=eng",
     "source.next_if(|s| s.tick <= t)",
     "source.next_if(|s| s.tick < t)"),
    # 19  Reverse the vertical direction of the D-pad
    ("crates/cli/src/play/controller.rs", "--bin=eng",
     "self.hat[1] < 0 || y < -12000",
     "self.hat[1] > 0 || y < -12000"),
    # 20  Lose a tick of time to read the result in a highlight
    ("crates/cli/src/highlight.rs", "--bin=eng",
     "let from = (index + RATE + 1).saturating_sub(length);",
     "let from = (index + RATE).saturating_sub(length);"),
]


def targets(groups):
    tags = sorted(set(" ".join(groups).split()))
    return [arg for tag in tags for arg in ([tag] if tag.startswith("--") else ["--test", tag])]


def source(commit, name):
    f = REPO / name
    assert f.resolve() == f and f.is_relative_to(REPO) and f.stat().st_nlink == 1, name
    data = sp.check_output(["git", "show", f"{commit}:{name}"], cwd=ROOT)
    assert f.read_bytes() == data, name
    return f, data


def verify(commit):
    names = sp.check_output(
        ["git", "ls-tree", "-r", "--name-only", commit, "--",
         "crates", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml"],
        cwd=ROOT, text=True,
    ).splitlines()
    for name in names:
        source(commit, name)
    assert set((REPO / "crates").rglob("*")) >= {REPO / n for n in names if n.startswith("crates/")}
    assert not [p for p in (REPO / "crates").rglob("*") if p.is_file()
                and str(p.relative_to(REPO)) not in names], "unexpected engine source"
    for name, _, old, new in CASES:
        f, data = source(commit, name)
        assert data.count(old.encode()) == 1 and old != new
        assert data == sp.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
    print(len(names), "engine, test and build files matched", commit, flush=True)


def run(directory, label, selection):
    command = ["cargo", "test", "--workspace", "--locked", "--no-fail-fast",
               *selection, "--", "--nocapture", "--test-threads=1"]
    log = directory / (label + ".log")
    print(label, " ".join(command), flush=True)
    with log.open("w") as stream:
        r = sp.run(command, cwd=REPO, stdout=stream, stderr=sp.STDOUT, timeout=900)
    txt = log.read_text()
    assert "could not compile" not in txt and "SKIPPED" not in txt, log
    totals = re.findall(r"^test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored; "
                        r"(\d+) measured; (\d+) filtered out", txt, re.M)
    assert totals, log
    passed, failed, ignored, measured, filtered = (sum(map(int, col)) for col in zip(*totals))
    assert not (ignored or measured or filtered), log
    tests = collections.Counter(re.findall(r"^test (\S+) \.\.\.", txt, re.M))
    assert sum(tests.values()) == passed + failed > 0, log
    names = []
    for group in re.findall(r"^failures:\n((?:    \S+\n)+)", txt, re.M):
        names.extend(group.split())
    assert len(names) == failed and all(t in tests for t in names), log
    assert r.returncode == (101 if names else 0), log
    print(label, "exit", r.returncode, "passed", passed, "failed", failed, *names, flush=True)
    return tests, names


def main():
    if not __debug__ or REPO.resolve() != REPO or (REPO / ".git").exists():
        raise SystemExit("Use an isolated archive and enable Python assertions")
    os.environ["CARGO_TARGET_DIR"] = str(REPO / "target")
    commit = sys.argv[1] if len(sys.argv) > 1 else BASE
    assert re.fullmatch("[a-f0-9]{7,40}", commit)
    directory = DIR / commit
    directory.mkdir(exist_ok=True)
    assert len(CASES) == len(set(CASES)) == 20
    verify(commit)
    all_targets = targets(row[1] for row in CASES)
    clean, failures = run(directory, "before", all_targets)
    assert not failures
    missed = []
    for i, (name, selection, old, new) in enumerate(CASES, 1):
        path, data = source(commit, name)
        try:
            path.write_bytes(data.replace(old.encode(), new.encode()))
            tests, failures = run(directory, f"{i:02}", targets([selection]))
            assert not (tests - clean), tests - clean
            if not failures:
                missed.append(i)
        finally:
            path.write_bytes(data)
            source(commit, name)
    verify(commit)
    end, failures = run(directory, "after", all_targets)
    assert not failures and clean == end
    print("Detected", len(CASES) - len(missed), "of", len(CASES), "missed", missed)
    if missed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
