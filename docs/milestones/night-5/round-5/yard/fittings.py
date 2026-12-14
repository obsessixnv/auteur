"""Drop, roll and strike independent loads in a disposable copy of the filmed yard.

Run from the checkout after scenes/look/yard/build.py. The added rule only
records observations. All test loads get their initial state in the world.
The porters use their normal rules and controls throughout the experiment.
Seed 51001 first reproduces the old jam. Each of twenty trials then runs
against an empty approach and a closed, immovable gate as controls.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import degrees
import os
from pathlib import Path
from random import Random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[5]
SCENE = ROOT / "scenes/look/yard"
sys.path.insert(0, str(SCENE))
import cast

ENG = os.environ.get("ENG", ROOT / "target/release/eng")
WORK = ROOT / "target/night5-codex/r5/fittings"
DEFAULT = WORK.parent / "yard/stylised/yard.world"
SEEDS = range(51001, 51021)
TICKS = 150
COUNTERS = """
samples bad falling settled min_drop strike shift idle
supported bare level_error order ramp ramp_start ramp_height run fall ramp_deck flat
hit pre yaw speed hinge deep room frame post cross overlap travel px py pz
"""
# The marks at tick t inspect the state after t simulation steps.
OBSERVER = """
rule("observe", w => {
  const get = (k:string) => w.value("probe_" + k);
  const set = (k:string, n:number) => w.set("probe_" + k,n);
  const peak = (k:string, n:number) => set(k,Math.max(get(k),n));
  const inc = (k:string) => set(k,get(k)+1);
  const target = w.body(get("target"))!;
  const load = w.body(515)!, p = load.position;
  set("px",p.x);
  set("py",p.y);
  set("pz",p.z);
  if (!w.tick) {
    for (let i=400; i<420; i++) set("y"+i,w.body(i)!.position.y);
    set("x",target.position.x);
    set("z",target.position.z);
    return;
  }
  inc("samples");
  // Check that no test body or moving item ever touches a porter.
  for (const body of w.bodies) {
    if (((body.id >= 400 && body.id < 420) || (body.id >= 510 && body.id <= 517))
        && body.touching.some(id => id>=10 && id<400)) set("bad",w.tick);
  }
  // All twenty fitted items should fall and land before the test strike.
  if (w.tick === 1 || w.tick === 12) {
    let count=0, drop=1;
    for (let i=400; i<420; i++) {
      const cargo = w.body(i)!;
      if (!cargo.moves || cargo.shape.kind !== "box") continue;
      if (w.tick === 1 && cargo.velocity.y < -.1) count++;
      if (w.tick === 12 && cargo.touching.includes(1) &&
          Math.abs(cargo.position.y - cargo.shape.size.y/2) < .004) count++;
      drop = Math.min(drop,get("y"+i)-cargo.position.y);
    }
    set(w.tick===1 ? "falling" : "settled",count);
    if (w.tick===12) set("min_drop",drop);
  }
  const drift = Math.hypot(target.position.x-get("x"),target.position.z-get("z"));
  if (target.touching.includes(517) && !get("strike")) set("strike",w.tick);
  if (get("strike")) peak("shift",drift);
  else if (!target.touching.includes(517)) peak("idle",drift);

  // Independent weights on each tread, and one rolling load in the
  // other lane. Check the first and last surfaces in the sequence too.
  if (w.tick > 120) {
    let on=0, floor=0, error=0;
    for (let i=0; i<4; i++) {
      const box = w.body(510+i)!;
      if (box.shape.kind !== "box") continue;
      const bottom = box.position.y-box.shape.size.y/2;
      if (box.touching.includes(1003+i)) {
        error = Math.max(error,Math.abs(bottom-.14*(i+1)));
        on++;
      }
      if (box.touching.includes(1) && Math.abs(bottom)<.004) floor++;
    }
    peak("level_error",error);
    if (on===4) inc("supported");
    if (floor===4) inc("bare");
  }
  const route = [1002,1006,1005,1004,1003,1], next = get("order");
  if (next<route.length && w.body(516)!.touching.includes(route[next])) inc("order");
  const ball = w.body(514)!;
  if (ball.touching.includes(1007)) {
    inc("ramp");
    if (!get("ramp")) {
      set("ramp_start",ball.position.z);
      set("ramp_height",ball.position.y);
    } else {
      peak("run",ball.position.z-get("ramp_start"));
      peak("fall",get("ramp_height")-ball.position.y);
    }
  }
  if (ball.touching.includes(1) && ball.position.z > -3.4) inc("ramp_deck");

  if (w.tick > 120 && ball.touching.includes(1) && ball.position.z < -5.4 &&
      Math.abs(ball.position.y-.12) < .004) inc("flat");

  // Check passage through the aperture, not just arrival at the back wall.
  const door = w.body(1279);
  peak("travel",Math.hypot(p.x-get("px"),p.y-get("py"),p.z-get("pz")));
  peak("deep",-p.z);
  const facade = w.body(1040)!;
  if (facade.shape.kind !== "box" || load.shape.kind !== "ball") {
    set("bad",w.tick);
    return;
  }
  // The entire sphere must pass the inside face of the wall.
  const wall = facade.position.z - facade.shape.size.z/2 - load.shape.radius;
  if (get("pz") > wall && p.z <= wall && Math.abs(p.x)<.55 && p.y>.78 && p.y<.95)
    set("cross",w.tick);
  if (load.touching.includes(1038) && p.z < -10) inc("room");
  if (!door) return;
  // Distance from the sphere centre to the rotating door in local axes.
  if (door.shape.kind !== "box") {
    set("bad",w.tick);
    return;
  }
  const rel = rotate(inv(door.rotation),minus(p,door.position));
  const size = door.shape.size;
  const outside = (x:number,d:number) => Math.max(0,Math.abs(x)-d/2);
  const gapToBox = Math.hypot(outside(rel.x,size.x),outside(rel.y,size.y),outside(rel.z,size.z));
  peak("overlap",load.shape.radius-gapToBox);
  const axis = rotate(door.rotation,v(1,0,0));
  const yaw = Math.atan2(-axis.z,axis.x);
  peak("yaw",yaw);
  peak("speed",door.angularVelocity.y);
  if (!get("hit")) {
    if (door.touching.includes(load.id)) set("hit",w.tick);
    else peak("pre",Math.abs(yaw));
  }
  if (door.touching.includes(1118)) inc("frame");
  if (door.touching.includes(1041)) inc("post");
  // Reconstruct both world-space anchors from the actual poses.
  const fixed = w.body(1278)!;
  const anchor = (b:Body,k:string) =>
    sum(b.position,rotate(b.rotation,v(get(k+"x"),get(k+"y"),get(k+"z"))));
  const gap = minus(anchor(fixed,"a"),anchor(door,"b"));
  peak("hinge",Math.hypot(gap.x,gap.y,gap.z));
});
"""


def require(passed, detail):
    if not passed:
        raise ValueError(detail)


def instrument(world, folder):
    for sub in ("alps", "cast", "goods", "models"):
        shutil.copytree(world.parent / sub, folder / sub)
    rules = folder / "rules"
    rules.mkdir()
    uses = [f'/// <reference path="{Path(os.path.relpath(f, rules)).as_posix()}" />'
            for f in sorted((SCENE / "rules").glob("*.ts"))]
    (rules / "watch.ts").write_text("\n".join(uses) + OBSERVER)
    lines = world.read_text().strip().splitlines()
    require(lines.pop() == "world.complete", world)
    values = [line for line in lines if line and not line.startswith("#")]
    fields = dict(line.split(maxsplit=1) for line in values)
    require(len(fields) == len(values), "duplicate yard field")
    require((world.parent / "play.log").read_text() == cast.performance(SEEDS.start),
            "first take differs from the film")
    require(fields["1900.joint"] == "revolute 1278 1279" and fields["1279.body"] == "dynamic", world)
    for i in range(400, 420):
        require(fields[f"{i}.body"] == "dynamic" and fields[f"{i}.shape"] == "fit"
                and float(fields[f"{i}.mass"]) > 0 and fields[f"{i}.model"].startswith("goods/"), i)
    return fields


def experiment(fields, seed, mode):
    data = fields.copy()
    rng = Random(seed)
    target = 400 + seed - SEEDS.start
    metrics = dict.fromkeys(COUNTERS.split() + ["x", "z"] + [f"y{i}" for i in range(400,420)], 0)
    metrics["target"] = target
    if mode == "jam":
        # Before the intervention the hinge edge fouled the lower beam
        # and the upright. Restore that collider and its two anchors.
        data["1279.shape"] = "box 1.72 2.235 .108"
        data["1900.anchor1"] = ".126 -.028 .015"
        data["1900.anchor2"] = "-.86 0 0"
    for n, letter in enumerate("ab", 1):
        metrics.update(zip((letter+k for k in "xyz"), data[f"1900.anchor{n}"].split()))
    if mode in ("empty", "locked"):
        omit = {1900} if mode == "locked" else {1900, 1279, *range(1003,1008)}
        prefixes = tuple(f"{i}." for i in sorted(omit))
        data = {k:v for k,v in data.items() if not k.startswith(prefixes)}
        if mode == "locked":
            data["1279.body"] = "static"
            del data["1279.mass"]

    def load(i, shape, x, y, z, mass, speed=0):
        data[f"{i}.body"] = "dynamic"
        data[f"{i}.shape"] = shape
        data[f"{i}.position"] = f"{x:.7f} {y:.7f} {z:.7f}"
        data[f"{i}.mass"] = mass
        data[f"{i}.velocity"] = f"0 0 {speed:.7f}"

    # Preserve the original obstructed trial as the first seed.
    def around(centre, spread):
        return centre if seed == SEEDS.start else centre+rng.uniform(-spread, spread)

    for i in range(4):
        load(510+i, "box .16 .15 .15", around(-4,.32), .14*(i+1)+around(.26,.09),
             around(-4.5-.4*i,.055), around(1,.6))
    load(514, "ball .12", around(4.5,.75), around(.68,.015), around(-5.68,.09), 2)
    load(515, "ball .31", around(.15,.16), .885, around(-6.35,.08), 65, around(-3.6,.24))
    load(516, "ball .106", around(-4.9,.27), .672, around(-6.25,.09), 2, around(1.65,.12))
    if mode in ("yard", "locked"):
        x, _, z = map(float, data[f"{target}.position"].split())
        sign = 1 if target%10 < 5 else -1
        load(517, "ball .12", x, .13, z-.95*sign, 4, sign*around(2.5,.15))
    data.update({f"value.probe_{k}":v for k,v in metrics.items()})
    if mode == "yard":
        require(all(data[k] == value for k,value in fields.items()), "a probe overwrote a yard field")
    return "".join(f"{key} {value}\n" for key,value in data.items()) + "world.complete\n"


def run(folder, fields, seed, mode):
    test = folder / f"{seed}-{mode}.world"
    test.write_text(experiment(fields, seed, mode))
    log = test.with_suffix(".log")
    log.write_text(cast.performance(seed))
    out = subprocess.run([ENG, "live", test, "--rules", folder / "rules", "--inputs", log],
                         text=True, input=f"judge {TICKS+1}\nstatus\nquit\n",
                         stdout=subprocess.PIPE, timeout=100, check=True).stdout
    errors = [line for line in out.splitlines() if line.startswith(("error ", "FAIL"))]
    require(not errors, (seed, mode, errors))
    if mode in ("yard", "jam"):
        require(re.search(rf"^pass joint_limits 1900: .*measured at {TICKS+1} of {TICKS+1} ticks",out,re.M), out[:5000])
    r = {k:float(v) for k,v in re.findall(r"^value probe_(\w+) (\S+)$",out,re.M)}
    detail = (seed,mode,{k:v for k,v in r.items() if k in COUNTERS.split()})
    require(r["samples"] == TICKS and not r["bad"], detail)
    require(r["falling"] == r["settled"] == 20 and r["min_drop"] > .010, detail)
    require(r["idle"] < .003 and r["pre"] < .005, detail)
    require(0 < r["travel"] < .08, detail)
    if mode in ("yard", "locked"):
        require(r["supported"] == 30 and r["level_error"] < .004 and r["order"] == 6, detail)
        require(r["ramp"] >= 75 and r["run"] > 1.90 and r["fall"] > .44 and r["ramp_deck"] >= 20, detail)
        require(r["strike"] > 12 and r["shift"] > .025, detail)
        require(0 < r["hit"] < 35 and r["hinge"] < .005, detail)
    if mode == "yard":
        require(r["yaw"] > 1.35 and r["speed"] > 1.2 and r["room"] > 0, detail)
        require(r["cross"] > r["hit"], detail)
    elif mode == "empty":
        require(r["cross"] > 0 and r["room"] > 0, detail)
        require(r["bare"] == r["flat"] == 30 and not any(r[k] for k in
                ("hit","yaw","ramp","supported","strike","shift")), detail)
    elif mode == "locked":
        require(not r["yaw"] and not r["cross"] and not r["room"] and r["deep"] < 7.4, detail)
    elif mode == "jam":
        require(r["frame"] and r["post"] and r["hit"] and 0 < r["yaw"] < 1 and
                r["deep"] < 8.1 and not r["cross"] and not r["room"], detail)
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--jobs", type=int, choices=range(1,5), default=4)
    args = parser.parse_args()
    world = args.world.resolve()
    digest = sha256(world.read_bytes()).hexdigest()
    print("world", world.relative_to(ROOT), digest, flush=True)
    WORK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=WORK) as tmp, ThreadPoolExecutor(args.jobs) as pool:
        folder = Path(tmp)
        fields = instrument(world, folder)
        jam = run(folder, fields, SEEDS.start, "jam")
        print(f"former jam reproduced at {degrees(jam['yaw']):.3f} degrees, deepest z {-jam['deep']:.4f} m, "
              f"post and beam contacts {jam['post']:.0f} and {jam['frame']:.0f} ticks", flush=True)

        def trial(seed):
            return [run(folder, fields, seed, mode) for mode in ("yard", "empty", "locked")]

        print("seed  stair surfaces  ramp ticks/run/drop (m)  gate hit/cross/yaw (deg)/deepest z (m)"
              "  prop/shift (m)  no gate/locked z (m)")
        results = []
        observed = [(SEEDS.start, "jam", jam)]
        for seed, (y,e,l) in zip(SEEDS, pool.map(trial, SEEDS)):
            print(f"{seed} {y['order']:8.0f} {y['ramp']:11.0f} {y['run']:.4f} {y['fall']:.4f}"
                  f" {y['hit']:7.0f} {y['cross']:4.0f} {degrees(y['yaw']):8.3f} {-y['deep']:9.4f}"
                  f" {y['target']:8.0f} {y['shift']:.4f} {-e['deep']:10.4f} {-l['deep']:9.4f}", flush=True)
            results.append(y)
            observed.extend(((seed,"yard",y), (seed,"empty",e), (seed,"locked",l)))
        require(len({r["speed"] for r in results}) == len(SEEDS), "duplicate door responses")
        require(sha256(world.read_bytes()).hexdigest() == digest, "source changed")
        print("20/20 yard, 20/20 empty, 20/20 locked. 400/400 cargo landings and 20/20 struck items moved.")
        print("Minimum cargo drop (m)", min(r["min_drop"] for r in results))
        print("Peak hinge separation (m)", max(r["hinge"] for r in results))
        print("Peak sphere and door overlap at tick boundaries (m)", max(r["overlap"] for r in results))
        print("Peak sphere displacement in one tick (m)", max(r["travel"] for r in results))
        print("Worst stair height error (m)", max(r["level_error"] for r in results))
        print("Minimum gate angular speed peak (rad/s)", min(r["speed"] for r in results))
        # Keep the stricter overlap failure separate and visible after reporting
        # the functional results. Both the stationary and moving doors count.
        overlaps = [(seed,mode,r["overlap"]) for seed,mode,r in observed if r["overlap"] >= .020]
        print("20 mm overlap failures (seed, trial, metres)", overlaps, flush=True)
        require(not overlaps, "door overlap reached 20 mm")


if __name__ == "__main__":
    main()
