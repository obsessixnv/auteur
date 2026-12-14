"""Run 20 yard takes and repeat each without one of the four input streams."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from math import degrees, hypot
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[5]
SCENE = ROOT / "scenes/look/yard"
sys.path.insert(0, str(SCENE))
import cast

ENG = ROOT / "target/release/eng"
WORK = ROOT / "target/night5-codex/r5/cast"
SEEDS = range(51001, 51021)
METRICS = dict(x=0, z=0, height=2, up=1, lane=0, left=0, right=0, first=0, last=0,
               count=0, flight=0, bad=0, speed=0, still=0, samples=0)
# The observer reads the previous step. Run 601 ticks to inspect states 1..600.
OBSERVER = """
rule("watch", w => {
  for (let p = 1; p <= 4; p++) {
    const prefix = "cast" + p + "_", base = (p - 1) * 100;
    const get = (name:string) => w.value(prefix + name);
    const set = (name:string, n:number) => w.set(prefix + name, n);
    const hip = w.body(base + 12)!, chest = w.body(base + 10)!;
    if (w.tick === 0) {
      set("x", hip.position.x);
      set("z", hip.position.z);
      continue;
    }
    const forward = rotate(hip.rotation, v(0, 0, 1));
    const yaw = Math.atan2(forward.x, forward.z);
    set("left", Math.max(get("left"), yaw));
    set("right", Math.max(get("right"), -yaw));
    set("lane", Math.max(get("lane"), Math.abs(hip.position.x - get("x"))));
    set("height", Math.min(get("height"), chest.position.y));
    set("up", Math.min(get("up"), rotate(chest.rotation, v(0, 1, 0)).y));

    let down = 0;
    for (const id of [10,11,12,20,21,22,23,24,30,31,32,33,34]) {
      const body = w.body(base + id)!;
      const foot = id === 22 || id === 32;
      for (const other of body.touching) {
        if (foot && other === 1) down++;
        else set("bad", w.tick);
      }
      // Count alternating airborne shoes with centres 25 mm above nominal rest.
      if (foot && !body.touching.length && body.shape.kind === "box" &&
          body.position.y > body.shape.size.y / 2 + .025 && get("last") !== id) {
        set("last", id);
        set("count", get("count") + 1);
        if (!get("first")) set("first", w.tick);
      }
    }
    if (!down) set("flight", get("flight") + 1);
    if (w.tick > 590 && down === 2) set("still", get("still") + 1);
    if (w.tick === 600) {
      set("x", hip.position.x - get("x"));
      set("z", hip.position.z - get("z"));
      set("speed", Math.hypot(hip.velocity.x, hip.velocity.z));
    }
    set("samples", get("samples") + 1);
  }
});
"""


def demand(test, detail):
    if not test:
        raise ValueError(detail)


def check_rigs(rows):
    # Check every drive and mass against the independently supplied B3 rig.
    fields = dict(r.split(maxsplit=1) for r in rows if r.strip() and not r.startswith("#")
                  and " " in r)
    reference = (cast.PORTER / "game.world").read_text().splitlines()
    colours = set()
    for i, x in enumerate(cast.LANES):
        base = 100 * i
        colours.add(fields[f"{base+10}.colour"])
        position = [float(v) for v in fields[f"{base+12}.position"].split()]
        demand(position[::2] == [x, cast.START], position)
        for row in reference:
            key, *args = row.split()
            owner, _, field = key.partition(".")
            if not owner.isdigit() or not 10 <= int(owner) < 70 or field == "colour":
                continue
            if field in ("joint", "skin"):
                args[1:] = [str(base + int(id_)) for id_ in args[1:]]
                if field == "skin":
                    args[0] = "cast/" + args[0]
            key = f"{base + int(owner)}.{field}"
            demand(fields[key].split() == args, (key, fields[key], args))
    demand(len(colours) == 4, colours)


def instrument(world, folder):
    # Assets are read from a disposable copy. The real world and rules
    # never acquire observer values, a second controller or new commands.
    for source in sorted(world.parent.rglob("*")):
        if source.suffix in (".gltf", ".bin", ".recipe", ".wav", ".png") and not source.name.startswith("tick_"):
            dest = folder / source.relative_to(world.parent)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    rows = world.read_text().rstrip().splitlines()
    demand(rows.pop().strip() == "world.complete", world)
    check_rigs(rows)
    for player in range(1, 5):
        rows.extend(f"value.cast{player}_{k} {v}" for k, v in METRICS.items())
    (folder / "test.world").write_text("\n".join([*rows, "world.complete", ""]))
    rules = folder / "rules"
    rules.mkdir()
    uses = [f'/// <reference path="{Path(os.path.relpath(p, rules)).as_posix()}" />'
            for p in sorted((SCENE / "rules").glob("*.ts"))]
    (rules / "watch.ts").write_text("\n".join(uses) + OBSERVER)


def run(folder, seed, missing):
    log = folder / f"{seed}-{missing}.log"
    log.write_text("".join(row for row in cast.performance(seed).splitlines(keepends=True)
                           if int(row.split()[1]) != missing))
    run = subprocess.run([ENG, "live", folder / "test.world", "--rules", folder / "rules",
                          "--inputs", log], input="judge 601\nstatus\nquit\n", text=True,
                         check=True, stdout=subprocess.PIPE, timeout=120)
    out = run.stdout
    demand("error " not in out and "FAIL" not in out, out[:2000])
    joints = {int(s) for s in re.findall(r"^pass joint_limits (\d+): .*measured at 601 of 601 ticks", out, re.M)}
    data = {}
    for p in range(1, 5):
        key = (seed, missing, p)
        demand({100*(p-1)+j for j in (40,41,50,51,52,53,54,60,61,62,63,64)} <= joints, (key, joints))
        row = {k: float(v) for k, v in re.findall(rf"^value cast{p}_(\w+) (\S+)$", out, re.M)}
        demand(row.keys() == METRICS.keys() and row["samples"] == 600, (key, row))
        demand(row["height"] > 1 and row["up"] > .8 and row["lane"] <= .6, (key, row))
        demand(not row["flight"] and not row["bad"], (key, row))
        demand(row["still"] == 10 and row["speed"] < .15, (key, row))
        if p == missing:
            demand(hypot(row["x"], row["z"]) < .08 and not row["count"], (key, row))
        else:
            demand(2.5 <= row["z"] <= 3.5 and row["count"] >= 10, (key, row))
            demand(min(row["left"], row["right"]) > .08, (key, row))
        data[p] = row
    demand(len({row["first"] for row in data.values()}) == 4, (seed, data))
    return data


def pair(folder, seed):
    crew = run(folder, seed, 0)
    missing = (seed - SEEDS.start) % 4 + 1
    control = run(folder, seed, missing)
    for p in crew:
        if p != missing:
            demand(crew[p] == control[p], (seed, missing, p, crew[p], control[p]))
    return seed, crew, missing, control[missing]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    demand(len({cast.performance(seed) for seed in SEEDS}) == len(SEEDS), "duplicate take")
    with tempfile.TemporaryDirectory(dir=WORK) as tmp, ThreadPoolExecutor(args.jobs) as pool:
        folder = Path(tmp)
        instrument(args.world.resolve(), folder)
        rows, idle = [], []
        print("seed    pelvis travel in m, players 1..4     omitted  drift m")
        for seed, actors, p, quiet in pool.map(lambda s:pair(folder, s), SEEDS):
            rows.extend(actors.values())
            idle.append(hypot(quiet["x"], quiet["z"]))
            print(seed, *(f'{a["z"]:.5f}' for a in actors.values()), p, f"{idle[-1]:.5f}", flush=True)
        for k in ("z", "height", "up", "lane", "count", "speed"):
            values = [r[k] for r in rows]
            print(k, min(values), max(values))
        print("smallest turn each way (degrees)", min(degrees(r[k]) for r in rows for k in ("left", "right")))
        print("first airborne shoe ticks", sorted({int(r["first"]) for r in rows}))
        print("20/20 takes, 20/20 omitted players, 60/60 unchanged neighbours, max idle drift", max(idle))


if __name__ == "__main__":
    main()
