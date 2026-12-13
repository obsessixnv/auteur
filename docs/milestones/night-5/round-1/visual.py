"""Replay the critic's inverted, invisible and wrong-track pictures on eng.

Run from the root with a local FFmpeg installation and a graphics device.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

FILMS = Path(__file__).parent.parent / "films"
ENG = Path(os.environ.get("ENG", "target/debug/eng")).resolve()
NAMES = ["realistic", "semi-realistic", "stylised", "sonnenpass", "first-lift"]


def run(cmd, failure=None):
    r = sp.run(cmd, text=True, capture_output=True, timeout=90)
    if failure:
        if not r.returncode or failure not in r.stderr:
            raise ValueError([cmd, failure, r.returncode, r.stdout[:300], r.stderr[:300]])
    elif r.returncode:
        raise ValueError([cmd, r.returncode, r.stderr[:450]])
    return r.stdout


def movie(*args):
    run(["ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1",
         "-threads", "1", *args[:-1], "-threads", "1", args[-1]])


def trial(parent, seed):
    name = NAMES[seed % 5]
    frame = (seed * 97) % 221 + 10
    fault = (seed * 41) % 8 + 1
    base = parent / str(seed)
    refs, cut = base / "refs", base / "cut"
    refs.mkdir(parents=True)
    cut.mkdir()
    (refs / "look.md").write_text("Match the orientation and composition of the attached image.")
    movie("-i", FILMS / f"{name}.mp4", "-vf",
          f"select=gte(n\\,{frame-fault}),scale=256:144:flags=area", "-fps_mode",
          "passthrough", "-start_number", "0", "-frames:v", "10", cut / "tick_%06d.png")
    sample, still = cut / f"tick_{fault:06d}.png", refs / "right.png"
    shutil.copyfile(sample, still)
    cmd = [ENG, "look", cut, "--against", refs, "--out", base / "measured"]
    original = run(cmd)
    if "orientation" in original:
        raise ValueError((seed, "false alarm"))
    note = base / "blank.md"
    note.write_text(f"for {original.split()[1]}\nrating 10\n.\n")
    run([*cmd, "--review", note], "written comparison")
    movie("-i", still, "-vf", "vflip", "-frames:v", "1", base / "flipped.png")
    shutil.copyfile(base / "flipped.png", sample)
    output = run(cmd)
    report = (base / "measured/report.md").read_text()
    with (base / "measured/frames.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    marked = [int(r["index"]) for r in rows if r.get("orientation")]
    if (len(rows) != 10 or marked != [fault] or "vertical flip" not in report
            or f"tick {fault} first" not in report or "orientation" not in output):
        raise ValueError((seed, fault, marked, report[:300]))
    movie("-i", still, "-vf", "format=rgba,colorchannelmixer=aa=0",
          "-frames:v", "1", base / "invisible.png")
    shutil.copyfile(base / "invisible.png", sample)
    run(cmd, "transparent pixels")
    shutil.copyfile(still, sample)
    shutil.copyfile(base / "invisible.png", still)
    run(cmd, "transparent pixels")
    shutil.copyfile(sample, still)
    fake = base / "alternate.mp4"
    movie("-loop", "1", "-framerate", "10", "-i", still, "-f", "lavfi", "-i",
          "color=c=black:s=256x144:r=10", "-t", "1", "-map", "0:v", "-map", "1:v",
          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "10", "-disposition:v:0",
          "0", "-disposition:v:1", "default", fake)
    run([*cmd[:2], fake, *cmd[3:]], "exactly one video track")
    return f"{seed:02} {name} frame {frame} flagged {fault}/10, no false positive, hidden RGB and alternate track refused"


def retake(path):
    def take():
        return {p.name: hashlib.sha256(p.read_bytes()).digest() for p in path.iterdir()}
    args = [ENG, "film", "scenes/echo/game.world", "--size", "320x180", "--out", path]
    run([*args, "--ticks", "9", "--rules", "scenes/echo/rules"])
    before = take()
    if "timeline.wav" not in before or "tick_000009.png" not in before:
        raise ValueError(before.keys())
    run([*args, "--ticks", "3"], "fresh directory")
    if take() != before:
        raise ValueError("the refused take changed a previous recording")
    print("short silent retake refused, all previous audio, video and pictures intact")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="target") as temp, ThreadPoolExecutor(3) as pool:
        for line in pool.map(lambda s: trial(Path(temp), s), range(1,21)):
            print(line)
        print("20/20 reflected shots identified, 20/20 upright controls clear")
        print("20/20 empty reviews, 40/40 transparent images, 20/20 ambiguous movies refused")
        retake(Path(temp)/"retake")
