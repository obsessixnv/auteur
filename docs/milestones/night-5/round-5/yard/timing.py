"""Time the three Yard films and verify each warm run against all the PNGs.

Run from the checkout after eng film has recorded each look. ENG and TIMER
can select binaries from the same build. Use --out for another set of logs.
"""
import argparse
import os
from pathlib import Path
from statistics import fmean
import subprocess

ENG = os.getenv("ENG", "target/release/eng")
TIMER = os.getenv("TIMER", "target/release/examples/yard")
LOOKS = ("stylised", "semi-realistic", "realistic")
ROOT = Path("target/night5-codex/r5/yard")


def reference(folder, args, out):
    """Check the whole take before timing. A stale tail or gap must fail."""
    film = folder / args.film
    trace = folder / f"{args.film}.hashes"
    names = [f"tick_{tick:06d}.png" for tick in range(args.ticks + 1)]
    if sorted(p.name for p in film.glob("tick_*.png")) != names:
        raise ValueError(f"{film} needs every PNG from 0 to {args.ticks} and no others")
    for name in names:
        with (film / name).open("rb") as png:
            header = png.read(24)
        w, h = (int.from_bytes(header[i:i+4], "big") for i in (16, 20))
        if f"{w}x{h}" != args.size:
            raise ValueError(f"{film / name} is {w}x{h}, expected {args.size}")
    game = [folder / "yard.world", "--rules", "scenes/look/yard/rules",
            "--inputs", folder / "play.log", "--timeline", folder / "show.timeline",
            "--ticks", str(args.ticks)]
    replay = out / f"{folder.name}-headless.hashes"
    subprocess.run([ENG, "run", *game, "--hashes", replay],
                   stdout=subprocess.PIPE, check=True, timeout=180)
    if replay.read_bytes() != trace.read_bytes():
        raise ValueError(f"{trace} differs from {replay}")
    return game, film, trace


def compare(film, trace, log):
    command = ["ffmpeg", "-v", "error", "-xerror", "-threads", "4", "-start_number", "0",
               "-i", film / "tick_%06d.png", "-f", "rawvideo", "-pix_fmt", "rgba", "-"]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as decode:
        try:
            subprocess.run([TIMER, "--compare", log, trace], stdin=decode.stdout,
                           stdout=subprocess.PIPE, check=True, timeout=180)
            if code := decode.wait(timeout=10):
                raise subprocess.CalledProcessError(code, command)
        finally:
            if decode.poll() is None:
                decode.kill()


def row(log, args):
    lines = log.read_text().splitlines()
    if lines[0] != f"yard {args.size} {args.ticks} {args.render}":
        raise ValueError(f"wrong run in {log}")
    setup = next(line.split()[-2] for line in lines if line.startswith("# setup "))
    frames = [line.split() for line in lines if line.startswith("frame ")]
    if len(frames) != args.ticks:
        raise ValueError(f"{log} has {len(frames)} timed frames")
    step, draw, checks, total = zip(*(map(float, frame[4:]) for frame in frames))
    p95 = sorted(total)[(95 * len(total) + 99) // 100 - 1]
    worst = max(total)
    late = next(line.split(" over ")[0].split()[-1] for line in lines if " warm frames " in line)
    return (f"| [{log.stem}]({log.name}) | {setup} | {fmean(step):.3f} | {fmean(draw):.3f} | "
            f"{fmean(checks):.3f} | {fmean(total):.3f} | {p95:.3f} | {worst:.3f} | "
            f"{total.index(worst)+1} | {1000/fmean(total):.2f} | {late} |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=ROOT)
    parser.add_argument("--style", choices=LOOKS, action="append", help="repeat to select looks")
    parser.add_argument("--render", choices=("pbr", "judge", "rays"), default="pbr")
    parser.add_argument("--film", default="film", help="take directory with a sibling .hashes file")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--ticks", type=int, default=600)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--out", type=Path, help="fresh directory for hashes, timings and summary")
    args = parser.parse_args()
    looks = args.style or LOOKS
    if args.runs < 1 or args.ticks < 1 or len(set(looks)) != len(looks):
        parser.error("supply positive runs and ticks and each look at most once")
    out = args.out or args.root / f"timing-{args.render}"
    out.mkdir(parents=True)
    mode = "PBR" if args.render == "pbr" else args.render
    table = [f"## Yard {mode} at {args.size}", "",
             f"Each run times {args.ticks} consecutive frames. Setup includes settled tick zero. "
             f"Every state matched the headless replay and film. All {args.ticks+1} RGBA "
             "digests per run matched the decoded PNGs.", "",
             "Step averages input lookup, timeline actions, rules and physics. Draw averages "
             "camera placement, rendering and synchronous readback. Checks include both "
             "hashes and buffer recycling. Whole-frame times include all three stages. "
             "Times are in milliseconds. Tick identifies the slowest frame. Late frames "
             "took over 1/60 s. PNG and movie encoding happen separately.", "",
             "| Run | Setup | Step | Draw | Checks | Mean | p95 | Max | Tick | FPS | Late |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for look in looks:
        game, film, trace = reference(args.root / look, args, out)
        for trial in range(1, args.runs + 1):
            log = out / f"{look}-{trial}.txt"
            with log.open("x") as sink:
                subprocess.run([TIMER, *game, "--size", args.size, "--render", args.render],
                               stdout=sink, check=True, timeout=180)
            compare(film, trace, log)
            table.append(row(log, args))
            print(table[-1], flush=True)
    traces = " · ".join(f"[{look}]({look}-headless.hashes)" for look in looks)
    table.extend(["", f"Headless state traces · {traces}"])
    (out / "summary.md").write_text("\n".join(table) + "\n")
    print(out / "summary.md")


if __name__ == "__main__":
    main()
