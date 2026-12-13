"""Replay the 13 Night 3 mutations against 8d3b7ed in a disposable archive.

Use git archive 8d3b7ed in target/night4/e3/current-mut/repo and install
the usual local rule compiler there. Run this script from the real checkout.
Each failure has to reproduce the original named test, with green controls.
"""
import ast
from pathlib import Path
import re
import subprocess as sp
import os

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / "target/night4/e3/current-mut"
REPO = DIR / "repo"
BEFORE = "8d3b7ed"
ALL = ["--lib", "--bin=eng"] + [
    part for suite in "judges rules m5 link render film play".split() for part in ("--test", suite)
]


ADDITIONAL = {
    "i": {"without_the_drive_the_same_director_checks_detect_a_dropped_handle"},
    "t": {"rules_can_create_and_measure_a_capsule"},
    "k": {
        "a_sound_is_published_only_after_the_entire_tick_is_valid",
        "broken_controls_cannot_leave_partial_ui_or_overlapping_focus",
        "spins_accumulate_after_stop_without_changing_a_pose_or_resetting_the_judges",
    },
    "l": {
        "clients_show_the_hosts_world_and_cannot_change_it",
        "on_a_perfect_link_the_prediction_is_exact",
        "three_clients_at_100_ms_each_way",
        "three_clients_at_40_ms_each_way",
    },
}


def cases():
    report = (ROOT / "docs/milestones/night-3-mutations.txt").read_text()
    for block in report.strip().split("\n\n")[1:]:
        desc, minus, plus, *test = block.splitlines()
        key, name = desc.split()
        assert minus.startswith("- ") and plus.startswith("+ ")
        old, new = map(ast.literal_eval, (minus[2:], plus[2:]))
        if key == "k":
            # The success value now contains the sounds emitted by the rule.
            new = new.replace("return Ok(())", "return Ok(Vec::new())")
        if key == "p":
            # Drawn now also tracks model and roughness. Ignore only colour again.
            old = "if drawn == desired {"
            new = "if (Drawn { colour: desired.colour, ..drawn }) == desired {"
        command = test[0].split()
        assert command[2:7] == ["cargo", "test", "--workspace", "--locked", "--no-fail-fast"]
        targets = command[7:command.index("--")]
        expect = {s.split()[1] for s in test if s.startswith("    test ") and s.endswith("FAILED")}
        assert targets and expect
        # The suite grew since c294030. Require the extra regressions too.
        expect.update(ADDITIONAL.get(key, ()))
        yield key, name, old, new, targets, expect


def run(tag, targets, expected):
    cmd = ["cargo", "test", "--workspace", "--locked", "--no-fail-fast", *targets,
           "--", "--nocapture", "--test-threads=1"]
    log = DIR / "logs" / (tag + ".log")
    with log.open("w") as stream:
        result = sp.run(cmd, cwd=REPO, stdout=stream, stderr=sp.STDOUT, timeout=900)
    txt = log.read_text()
    totals = re.findall(r"^test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored", txt, re.M)
    assert totals and "could not compile" not in txt and "SKIPPED" not in txt, log
    passed, failed, ignored = (sum(map(int, col)) for col in zip(*totals))
    observed = set()
    for block in re.findall(r"^failures:\n((?:    \S+\n)+)", txt, re.M):
        observed.update(block.split())
    print(tag, *targets, "=>", result.returncode, "passed", passed,
          "failed", failed, "ignored", ignored, *sorted(observed), flush=True)
    assert passed and not ignored and observed == expected, (log, expected ^ observed)
    assert (result.returncode == 101 and failed == len(expected)) if expected else (
        result.returncode == 0 and failed == 0
    ), log
    if not expected:
        listed = re.findall(r"^test (\S+) \.\.\.", txt, re.M)
        assert len(listed) == passed == 87, log
        names = set(listed)
        assert set.union(*(c[-1] for c in cases())) <= names
        return sorted(listed)


def original(name):
    path = REPO / name
    assert path.resolve() == path and path.is_relative_to(REPO) and path.stat().st_nlink == 1
    data = sp.check_output(["git", "show", f"{BEFORE}:{name}"], cwd=ROOT)
    assert path.read_bytes() == data, name
    return path, data


def sources():
    files = sp.check_output(
        ["git", "ls-tree", "-r", "--name-only", BEFORE, "--", "crates",
         "Cargo.toml", "Cargo.lock", "rust-toolchain.toml"], cwd=ROOT, text=True,
    ).splitlines()
    for name in files:
        original(name)
    print(len(files), "source, test and build files matched", BEFORE, flush=True)


def main():
    if not __debug__ or REPO.resolve() != REPO or (REPO / ".git").exists():
        raise SystemExit("Use an isolated archive and enable Python assertions")
    os.environ["CARGO_TARGET_DIR"] = str(REPO / "target")
    (DIR / "logs").mkdir(exist_ok=True)
    entries = list(cases())
    assert "".join(c[0] for c in entries) == "ijklmnopqrstu"
    for _, name, old, _, _, _ in entries:
        _, data = original(name)
        assert data.decode().count(old) == 1
    print("Source", BEFORE, "cargo test --workspace --locked --no-fail-fast [targets] -- --nocapture --test-threads=1")
    sources()
    clean = run("clean", ALL, set())
    discrepancies = []
    for key, name, old, new, targets, expected in entries:
        path, data = original(name)
        try:
            path.write_bytes(data.replace(old.encode(), new.encode()))
            run(key, targets, expected)
        except AssertionError as issue:
            discrepancies.append((key, issue))
        finally:
            path.write_bytes(data)
            original(name)
    sources()
    restored = run("restored", ALL, set())
    assert clean == restored
    assert not discrepancies, discrepancies
    print(len(entries), "independent faults caught by the original named tests")


if __name__ == "__main__":
    main()
