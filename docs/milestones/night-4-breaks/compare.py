"""Check the actual failing tests in both rounds, including the green controls."""
from collections import Counter
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SCRATCH = HERE.parents[2] / "target/night4/e4"
PASSES = [("original", "b01d547", 111), ("regression", "4d07ca9", 118)]


# Match specific diagnostics inside the named panic. A missing file, a timeout
# or a different assertion in that same test is not a detection.
DETAILS = {
    "01": [("actual.into_iter().zip(goal)", "(a - b).abs() < 0.001"),
           ("[(3, 10.288382)]",)],
    "02": [("2:pick after eng-snapshot 1", "left: (2.0, 0.0)", "right: (1.0, 0.0)")],
    "03": [("guest 0 at 64", "left: [(43, 21)]", "right: [(22, 42), (43, 21)]"),
           ("left: 15797403609985061227", "right: 5662156828789606669"),
           ("effects.rs:73:", "left: true", "right: false")],
    "04": [("the hand missed at 381: pass contact_distance", "worst 0.1200 m at tick 381")],
    "05": [("pass foot_sliding", "at tick 12", "measured at 1 of 2 ticks")],
    "06": [("triangle [0, 1, 2]", "dot -2.68328")],
    "07": [("accepted -0.015 m depth error at joint 40",)],
    "08": [("accepted a mutable let binding outside the rule",)],
    "09": [('value: "invalid text character"',)],
    "10": [("assertion failed: !refused.status.success()",)],
    "11": [("the queue and the printed verdicts disagree",
            "left: [300, 300, 300, 300, 300, 299, 270, 270, 270, 270, 270, 269, 270, 270, 270, 270, 270, 269]",
            "right: [301, 301, 301, 301, 301, 302, 331, 331, 523, 523, 331, 332, 331, 331, 333, 333, 331, 332]")],
    "12": [("state.rs:264:", "angular_velocity: [1.0, 2.0, 3.0]",
            "angular_velocity: [1.0, 2.0, 4.0]")],
    "13": [("local.rs:106:", "Any { .. }")],
    "14": [('loading sent ["in 1@0 1 1 0 0"] on 4',)],
    "15": [("w_axis: Vec4(0.0, 1.28", "w_axis: Vec4(-0.0, -1.28")],
    "16": [("Dust at 2.02523", "then 2.04908")],
    "17": [("left: None", "right: Some((12, 11))")],
    "18": [("left: [0, 0, 32767]", "right: [30000, 32767, 32767]")],
    "19": [("left: [-1, 0, 0]", "right: [-1, 0, -1]")],
    "20": [("highlight.rs:256:", "left: 310", "right: 311")],
}


def causes(text, label, wanted):
    panics = re.findall(r"^thread '([^']+)'(?: \(\d+\))? panicked at (.*?)(?=^thread '|^note:|^FAILED$|^test |^failures:|\Z)",
                        text, re.M | re.S)
    assert Counter(name for name, _ in panics if name != "<unnamed>") == Counter(wanted), label
    workers = [body for name, body in panics if name == "<unnamed>"]
    if label == "13":
        # The parent observes a failed join. The underlying failure has to
        # be in the peer's final-state check, on the odd tick.
        assert workers and all("missing final host state at tick 7" in s for s in workers)
    else:
        assert not workers
    if not wanted:
        return
    for name, markers in zip(wanted, DETAILS[label], strict=True):
        body, = (body for who, body in panics if who == name)
        for marker in markers:
            assert marker in body, (label, name, marker)


def check(directory, summary, count, failures, extension=".txt"):
    lines = summary.read_text().splitlines()
    labels = ["before", *failures, "after"]
    assert len(lines) == 2 * len(labels) + 3
    assert lines[0] == lines[-4] and "files matched" in lines[0]
    executed = {}
    seen = 0
    for label in labels:
        command, = (s for s in lines if s.startswith(label + " cargo "))
        assert command.endswith(" -- --nocapture --test-threads=1")
        text = (directory / (label + extension)).read_text()
        assert "SKIPPED" not in text and "could not compile" not in text
        names = Counter(re.findall(r"^test (\S+) \.\.\.", text, re.M))
        results = re.findall(r"^test result: \w+\. (\d+) passed; (\d+) failed; "
                             r"0 ignored; 0 measured; 0 filtered out;", text, re.M)
        assert results and len(results) == text.count("test result:"), label
        ok, bad = (sum(map(int, col)) for col in zip(*results))
        assert ok + bad == sum(names.values()) and names
        executed[label] = names
        wanted = failures.get(label, [])
        actual = []
        for block in re.findall(r"^failures:\n((?:    \S+\n)+)", text, re.M):
            actual.extend(block.split())
        assert sorted(actual) == sorted(wanted) and bad == len(wanted), (label, wanted, actual)
        causes(text, label, wanted)
        assert all(names[test] == 1 for test in wanted)
        rc = 101 if bad else 0
        status = f"{label} exit {rc} passed {ok} failed {bad}"
        assert " ".join([status, *actual]) in lines
        seen += bool(bad)
    assert sum(executed["before"].values()) == count
    assert executed["before"] == executed["after"]
    assert all(not (subset - executed["before"]) for subset in executed.values())
    missed = [int(i) for i in failures if not failures[i]]
    assert lines[-1] == f"Detected {seen} of 20 missed {missed}"
    print(summary.stem, f"{count} green before and after, {seen}/20 detected, missed {missed}")
    return executed


def archive():
    # Keep outputs readable without copying machine-specific checkout paths.
    for title, commit, _ in PASSES:
        folder = HERE / title
        folder.mkdir(exist_ok=True)
        for label in ["before", *(f"{n:02}" for n in range(1,21)), "after"]:
            text = (SCRATCH / commit / (label + ".log")).read_text()
            text = text.replace(str(SCRATCH.parents[2]), "<checkout>")
            out = "\n".join(line.rstrip() for line in text.splitlines()).strip() + "\n"
            (folder / (label + ".txt")).write_text(out)
        (HERE / (title + ".txt")).write_bytes((SCRATCH / (title + ".txt")).read_bytes())


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    if sys.argv[1:] not in ([], ["--archive"], ["--scratch"]):
        raise SystemExit("use --scratch for a fresh run or --archive to save it")
    direct = sys.argv[1:] == ["--scratch"]
    if sys.argv[1:] == ["--archive"]:
        archive()
    old, new = {}, {}
    for line in (HERE / "expected.txt").read_text().splitlines():
        key, when, *tests = line.split()
        assert key not in new and tests and when in ("earlier", "added")
        old[key] = tests if when == "earlier" else []
        new[key] = tests
    assert list(new) == [f"{i:02}" for i in range(1,21)]
    earlier, later = [
        check(SCRATCH / commit, SCRATCH / (title + ".txt"), n, targets, ".log")
        if direct else check(HERE / title, HERE / (title + ".txt"), n, targets)
        for (title, commit, n), targets in zip(PASSES, [old, new], strict=True)
    ]
    for label in earlier:
        assert not (earlier[label] - later[label]), label
    assert all(new.values()) and sum(map(len, new.values())) == 23
    print("All 23 expected failures reproduced, including all 15 from the original suite")
    print("Panic diagnostics matched for all 38 original and repeated failures")


if __name__ == "__main__":
    main()
