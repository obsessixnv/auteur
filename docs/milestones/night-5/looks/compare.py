"""Cross-score all three MP4s, then identify unseen frames by reference.
Run from the root with eng and ffmpeg available. Scratch files stay under target.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import random
import shutil
import subprocess as sp
import tempfile

NAMES = ["stylised", "semi-realistic", "realistic"]
HERE = Path(__file__).parent
ROOT = Path(os.environ.get("LOOK_RUN", "target/check-look"))
ROOT.mkdir(parents=True, exist_ok=True)
ENG = Path(os.environ.get("ENG", "target/debug/eng")).resolve()


def film(name):
    return HERE.parent / "films" / (name + ".mp4")


def judge(clip, reference, dest, review=None):
    cmd = [ENG, "look", clip, "--against", reference, "--out", dest]
    if review:
        cmd.extend(["--review", review])
    result = sp.run(cmd, check=True, stdout=sp.PIPE, text=True, timeout=90)
    with (dest / "frames.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return result.stdout, rows


def cross(data):
    name, target, scratch = data
    m = scratch / f"{name}-{target}"
    text, rows = judge(film(name), Path("scenes/look") / target / "brief", m,
                       HERE / name / "assessment.md" if name == target else None)
    if len(rows) != 241:
        raise ValueError(f"{name} has {len(rows)} frames")
    if name == target:
        for report in ["report.md", "frames.tsv"]:
            if (m / report).read_bytes() != (HERE / name / report).read_bytes():
                raise ValueError(f"{name} {report} changed")
    return f"{name} vs {target} {text.splitlines()[0]}"


def extract(task):
    name, root = task
    out = root / name
    out.mkdir()
    sp.run(["ffmpeg", "-v", "error", "-i", film(name), "-fps_mode", "passthrough",
            "-start_number", "0", "-threads", "1", out / "%03d.png"], check=True)


def trial(task):
    seed, folder = task
    r = random.Random(seed)
    chosen = r.sample(range(3), 3)
    refs, cut = folder / str(seed) / "refs", folder / str(seed) / "film"
    refs.mkdir(parents=True)
    cut.mkdir()
    (refs / "look.md").write_text("Compare with the three rendered Alpine scenes.")
    examples = []
    for index, scene in enumerate(chosen):
        frame = r.randrange(241)
        examples.append(frame)
        shutil.copyfile(folder / NAMES[scene] / f"{frame:03}.png", refs / f"{index}.png")
    expected = []
    for take in range(4):
        for index in r.sample(range(3), 3):
            frame = r.choice([i for i in range(241) if abs(i - examples[index]) > 50])
            picture = folder / NAMES[chosen[index]] / f"{frame:03}.png"
            shutil.copyfile(picture, cut / f"tick_{len(expected):06}.png")
            expected.append(index + 1)
    _, rows = judge(cut, refs, folder / str(seed) / "scored")
    actual = [int(f["match"]) for f in rows]
    return seed, examples, expected, actual


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT) as temp, ThreadPoolExecutor(4) as pool:
        base = Path(temp)
        print("All pairs, diagonal report and rows checked byte for byte")
        for summary in pool.map(cross, [(n, v, base) for n in NAMES for v in NAMES]):
            print(summary)
        list(pool.map(extract, [(n, base) for n in NAMES]))
        errors = []
        correct = 0
        for seed, samples, expected, actual in pool.map(trial, [(i, base) for i in range(51201, 51221)]):
            held = sum(a == b for a, b in zip(expected, actual))
            print(seed, "reference frames", samples, held, "of", len(expected))
            correct += held
            if expected != actual:
                errors.append((seed, expected, actual))
        print("all cuts matched in", 20 - len(errors), "of 20 sequences,", correct, "of 240 frames")
        if errors:
            raise ValueError(errors)
