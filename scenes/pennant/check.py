"""Exercise authored cloth, the pose stream and a relocated Linux player."""

import argparse
import csv
import math
import os
from pathlib import Path
import shutil
import subprocess

from make import make


def same(left, right):
    if left.read_bytes() != right.read_bytes():
        raise ValueError(f"{left} and {right} differ")


def motion(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    if [int(row["tick"]) for row in rows] != list(range(1441)):
        raise ValueError("the motion test needs 1,441 consecutive poses")
    bounds = [[], []]
    peak = 0.0
    for row in rows:
        key, value = row["values"].split("=")
        stretch = float(value)
        if key != "stretch" or not 0 <= stretch <= .02:
            raise ValueError(f"excessive strain at {row['tick']}: {row['values']}")
        peak = max(peak, stretch)
        parts = row["poses"].split()
        if len(parts) != 16 or parts[::8] != ["17", "57"]:
            raise ValueError("expected both free corners")
        for track, i in zip(bounds, (3, 11)):
            z = float(parts[i])
            if not math.isfinite(z):
                raise ValueError("infinite corner displacement")
            track.append(z)
    travel = [round(max(track) - min(track), 4) for track in bounds]
    if min(travel) < 1.6:
        raise ValueError("a corner stopped travelling")
    print(f"1,441 matching poses, peak relative strain {peak:.4%}, Z ranges in metres {travel}",
          flush=True)


def visibility(engine, out):
    """Look through the flag at a point 1.45 m behind its bind plane."""
    for name in ("game", "control"):
        report = out / (name + ".visibility")
        subprocess.run([engine, "framing", name + ".world", "--rules", "rules", "--levels",
                        name + ".levels", "--ticks", "1440", "--only", "10:10",
                        "--target", "body:2@1.455,.84,-1.45", "--also", "body:57",
                        "--reach", "12", "--margin", ".05", "--out", report],
                       cwd=out / "source", check=True)
        with report.open(newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        states = (out / (name + ".states")).read_text().splitlines()
        if len(rows) != 1441 or [r["tick"] + " " + r["hash"] for r in rows] != states:
            raise ValueError(f"{name} framing disagrees with the campaign")
        hits = centres = 0
        for row in rows:
            if row["parts_1"] != "0" or ":" in row["rays_1"]:
                raise ValueError("the top corner obstructed itself")
            if row["state"] != "sample" or int(row["parts"]) != int(name == "game"):
                raise ValueError(f"wrong part count or missing sample at tick {row['tick']}")
            rays = row["rays"].split(",")
            if len(rays) != 15 or any(c != "." and not c.startswith("10:") for c in rays):
                raise ValueError(f"unexpected obstruction at tick {row['tick']}")
            hits += sum(c != "." for c in rays)
            centres += rays[7] != "."
        print(f"{name} crossings {hits}/21615, blocked centres {centres}/1441", flush=True)
        if name == "game":
            if not (0 < centres < 1441 and centres < hits < 21615):
                raise ValueError("the moving cloth must cross the centre and clear it")
        elif hits:
            raise ValueError("an absent drawing blocked the shot")


def check(engine, out):
    out.mkdir()
    source = out / "source"
    make(source)
    world = (source / "game.world").read_text().splitlines(keepends=True)
    visible = [line for line in world if line.startswith("10.deform ")]
    if len(visible) != 1:
        raise ValueError("expected one flag")
    world.remove(visible[0])
    (source / "control.world").write_text("".join(world))
    for name in ("game", "control"):
        (source / f"{name}.levels").write_text(
            f"levels 1\nlevel room {name}.world\nlevels.complete\n")
        subprocess.run([engine, "run", name + ".world", "--rules", "rules", "--levels",
                        name + ".levels", "--ticks", "1440", "--watch", "stretch,body:17,body:57",
                        "--trace", out / (name + ".tsv"), "--hashes", out / (name + ".states")],
                       cwd=source, check=True)
    for suffix in ("tsv", "states"):
        same(out / ("control." + suffix), out / ("game." + suffix))
    motion(out / "game.tsv")
    visibility(engine, out)

    common = ["game.world", "--rules", "rules", "--render", "pbr", "--size", "960x540"]
    subprocess.run([engine, "film", *common, "--ticks", "720", "--out", out / "film",
                    "--hashes", out / "film.states"], cwd=source, check=True)
    subprocess.run([engine, "build", *common, "--target", "native", "--out", out / "stage"],
                   cwd=source, check=True)
    player = out / "relocated"
    (out / "stage" / "linux").rename(player)
    # Keep only the external movie encoder on the executable search path.
    encoder = shutil.which("ffmpeg")
    if not encoder:
        raise FileNotFoundError("ffmpeg")
    tools = out / "tools"
    tools.mkdir()
    (tools / "ffmpeg").symlink_to(Path(encoder).resolve())
    env = dict(os.environ, PATH=str(tools))
    for key in ("ENG_TSC", "NODE_PATH", "AUTEUR_ENGINE"):
        env.pop(key, None)
    subprocess.run([player / "game", "--film", "720", "--out", out / "shipped",
                    "--hashes", out / "shipped.states"], cwd=player, check=True, env=env)
    compare_film(out)


def compare_film(out):
    same(out / "film.states", out / "shipped.states")
    hashes = (out / "film.states").read_text().splitlines()
    if [int(line.split()[0]) for line in hashes] != list(range(721)):
        raise ValueError("expected 721 states")
    frames = [f"tick_{i:06}.png" for i in range(721)]
    for name in ("film", "shipped"):
        if sorted(p.name for p in (out / name).glob("tick_*.png")) != frames:
            raise ValueError(f"missing or extra pictures in {name}")
    for frame in frames:
        same(out / "film" / frame, out / "shipped" / frame)
    print(f"721 identical PBR pictures and states, final {hashes[-1]}")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("engine", type=Path)
    args.add_argument("new_out", type=Path)
    opts = args.parse_args()
    check(opts.engine.resolve(strict=True), opts.new_out.resolve())
