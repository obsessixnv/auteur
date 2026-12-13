"""Repeat the fixed shot's framing and physical gaze checks over 20 takes."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import shutil
import subprocess as sp
import tempfile

BASE = Path("scenes/body/post")
ENG = Path(os.environ.get("ENG", "target/debug/eng")).resolve()


def take(seed):
    # The worker should still look at the same coach if they stop a little
    # short or long of the centre ring and change the time of the greeting.
    randoms = random.Random(seed)
    offset = randoms.randint(-23, 23)
    dx = randoms.randint(-5, 5)
    z = 1250 + offset
    x = round(.192 * z) + dx
    start = randoms.randint(341, 365)
    original = (BASE / "intro.timeline").read_text()
    lines = []
    for line in original.splitlines():
        if line.startswith("walk_to "):
            line = f"walk_to 0 330 1 {x/1000:.3f} {z/1000:.3f}"
        elif line.startswith("gesture "):
            line = f"gesture {start} {start+162} 1 wave"
        lines.append(line)
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        dst = Path(tmp)
        timeline = dst / "test.timeline"
        timeline.write_text("\n".join(lines) + "\n")
        shutil.copyfile(BASE / "intro.strings", dst / "test.strings")
        trace = dst / "view.tsv"
        sp.run([ENG, "run", BASE / "game.world", "--rules", BASE / "rules",
                "--ticks", "660", "--timeline", timeline, "--trace", trace,
                "--hashes", dst / "take.hashes"], check=True, stdout=sp.PIPE, timeout=90)
        result = sp.run(["python3", "-B", BASE / "framing.py", trace],
                        capture_output=True, text=True, timeout=90)
        return seed, x, z, start, result


if __name__ == "__main__":
    failed = []
    with ThreadPoolExecutor(4) as pool:
        for seed, x, z, start, result in pool.map(take, range(52501, 52521)):
            print(f"seed {seed} mark {x} {z} mm, wave starts {start}")
            print(result.stdout.strip())
            if result.returncode:
                failed.append(seed)
                print(result.stderr)
    print("framing held", 20-len(failed), "of 20, failed seeds", failed)
    if failed:
        raise ValueError(failed)
