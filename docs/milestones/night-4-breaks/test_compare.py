"""Reject unrelated failures and changes to controls or evidence."""
from pathlib import Path
import shutil
import tempfile

from compare import HERE, SCRATCH, check

if not __debug__:
    raise SystemExit("Enable assertions")

lines = (HERE / "expected.txt").read_text().splitlines()
original = {parts[0]: parts[2:] if parts[1] == "earlier" else [] for parts in map(str.split, lines)}
target_root = SCRATCH.parents[1]
target_root.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=target_root) as room:
    target = Path(room) / "original"
    shutil.copytree(HERE / "original", target)
    mutations = [
        ("08", "0 ignored", "1 ignored", "ignored test"),
        ("03", "thread '", "worker '", "missing panic"),
        ("01", "    a_relative_target_survives", "    some_other_test", "unrelated failure"),
        ("14", "test result:", "could not compile\ntest result:", "build failure"),
        ("15", "test result:", "SKIPPED\ntest result:", "omitted renderer"),
        ("after", "a_relative_target_survives", "a_replacement_was_run", "changed control")
    ]
    for label, old, new, name in mutations:
        path = target / (label + ".txt")
        source = path.read_text()
        assert old in source
        path.write_text(source.replace(old, new))
        try:
            check(target, HERE / "original.txt", 111, original)
        except AssertionError:
            print("rejected", name)
        else:
            raise RuntimeError("missed " + name)
        finally:
            path.write_text(source)
    check(target, HERE / "original.txt", 111, original)

# The same test name and Cargo totals with a different cause also fail.
expected = {parts[0]: parts[2:] for parts in map(str.split, lines)}
with tempfile.TemporaryDirectory(dir=target_root) as room:
    target = Path(room) / "regression"
    shutil.copytree(HERE / "regression", target)
    path = target / "11.txt"
    source = path.read_text()
    first = source.index("assertion `left == right` failed: the queue")
    last = source.index("note: run", first)
    path.write_text(source[:first] + "missing world file\n" + source[last:])
    try:
        check(target, HERE / "regression.txt", 118, expected)
    except AssertionError as issue:
        assert "the queue and the printed verdicts disagree" in str(issue), issue
        print("rejected same test panic for a missing world")
    else:
        raise RuntimeError("counted the wrong panic as a catch")
