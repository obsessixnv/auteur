"""Check the actual failing tests in both rounds, including the green controls."""
from collections import Counter
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SCRATCH = HERE.parents[2] / "target/night4/e4"
PASSES = [("original", "b01d547", 111), ("regression", "4d07ca9", 118)]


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
        for test in wanted:
            assert f"thread '{test}'" in text and names[test] == 1, (label, test)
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


if __name__ == "__main__":
    main()
