"""Measure camera coverage, replay and a relocated Meridian Hall build."""
from argparse import ArgumentParser
import csv
import os
from pathlib import Path
import re
import shutil
import subprocess as sp

from make import make


def insist(test, message):
    if not test:
        raise RuntimeError(message)


def measure(folder):
    """The centre sees bronze, then blue. Two outlying bronze shafts stay fixed."""
    def shot(tick):
        return folder / f"tick_{tick:06d}.png"

    insist(len(list(folder.glob("tick_*.png"))) == 61, f"{folder} picture count")
    for t in range(1, 7):
        insist(shot(0).read_bytes() == shot(t).read_bytes(), f"{folder} drift {t}")
    for t in range(30):
        insist(shot(t).read_bytes() == shot(60 - t).read_bytes(), f"{folder} restore {t}")
    for t in range(22, 39):
        insist(shot(t).read_bytes() == shot(30).read_bytes(), f"{folder} drift {t}")
    controls = []
    counts = {}
    for tick in (0, *range(6, 23), 30, 46, 60):
        rgb = sp.check_output([
            "ffmpeg", "-v", "error", "-i", shot(tick), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
        ])
        insist(len(rgb) == 960 * 540 * 3, f"{folder} picture dimensions")
        counts[tick] = sum(
            rgb[i + 2] > rgb[i] + 30
            for y in range(254, 286)
            for i in range(3 * (y * 960 + 464), 3 * (y * 960 + 496), 3)
        )
        for j, x in enumerate((144, 752)):
            shaft = b"".join(
                rgb[3 * (y * 960 + x):3 * (y * 960 + x + 64)]
                for y in range(160, 384)
            )
            if tick == 0:
                insist(max(shaft[::3]) > 120, f"{folder} dark control {x}")
                controls.append(shaft)
            insist(shaft == controls[j], f"{folder} changed control {x} on tick {tick}")
    key = [counts[t] for t in (0, 14, 30, 46, 60)]
    print(f"{folder.name} blue / 1024 on ticks 0 14 30 46 60 = {key}, both controls exact")
    insist(key[0] == key[-1] == 0 and 380 < key[1] < 680 and key[2] >= 1000,
           f"{folder} centre outside bounds")
    insist(all(counts[t] < counts[t + 1] for t in range(6, 22)), f"{folder} coverage order")


def check(eng, out, rays):
    ffmpeg = shutil.which("ffmpeg")
    insist(ffmpeg, "put FFmpeg on the path")
    out.mkdir()
    src = out / "source"
    make(src)
    game = src / "game.world"
    bare = src / "control.world"
    binding = "20.opacity screen\n"
    insist(game.read_text().count(binding) == 1, "expected one bound pillar")
    bare.write_text(game.read_text().replace(binding, ""))
    rule = ["--rules", src / "rules"]
    render = ["--size", "960x540"]
    play = [*rule, "--ticks", "60"]

    def run(name, *args, env=None):
        log = out / f"{name}.log"
        with log.open("w") as stream:
            result = sp.run(args, cwd=out, env=env, stdout=stream, stderr=sp.STDOUT)
        insist(result.returncode == 0, f"{name} failed, see {log}")
        for line in log.read_text().splitlines():
            if line.startswith(("61 pictures", "render ", "setup renderer_", "simulation ")):
                print(name, line)

    def verify(name, *args, env=None):
        trace = out / f"{name}.hashes"
        run(name, *args, "--hashes", trace, env=env)
        states = trace.read_bytes()
        insist(len(states.splitlines()) == 61, f"{name} state count")
        insist(states == (out / "simulation.hashes").read_bytes(), f"{name} replay")

    verify("simulation", eng, "run", game, *play)
    verify("control", eng, "run", bare, *play)
    tsv = out / "framing.tsv"
    run("framing", eng, "framing", game, *play, "--target", "body:10", "--only", "20:22",
        "--reach", "12", "--margin", ".24", "--out", tsv)
    with tsv.open() as stream:
        samples = list(csv.DictReader(stream, delimiter="\t"))
    insist(len(samples) == 61, "framing sample count")
    expected = (out / "simulation.hashes").read_text().splitlines()
    insist(len({line.split()[1] for line in expected}) == 17, "expected 17 world states")
    for t, sample in enumerate(samples):
        insist(sample["state"] == "sample" and sample["parts"] == "3", f"missing part {t}")
        insist(f'{sample["tick"]} {sample["hash"]}' == expected[t], f"framing state {t}")
        centre = sample["rays"].split(",")[7]
        clean = 22 <= t <= 38
        insist(centre == "." if clean else centre.startswith("20:"), f"framing {t}")
    print("framing 17 clear centres and 44 blocked by column 20")
    for mode in ["pbr", "balanced"] + (["rays"] if rays else []):
        verify(mode, eng, "film", game, *play, *render, "--render", mode, "--out", out / mode)
        measure(out / mode)
    run("profile", eng, "profile", game, *rule, "--ticks", "240", "--frames", "60",
        *render, "--render", "pbr")

    # The profile excludes setup and warmup. Films report their own inclusive clock.
    profile = (out / "profile.log").read_text()
    speed = re.search(r"simulation 240 ticks .*median ([0-9.]+)", profile)
    cost = re.search(r"render 60 frames .*p95 ([0-9.]+)", profile)
    insist(speed and float(speed[1]) >= 60, "simulation speed below 60 ticks/second")
    insist(cost and float(cost[1]) <= 40, "warm PBR p95 exceeds 40 ms")

    delivery = out / "delivery"
    run("package", eng, "build", game, *rule, *render, "--render", "pbr",
        "--target", "native", "--out", delivery)
    folder = out / "relocated"
    (delivery / ("windows" if os.name == "nt" else "linux")).rename(folder)
    player = folder / ("game.exe" if os.name == "nt" else "game")
    native = {k: v for k, v in os.environ.items() if k not in {"ENG_TSC", "NODE_PATH"}}
    verify("native", player, "--verify", "60", env=dict(native, PATH=""))
    ffmpeg_dir = str(Path(ffmpeg).parent)
    verify("shipped", player, "--film", "60", "--out", out / "shipped",
           env=dict(native, PATH=ffmpeg_dir))
    insist(len(list((out / "shipped").glob("tick_*.png"))) == 61, "native picture count")
    for png in (out / "pbr").glob("tick_*.png"):
        insist((out / "shipped" / png.name).read_bytes() == png.read_bytes(), png.name)
    print("61 matching state hashes for every run, all 61 native pictures byte-identical to PBR")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("eng", type=Path)
    parser.add_argument("out", type=Path, help="a fresh output directory")
    parser.add_argument("--rays", action="store_true", help="also check a ray-query adapter")
    options = parser.parse_args()
    check(options.eng.resolve(), options.out.resolve(), options.rays)
