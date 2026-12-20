"""Inspect two native camera surveys side by side, including their original pixels."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from ..margins import scanlines
from ..project import destination, require
from .buffer import CELL, decode


def _read(path, limit):
    require(not path.is_symlink() and path.is_file(), f"Expected a local file at {path}")
    with path.open("rb") as stream:
        data = stream.read(limit+1)
    require(len(data) <= limit, f"File too large at {path}")
    return data


def _shot(path, folder):
    data = _read(path, 64 << 20)
    survey = decode(data)
    h = survey.header
    require(survey.luma, f"Render the survey in colour at {path}")
    png = _read(path.with_suffix(".png"), 40 << 20)
    width, height, step = h["width"], h["height"], h["step"]
    # Each native cell ends with four bytes from the original PNG.
    # Check all of them, including the final partial row and column.
    index = len(data) - CELL.size*len(survey.luma) + CELL.size-4
    next_y = min(step//2, height-1)
    xs = [4*min(x+step//2, width-1) for x in range(0, width, step)]
    for y, row in enumerate(scanlines(png, width, height, width)):
        if y != next_y:
            continue
        for x in xs:
            if row[x:x+4] != data[index:index+4]:
                raise ValueError(f"PNG differs from camera survey at {path} pixel {x//4}, {y}")
            index += CELL.size
        next_y = min(y+step, height-1)
        if index >= len(data):
            next_y = height
    require(index == len(data)+CELL.size-4, f"Incomplete image at {path}")
    digest = sha256(png).hexdigest()
    filename = digest+".png"
    (folder/filename).write_bytes(png)
    source = dict(image=filename, sha256=digest, survey=sha256(data).hexdigest(),
                  state=h.pop("state"), profile=h.pop("profile"), level=h.pop("level"))
    return h, source, survey.luma


def _find(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), f"Expected a survey folder at {root}")
    keys = set()
    for path in root.rglob("tick_*.survey"):
        keys.add(path.relative_to(root))
        require(len(keys) <= 64, "Choose up to 64 paired surveys")
    require(keys, f"No native surveys in {root}")
    return keys


def write_page(folder, report):
    text = json.dumps(report, indent=2, allow_nan=False)
    (folder/"pairs.json").write_text(text+"\n", encoding="utf-8")
    page = Path(__file__).with_name("pairs.html").read_text(encoding="utf-8")
    (folder/"index.html").write_text(page.replace("/*DATA*/", text.replace("<","\\u003c")),
                                     encoding="utf-8")


def compare(out, groups, labels=("Before","After"), *, title="Picture comparison", same_state=False):
    """Match nested relative survey names, tick, lens, transform and sampling grid."""
    require(1 <= len(groups) <= 16 and len(labels)==2, "Choose 1–16 sets and two labels")
    report = dict(title=title, labels=list(labels), pairs=[])
    with destination(Path(out)) as folder:
        for name, a, b in groups:
            keys = _find(a)
            require(keys == _find(b), f"{name} has different sets of pictures")
            require(len(keys)+len(report["pairs"]) <= 64, "Choose up to 64 paired surveys")
            for key in sorted(keys):
                left, before, x = _shot(Path(a)/key, folder)
                right, after, y = _shot(Path(b)/key, folder)
                require(left==right, f"{name} has different cameras or times at {key}")
                matched = before["state"]==after["state"]
                require(matched or not same_state, f"{name} has different states at {key}")
                delta = [abs(m-n) for m,n in zip(x,y,strict=True)]
                report["pairs"].append(dict(
                    name=name, camera=left, before=before, after=after, same_state=matched,
                    samples=len(delta), changed=sum(d>=8 for d in delta),
                    mean_absolute_luma=sum(delta)/len(delta)))
        write_page(folder, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--pair", nargs=3, action="append", required=True, metavar=("NAME","A","B"))
    parser.add_argument("--labels", nargs=2, default=("Before","After"))
    parser.add_argument("--title", default="Picture comparison")
    parser.add_argument("--same-state", action="store_true", help="Reject any differing state hash")
    args = parser.parse_args()
    try:
        report = compare(args.out, args.pair, args.labels, title=args.title, same_state=args.same_state)
        print(f'{len(report["pairs"])} matched cameras at {args.out/"index.html"}')
    except (OSError,ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
