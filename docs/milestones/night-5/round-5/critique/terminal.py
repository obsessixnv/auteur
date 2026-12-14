"""Replay the critic's 20 loss, reset, delayed stamp inputs. Supply a fresh directory."""
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
import subprocess
import sys

ENG = Path(os.environ.get("ENG", "target/release/eng")).resolve()
RULE = """rule("late", w => {
  const p = w.player(1);
  if(w.tick === 0) w.set("first",1);
  if(p.pressed("drop")) w.report("lost",0);
  else if (p.pressed("stamp")) w.set("late",1);
  else w.report("playing",1);
});
"""


def run(root, name, ticks, save, inputs=""):
    stem = root / name
    cmd = [ENG, "run", root/"game.world", "--rules", root/"rules",
           "--levels", root/"game.levels", "--progress", save,
           "--hashes", stem.with_suffix(".hash"), "--ticks", str(ticks)]
    if inputs:
        path = stem.with_suffix(".log")
        path.write_text(inputs)
        cmd += ["--inputs", path]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30)


def attack(root, seed, original):
    rng = Random(seed)
    loss = rng.randrange(2, 30)
    stamp = loss + rng.randrange(2, 30)
    save = root/f"{seed}.save"
    inputs = f"{loss} 1 +drop\n{loss+1} 1 -drop\n{stamp} 1 +stamp\n"
    attempt = run(root, f"{seed}-attack", stamp+2, save, inputs)
    load = run(root, f"{seed}-load", 0, save)
    assert load.returncode == 0, load.stderr
    resumed = load.stdout.splitlines()[0]
    refused = (attempt.returncode == 1 and
               f"level dock changed terminal outcome lost 0 on tick {loss+1}" in attempt.stderr)
    intact = save.read_bytes() == original and resumed == "resumed dock tick 1 local 1"
    if refused and intact:
        # A genuine retry from the earlier save must still earn the very same stamp.
        retry = run(root, f"{seed}-retry", stamp+1, save, f"{stamp-1} 1 +stamp\n")
        assert retry.returncode == 0, retry.stderr
        assert f"checkpoint late tick {stamp+1} local {stamp+1}" in retry.stdout
        assert "event checkpoint late" in save.read_text().splitlines()
    return seed, loss, stamp, attempt.returncode, resumed, refused and intact


def main(root):
    root.mkdir(parents=True, exist_ok=False)
    (root/"rules").mkdir()
    (root/"rules/late.ts").write_text(RULE)
    (root/"game.world").write_text(
        "7.view 40\n7.position 3 2 0\n7.target 0 0 0\nvalue.first 0\nvalue.late 0\nworld.complete\n")
    (root/"game.levels").write_text(
        "levels 1\nlevel dock game.world\ncheckpoint dock first\ncheckpoint dock late\nlevels.complete\n")
    save = root/"first.save"
    baseline = run(root, "first", 1, save)
    assert baseline.returncode == 0, baseline.stderr
    original = save.read_bytes()
    print("seed loss stamp exit resume protected")
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda seed: attack(root, seed, original), range(76101, 76121)))
    for row in results:
        print(*row)
    count = sum(row[-1] for row in results)
    print(f"{count}/20 refused the illegal reset, preserved the exact bytes, resumed the first checkpoint and earned the stamp on retry")
    assert count == len(results)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
