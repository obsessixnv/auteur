"""Build twice, pin two control performances, then photograph the dressed walker."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from scenes.look.rescue.build import dress, generate, parents
from scenes.look.rescue.fit import IDS, Trial, poses

BODY = ROOT/"scenes/body"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_build(dst):
    out = dst/"models/crew"
    generate(out)
    hashes = {p.name: digest(p) for p in sorted(out.iterdir())}
    with tempfile.TemporaryDirectory(dir=dst) as second:
        other = Path(second)
        generate(other)
        assert hashes == {p.name: digest(p) for p in sorted(other.iterdir())}
    assert len(hashes) == 16
    return hashes


def finish(dst, name, rig, world, timeline=None):
    """Keep the original rule sources and director checks."""
    (dst/f"{name}.world").write_text(world)
    shutil.copyfile(BODY/rig/"game.director", dst/f"{name}.director")
    levels = f"levels 1\nlevel studio {name}.world\n"
    if timeline:
        (dst/f"{name}.timeline").write_text(timeline)
        levels += f"timeline studio {name}.timeline\n"
    (dst/f"{name}.levels").write_text(levels+"levels.complete\n")


def run(dst, name, rig, ticks, inputs=None, shots=None, size="1280x960", movie=False):
    """Headless native runs only. Never open a window or an audio device."""
    engine = os.environ.get("AUTEUR_ENGINE", "eng")
    cmd = [engine, "film" if movie else "run", dst/f"{name}.world",
           "--levels", dst/f"{name}.levels", "--rules", BODY/rig/"rules",
           "--inputs", inputs or BODY/rig/"play.log", "--ticks", str(ticks)]
    if movie:
        cmd += ["--hashes", dst/f"{name}-film.hash"]
    else:
        cmd += ["--trace", dst/f"{name}.tsv", "--hashes", dst/f"{name}.hash", "--details", "mounted"]
    if shots or movie:
        cmd += ["--out", dst/(name+"-film" if movie else name), "--size", size, "--render", "pbr"]
    if shots:
        cmd += ["--pictures", ",".join(map(str, shots))]
    print(" ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True)


def control(dst, rig, name, ticks, trial):
    source = BODY/rig
    baseline = (source/"game.world").read_text()
    timeline = (source/"show.timeline").read_text() if rig == "signal" else None
    local = dst/"controls"/rig
    local.mkdir(parents=True)
    for p in source.glob("mara*"):
        shutil.copyfile(p, local/p.name)
    copied = baseline.replace("mara.gltf", f"controls/{rig}/mara.gltf")
    finish(dst, rig, rig, copied, timeline)
    finish(dst, name, rig, dress(baseline), timeline)
    for take in (rig, name):
        run(dst, take, rig, ticks)
    with (dst/f"{rig}.tsv").open() as a, (dst/f"{name}.tsv").open() as b:
        for i, (before, after) in enumerate(zip(csv.DictReader(a, delimiter="\t"),
                                                 csv.DictReader(b, delimiter="\t"), strict=True)):
            changed = [key for key, value in before.items() if value != after[key]]
            assert changed == ["mounts"], (i, changed)
        assert i == ticks
    assert (dst/f"{rig}.hash").read_bytes() == (dst/f"{name}.hash").read_bytes()
    checks = trial.audit(dst/f"{name}.tsv", bench=rig == "signal")
    assert checks["frames"] == ticks+1
    assert checks["contact_samples"] >= 1000 and checks["supported_samples"] >= 1000
    for metric, ceiling in [
        ("anchor_separation", 1.), ("contact_sole_error", 3.), ("supported_sole_error", 3.),
        ("floor_penetration", 4.), ("edge_extension", 20.),
    ]:
        assert checks[metric]["mm"] <= ceiling, (rig, metric, checks[metric])
    assert checks["edge_ratio"]["ratio"] <= 6.
    if rig == "signal":
        assert checks["highest_glove"]["mm"] > 1870 and checks["forward_glove"]["mm"] > 500
        assert checks["both_thighs_on_bench"] > 120
        assert checks["seat_penetration"]["mm"] < 4 and checks["settled_seat_error"]["mm"] < 4
    checks["matching_hashes_sha256"] = digest(dst/f"{rig}.hash")
    print(json.dumps(checks, indent=2))
    return checks


def pair(source):
    """Reuse the outfit at a second set of body and presentation IDs."""
    rows = source.split("90.view")[0].splitlines()
    for line in rows[:]:
        words = line.split()
        if not words:
            continue
        owner, _, field = words[0].partition(".")
        if not owner.isdigit() or not 10 <= int(owner) < 90:
            continue
        if field in ("joint", "skin"):
            words[2:] = [str(int(v)+100) for v in words[2:]]
        rows.append(f"{int(owner)+100}.{field} "+" ".join(words[1:]))
    rows += ["12.position -.52 .985 0", "112.position .52 .985 0", "110.colour .12 .59 .73", "world.complete"]
    return dress("\n".join(rows), chest=110, first=7401)


def camera_world(rig, cameras, lights, two=False):
    source = (BODY/rig/"game.world").read_text()
    raw = dress(pair(source) if two else source).split("world.complete")[0].split("90.view")[0]
    rows = [s if not s.startswith("1.colour ") else "1.colour .19 .23 .275" for s in raw.splitlines()]
    # Four matte flats give the studio shots a neutral horizon.
    def board(i, dimensions, centre, colour):
        rows.extend((f"{i}.body static", f"{i}.shape box {dimensions}", f"{i}.position {centre}",
                     f"{i}.colour {colour}", f"{i}.collision off"))
    for j, s in enumerate((-1, 1)):
        board(9100+j, "32 9 .2", f"0 4.5 {16*s}", ".35 .39 .44")
        board(9102+j, ".2 9 32", f"{16*s} 4.5 0", ".35 .39 .44")
        if rig == "signal":
            board(9110+j, ".06 .355 .185", f"{s*.54} .1975 -.43", ".22 .26 .31")
            board(9112+j, ".125 .03 .315", f"{s*.54} .015 -.43", ".16 .20 .23")
    return compose(rows, cameras, lights)


def compose(rows, cameras, lights):
    rows += lights.strip().splitlines()
    for ident, (fov, eye, aim) in enumerate(cameras, 90):
        rows += [f"{ident}.view {fov}", f"{ident}.position "+" ".join(map(str, eye)),
                 f"{ident}.target "+" ".join(map(str, aim))]
    return "\n".join(rows)+"\nworld.complete\n"


def shots_timeline():
    return "timeline 1\n"+"".join(f"cut {i} {90+i}\n" for i in range(6))+"timeline.complete\n"


def studio(dst):
    lights = """
