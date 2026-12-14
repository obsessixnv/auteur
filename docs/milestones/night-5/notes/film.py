"""Show a recorded pause at tick 100 between consecutive frames of Cima Alta."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory


def make(project, film, out):
    note, = project.glob("review/notes/*/note.json")
    data = json.loads(note.read_text())
    tick = data["tick"]
    images = sorted((project / "editor").glob("frame_*.png"))
    def frame(t):
        return film / f"tick_{t:06}.png"

    exact = note.with_name("picture.png").read_bytes()
    if not (data["rehearsal"] and tick == 100 and len(images) == len(data["text"]) + 2
            and exact == images[-1].read_bytes() == frame(tick).read_bytes()):
        raise ValueError("the saved picture must join the film at the same tick")
    if len({sha256(i.read_bytes()).digest() for i in images}) != len(images):
        raise ValueError("a keystroke or the save was invisible")
    print(f'{len(images)} different pictures at tick {tick}, clean frame matches the film')
    strip = [frame(i) for i in range(tick+1)] + [images[0]] * 20
    # Hold the last line to give the viewer time to read before the train moves.
    strip.extend(i for i in images[1:-1] for _ in range(4))
    strip.extend([images[-2]] * 108 + [images[-1]] * 12)
    strip.extend(frame(i) for i in range(tick+1, 361))
    with TemporaryDirectory(dir="target") as folder:
        for i, image in enumerate(strip):
            (Path(folder) / f"f{i:06}.png").symlink_to(image.resolve(strict=True))
        sp.run(["ffmpeg","-v","error","-n","-framerate","60","-i",f"{folder}/f%06d.png",
                "-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",
                "-movflags","+faststart",out],check=True)
    print(f"{len(strip)} frames, {len(strip)/60:.3f} seconds, editorial typing speed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    cli.add_argument("film", type=Path)
    cli.add_argument("out", type=Path)
    make(**vars(cli.parse_args()))
