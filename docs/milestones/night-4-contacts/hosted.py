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
    if re.findall(r"^[0-9a-f]{40}$", text, re.M) != [COMMITS[number]]:
        raise ValueError(f"{path} missing commit {COMMITS[number]}")
    names = re.findall(r"^##\[group\]Operating System\n(Ubuntu|Microsoft Windows|macOS)", text, re.M)
    if len(names) != 1:
        raise ValueError(f"{path} expected a single OS name")
    # Cargo writes its executable names to stderr. On the hosted runners
    # stdout from the previous test can end *after* the next name. Bound
    # the search first, then require this executable's own start and end.
    headers = list(re.finditer(r"^ *Running tests[/\\]haul\.rs \(.+\)$", text, re.M))
    if len(headers) != 1:
        raise ValueError(f"{path} expected a single delivery test executable")
    section = re.split(r"^ *(?:Running|Doc-tests) ", text[headers[0].end():], maxsplit=1, flags=re.M)[0]
    tests = [
        "pick_up_walk_ten_metres_share_the_load_and_set_it_down",
        "the_box_can_start_off_centre_on_its_rack",
        "the_team_lift_needs_both_people",
    ]
    if number == "8":
        tests.append("the_team_recovers_fractional_and_combined_starts")
    count = len(tests)
    starts = list(re.finditer(r"^running .*?$", section, re.M))
    if len(starts) != 1 or starts[0].group() != f"running {count} tests":
        raise ValueError(f"{path} missing or ambiguous start of delivery tests")
    data = section[starts[0].end():]
    passed = f"test result: ok. {count} passed; 0 failed; 0 ignored; 0 measured; 0 filtered out;"
    if (re.search(r"FAILED|SKIPPED|panicked|^error:", data, re.M)
            or re.findall(r"^test (\w+) \.\.\.", data, re.M) != tests
            or len(re.findall(r"^ok$", data, re.M)) != count
            or data.count("test result:") != 1
            or not re.search(r"^" + re.escape(passed) + r" finished in \d+(?:\.\d+)?s\n*\Z", data, re.M)):
        raise ValueError(f"{path} missing full delivery test")
    found = re.findall(r"^tick 2910 hash ([a-f0-9]{16})\nticks 0\.\.=2910 digest ([a-f0-9]{16})$", data, re.M)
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