world.ambient .74 .83 1 1010
world.sun -.62 .74 .56 1 .86 .76 6350
world.skylight .73
world.fog .32 .37 .42 .092"""
    cameras = [
        (29, (1.53, 1.29, 3.8), (0, .91, 0)),
        (29, (-.71, 1.25, -4.1), (0, .91, 0)),
        (29, (4.12, 1.28, .47), (0, .91, 0)),
        (22, (.65, 1.63, 1.65), (0, 1.475, 0)),
        (22, (-.42, 1.57, 1.92), (0, 1.455, 0)),
        (20, (1.56, .62, 1.55), (.22, .575, 0)),
    ]
    finish(dst, "turn", "porter", camera_world("porter", cameras, lights), shots_timeline())
    run(dst, "turn", "porter", 5, shots=range(6), size="1152x1152")
    together = [(29, (-.61, 1.31, 4), (0, .91, 0))]
    finish(dst, "pair", "porter", camera_world("porter", together, lights, two=True))
    run(dst, "pair", "porter", 5, shots=(0, 5), size="1360x968")
    attachments = parents(IDS) | parents([i+100 for i in IDS], 7401)
    with (dst/"pair.tsv").open() as src:
        for row in csv.DictReader(src, delimiter="\t"):
            joints = poses(row["bodies"])
            assert poses(row["mounts"]) == {m: joints[p] for m, p in attachments.items()}
    cameras = [
        (29, (1.75, 1.25, 4.12), (0, 1.03, 0)),
        (29, (2.75, 1.28, .49), (0, 1.38, .06)),
        (29, (2.65, 1.22, 1.85), (.06, .74, -.17)),
        (22, (-1.31, 1.76, 2.52), (.15, 1.43, .07)),
    ]
    timeline = (BODY/"signal/show.timeline").read_text().replace(
        "cut 0 90", "cut 0 90\ncut 184 91\ncut 266 93\ncut 415 92")
    finish(dst, "stage", "signal", camera_world("signal", cameras, lights), timeline)
    run(dst, "stage", "signal", 755, shots=(65, 112, 150, 192, 311, 665), size="1200x1040")

def shore(src, rig, cameras):
    """Borrow the generated Saltline set for photography only."""
    worker = dress((BODY/rig/"game.world").read_text()).split("90.view")[0]
    rows = [s for s in worker.splitlines() if not s.startswith(("1.", "2."))]
    deck = (src/"scene.world").read_text().split("world.atlas")[0]
    # Put the worker on the first deck segment. Freeze the truck on the
    # right. Keep wheel offsets local. Leave out the van, line and HUD.
    offset = (2.7, -3, -2.62)
    for line in deck.replace("models/", "shore/").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, value = line.split(" ", 1)
        name, field = key.split(".", 1)
        if name == "world" and field != "gravity":
            rows.append(line)
        if not name.isdigit():
            continue
        ident = int(name)
        wheel = 10 <= ident <= 13
        if (ident < 100 and not wheel and ident != 2) or field in ("mass", "slide", "rotate"):
            continue
        if ident == 100:
            ident = 1
        if wheel:
            ident += 8000
        if field == "position" and not wheel:
            value = " ".join(f"{float(v)+s:.9g}" for v, s in zip(value.split(), offset, strict=True))
        if field == "body":
            value = "static"
        rows.append(f"{ident}.{field} {value}")
    # Blue side fill and warm frontal bounce. No lamps added to the outfit.
    return compose(rows, cameras, """
