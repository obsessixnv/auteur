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
    match = re.search(r"tests/haul\.rs.*?(test result: ok\. \d+ passed; 0 failed; "
                      r"0 ignored; 0 measured; 0 filtered out;)", text, re.S)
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
        "missing test result": text[:match.start(1)],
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
