"""One isolated pulse at every tick of a left/right stride, in both directions."""
from check import ROOT, OUT
import argparse
import os
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", action="store_true",
                        help="Measure the same pushes with all three recovery gains zero.")
    control = parser.parse_args().control
    gains = " gain=0 spine=0 carry=0" if control else ""
    directory = OUT / ("control" if control else "phases")
    directory.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, JOBS="3", MEASURE="1", TRACE="0")
    env.pop("EARLY", None)
    tests = []
    for at in range(127, 195):
        for push in (-100, 100):
            log = directory / f"{at}_{push}.log"
            log.write_text(f"0 1 +forward\n{at} 2 +force_x={push}\n{at+15} 2 -force_x\n")
            tests.append(f"{ROOT} {at+255} log={log}{gains}\n")

    scores = []
    for i in range(0, len(tests), 34):
        result = subprocess.run(["target/debug/examples/summit", ROOT],
                                input="".join(tests[i:i+34]), env=env,
                                text=True, capture_output=True, check=True, timeout=90)
        (directory / f"part-{i}.txt").write_text(result.stdout)
        for line in result.stdout.splitlines():
            kind, _, *values = line.split()
            if kind != "S":
                raise ValueError(f"unrecognised report {line}")
            scores.append({key: float(value) for key, value in zip(values[::2], values[1::2])
                           if key not in ("hash", "trace")})
    ok = falls = 0
    for cmd, s in zip(tests, scores, strict=True):
        falls += int(s["bad"] > 0)
        if (s["bad"] or s["judges"] or s["longest"] > 2 or s["height"] <= 1
                or s["up"] <= .8 or s["anchor"] >= .01 or abs(s["x"]) > .12):
            if not control:
                print("miss", cmd.strip(), s)
        else:
            ok += 1
    print(f"{ok}/{len(tests)} single loads at ticks 127 to 194, 255 further ticks each")
    for field in ("height", "up", "air", "longest", "anchor", "max_x", "x"):
        print(field, min(s[field] for s in scores), max(s[field] for s in scores))
    if control:
        print(f"With gain=0 spine=0 carry=0, {falls} runs triggered the probe fall detector")
    elif ok != len(tests):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