9510.body static
9510.shape ball .001
9510.position -1.48 2.05 .82
9510.collision off
9510.light .64 .82 1 182000 8
9511.body static
9511.shape ball .001
9511.position 1.07 2.89 1.01
9511.collision off
9511.light 1 .53 .32 51000 4""")


def coast(dst, src, movie):
    shutil.copytree(src/"models", dst/"shore", dirs_exist_ok=True)
    views = [
        (29, (-.92, 1.12, 4), (.39, .91, .01)),
        (22, (-.57, 1.48, 2.12), (.10, 1.43, 0)),
        (31, (1, 1.29, 1.89), (-.12, 1.31, -.01)),
        (41, (.25, 1.82, -3.85), (.095, 1.21, .06)),
        (41, (-1.05, 1.17, 6.17), (.65, 1.1, .035)),
        (25, (-1.156, 1.51, 2.5), (.04, 1.39, 0)),
    ]
    finish(dst, "coast", "porter", shore(src, "porter", views), shots_timeline())
    run(dst, "coast", "porter", 5, shots=range(6), size="1536x896")
    views = [
        (39, (-1.24, 1.24, 5.7), (.75, 1.04, .035)),
        (34, (-.96, 1.14, 4.52), (.43, .95, .035)),
        (28, (-.63, 1.36, 2.56), (.15, 1.41, -.01)),
        (27, (.3, 1.49, 2.53), (.14, 1.42, .04)),
        (31, (1.84, 1.15, 2.05), (.07, 1.30, .16)),
        (27, (2.25, 1.34, 1.67), (.06, 1.3, .18)),
        (28, (1.35, .63, 4.10), (0, .90, .14)),
        (29, (.83, .77, 5.24), (0, .89, .93)),
        (38, (-1.39, 1.45, -2.76), (.14, 1.00, 1.02)),
        (40, (-1.58, 1.84, -2.85), (.16, 1.13, 1.47)),
    ]
    timeline = """timeline 1
move 0 89 90 91
move 89 257 92 93
move 257 413 94 95
move 413 578 96 97
move 578 719 98 99
clip 85 245 1 10 wave
clip 265 408 1 10 point
timeline.complete
"""
    inp = dst/"patrol.log"
    inp.write_text("407 1 +forward\n643 1 -forward\n")
    finish(dst, "patrol", "signal", shore(src, "signal", views), timeline)
    run(dst, "patrol", "signal", 719, inp, shots=(5, 151, 312, 467, 566, 669), size="1536x864")
    if movie:
        run(dst, "patrol", "signal", 719, inp, size="1280x720", movie=True)
        assert digest(dst/"patrol-film.hash") == digest(dst/"patrol.hash")
        assert len(list((dst/"patrol-film").glob("tick_*.png"))) == 720


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="a fresh directory")
    parser.add_argument("--coast", type=Path, help="optional generated Saltline directory")
    parser.add_argument("--movie", action="store_true", help="also film the coast sequence")
    args = parser.parse_args()
    if args.movie and not args.coast:
        parser.error("--movie needs --coast")
    if not __debug__:
        parser.error("run without -O to keep the numerical checks enabled")
    dst = args.out
    dst.mkdir(parents=True)
    hashes = verify_build(dst)
    trial = Trial(dst/"models/crew/watch.gltf")
    results = dict(generated=hashes,
                   walk=control(dst, "porter", "walk", 960, trial),
                   act=control(dst, "signal", "act", 755, trial))
    studio(dst)
    if args.coast:
        coast(dst, args.coast, args.movie)
        patrol = trial.audit(dst/"patrol.tsv", extra_mounts=range(8010, 8014))
        assert patrol["frames"] == 720 and patrol["supported_samples"] > 1000
        assert patrol["floor_penetration"]["mm"] < 4 and patrol["contact_sole_error"]["mm"] < 3
        assert patrol["highest_glove"]["mm"] > 1870 and patrol["forward_glove"]["mm"] > 500
        assert patrol["furthest_chest_z"]["mm"] > 1250
        assert patrol["left_landings"] >= 2 and patrol["right_landings"] >= 2
        results["patrol"] = patrol
    (dst/"checks.json").write_text(json.dumps(results, indent=2)+"\n")
    print("All checks passed in", dst)


if __name__ == "__main__":
    main()
