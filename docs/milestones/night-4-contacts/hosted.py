"""Compare the CLI test outputs in three *local* CI logs with the filed sweeps.

python3 -B hosted.py 8 target/.../ubuntu.txt target/.../windows.txt target/.../macos.txt
"""
from collections import Counter
import hashlib
from pathlib import Path
import re
import sys

sys.path.insert(0, "scenes/body")
import rack

HERE = Path(__file__).parent
COMMITS = {"7": rack.ROUND_SEVEN, "8": "528832908b8c70c4b3e68fe163ae55682da54ebf"}


def expected(number):
    grid = number == "8"
    source = HERE if grid else HERE.parent / "night-4-rack"
    trials = rack.read_trials(source/"trial.txt", grid=grid)
    cases = [("floor", f) for f in (0, -1, 1)]
    cases.extend(("box", x) for x in (11, 20, -20, 22, -22, -6, 6, 17))
    if grid:
        cases.extend(("both", x) for x in ((-13, 0), (-44, -1), (-13, 1)))
    return Counter(trials[n, axis, offset] for n in rack.NAMES for axis, offset in cases)


def check(number, path, pairs):
    text = path.read_text(encoding="utf-8-sig")
    text = re.sub(r"^\d{4}-\d\d-\d\dT[0-9:.]+Z ", "", text, flags=re.M)
    if COMMITS[number] not in text.splitlines():
        raise ValueError(f"{path} missing commit {COMMITS[number]}")
    names = re.findall(r"^##\[group\]Operating System\n(Ubuntu|Microsoft Windows|macOS)", text, re.M)
    if len(names) != 1:
        raise ValueError(f"{path} expected a single OS name")
    blocks = re.findall(r"^\s*Running tests[/\\]haul\.rs .*?\n(.*?)^test result: (.+?)$", text, re.S | re.M)
    count = 4 if number == "8" else 3
    passed = f"ok. {count} passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;"
    if len(blocks) != 1 or not blocks[0][1].startswith(passed):
        raise ValueError(f"{path} missing full delivery test")
    data = blocks[0][0]
    found = re.findall(r"tick 2910 hash ([a-f0-9]{16})\nticks 0\.\.=2910 digest ([a-f0-9]{16})", data)
    if (Counter(found) != pairs or data.count("tick 2910 hash") != sum(pairs.values())
            or data.count("ticks 0..=2910 digest") != sum(pairs.values())):
        raise ValueError(f"{path} delivery digests differ")
    return names[0]


def main(number, *paths):
    pairs = expected(number)
    rows = "".join(f"{h} {d}\n" for h, d in sorted(pairs.elements()))
    print("Source", COMMITS[number])
    print("SHA-256 of sorted final hashes and motion digests", hashlib.sha256(rows.encode()).hexdigest())
    systems = Counter()
    for path in map(Path, paths):
        system = check(number, path, pairs)
        systems[system] += 1
        print(system, path.stem, sum(pairs.values()), "matched")
    if systems != Counter(("Ubuntu", "Microsoft Windows", "macOS")):
        raise ValueError("need a distinct log for each of the three systems")


if __name__ == "__main__":
    main(*sys.argv[1:])
