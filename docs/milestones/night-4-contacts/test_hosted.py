"""Attack a hosted delivery log locally. Supply an Ubuntu job log and round."""
from pathlib import Path
import re
import sys
import tempfile

import hosted


def test(number, path):
    text = path.read_text(encoding="utf-8-sig")
    pairs = hosted.expected(number)
    if hosted.check(number, path, pairs) != "Ubuntu":
        raise ValueError("use the Ubuntu log")
    blocks = re.findall(r"^.*?tick 2910 hash \w+\n.*?ticks 0\.\.=2910 digest \w+\n", text, re.M)
    # Cargo and the preceding test may interleave stderr and stdout.
    # Alter the delivery suite's own result, even if a film result is in between.
    count = 4 if number == "8" else 3
    match = re.search(r"tests/haul\.rs.*?running " + str(count) + r" tests\n.*?"
                      r"(test result: ok\. \d+ passed; 0 failed; "
                      r"0 ignored; 0 measured; 0 filtered out;)", text, re.S)
    first, last = match.span(1)
    start = text.index(f"running {count} tests", match.start())
    head = text[:first]
    other = "     Running tests/other.rs (target/other)\n"
    filtered = "test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 1 filtered out;"
    wrong = blocks[3].replace(blocks[3].split()[-1], "0"*16)
    bad = {
        "missing case": text.replace(blocks[-1], "", 1),
        "extra case": text.replace(blocks[1], blocks[1]*2, 1),
        "same count with duplicate pair": text.replace(blocks[2], blocks[3], 1),
        "right endpoint, wrong motion": text.replace(blocks[3], wrong, 1),
        "filtered tests": text[:match.start(1)] + filtered + text[match.end(1):],
        "wrong revision": text.replace(hosted.COMMITS[number], "0"*40),
        "missing OS": text.replace("##[group]Operating System", "other"),
        "missing test result": head,
        "moving the result to the next suite": head + other + text[first:],
        "next suite with same count": head + "test haul ... FAILED\n" + other
            + f"running {count} tests\n" + text[first:],
        "failure hidden by summary": head + "test haul ... FAILED\n" + text[first:],
        "panic hidden by summary": head + "thread 'test' panicked\n" + text[first:],
        "skipped test": head + "SKIPPED: no physics\n" + text[first:],
        "invalid trailer": text[:last] + " surprise" + text[last:],
        "wrong test count": text[:start] + text[start:].replace(f"running {count}", "running 0", 1),
        "repeated header": text[:start] + f"running {count} tests\n" + text[start:],
        "wrong test": text.replace("test the_box_can_start_off_centre", "test a_different_test"),
        "missing ok": head[:head.rindex("ok\n")] + head[head.rindex("ok\n")+3:] + text[first:],
        "17-digit digest": text.replace(blocks[-1], blocks[-1].rstrip() + "f\n", 1),
        "hash line with prefix": text.replace(blocks[-1], blocks[-1].replace("tick 2910 hash", "extra tick 2910 hash"), 1),
        "second revision": text + "\n" + "0"*40 + "\n",
    }
    with tempfile.TemporaryDirectory(dir="target") as folder:
        damaged = Path(folder)/"bad.txt"
        for name, changed in bad.items():
            if changed == text:
                raise ValueError(f"{name} did not change the log")
            damaged.write_text(changed)
            try:
                hosted.check(number, damaged, pairs)
            except ValueError:
                print(name, "rejected")
            else:
                raise ValueError(f"{name} was accepted")
    try:
        hosted.main(number, path, path, path)
    except ValueError as error:
        if "distinct log" not in str(error):
            raise
        print("three copies of the same OS rejected")
    else:
        raise ValueError("three copies were accepted")


if __name__ == "__main__":
    test(sys.argv[1], Path(sys.argv[2]))
