"""Compare a concept PNG against original frames exported by journey-stills."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
import struct

from ..margins import inflated, scanlines
from ..project import destination, require
from .pairs import _read, write_page


def _digest(value):
    return isinstance(value,str) and re.fullmatch("[0-9a-f]{64}",value)


def _concept(path, folder):
    png = _read(path,40 << 20)
    require(len(png) >= 45 and png[25] in (2,6), "Expected an RGB8 or RGBA8 concept PNG")
    width, height = struct.unpack_from(">II",png,16)
    inflated(png,width,height,3 if png[25]==2 else 4)
    key = sha256(png).hexdigest()
    (folder/(key+".png")).write_bytes(png)
    return dict(image=key+".png", sha256=key, width=width, height=height)


def _frame(root, row, report, folder):
    tick,local,level = row["tick"],row.get("local"),row.get("level")
    require(type(local) is int and 0 <= local <= tick and isinstance(level,str) and level,
            f"Invalid level at tick {tick}")
    key = row.get("hash")
    require(isinstance(key,str) and re.fullmatch("[a-f0-9]{16}",key), f"Invalid state at tick {tick}")
    view = row.get("view")
    require(isinstance(view,str) and len(view.split())==8, f"Invalid view at tick {tick}")
    number,*lens = view.split()
    require(number.isascii() and number.isdecimal() and len(number)<=20 and
            all(isfinite(float(v)) for v in lens) and 0<float(lens[-1])<180,
            f"Invalid camera at tick {tick}")
    name = f"tick_{tick:06}.png"
    require(row.get("file")==name, f"Expected {name}")
    png = _read(root/name,40 << 20)
    digest = sha256(png).hexdigest()
    require(row.get("png_sha256")==digest, f"PNG changed at tick {tick}")
    width,height = report["width"],report["height"]
    pixels = sha256()
    for line in scanlines(png,width,height,width):
        pixels.update(line)
    require(row.get("rgba_sha256")==pixels.hexdigest(), f"Pixels changed at tick {tick}")
    (folder/(digest+".png")).write_bytes(png)
    frame = dict(image=digest+".png", sha256=digest, rgba_sha256=pixels.hexdigest(),
                 state=key, level=level, local=local, profile=report["render"])
    camera = dict(width=width,height=height,tick=tick,view=int(number),fov=float(lens[-1]),pose=view)
    return camera,frame


def reference(concept, stills, out, *, title="Art direction", pictures=None):
    """Preserve both sources. A concept has no game camera, state or luma comparison."""
    root = Path(stills)
    require(root.is_dir() and not root.is_symlink(), "Choose a journey-stills folder")
    raw = _read(root/"report.json",1 << 20)
    meta = json.loads(raw)
    require(isinstance(meta,dict) and isinstance(meta.get("stills"),list), "Expected journey stills")
    keys = ("source","engine","inputs","recording","states_sha256","events_sha256")
    require(all(_digest(meta.get(k)) for k in keys), "Missing journey fingerprints")
    require(all(type(meta.get(k)) is int for k in ("ticks","width","height","pictures","states"))
            and meta["states"]==meta["ticks"]+1 and meta["pictures"]==len(meta["stills"])
            and meta.get("render") in ("pbr","balanced","judge"), "Invalid journey dimensions or profile")
    rows = {}
    for row in meta["stills"]:
        require(isinstance(row,dict) and type(row.get("tick")) is int and
                0 <= row["tick"] <= meta["ticks"] and row["tick"] not in rows, "Invalid or repeated tick")
        rows[row["tick"]] = row
    chosen = list(rows) if pictures is None else list(pictures)
    require(1<=len(chosen)<=64 and all(type(t) is int and t in rows for t in chosen)
            and len(set(chosen))==len(chosen), "Choose 1–64 different ticks in the journey")
    journey = {k:meta[k] for k in keys}
    journey["report_sha256"] = sha256(raw).hexdigest()
    name = meta.get("title")
    require(isinstance(name,str) and name, "Missing game title")
    report = dict(kind="concept",title=title,labels=["Concept","In game"],journey=journey,pairs=[])
    with destination(Path(out)) as folder:
        plate = _concept(Path(concept),folder)
        for t in chosen:
            camera,frame = _frame(root,rows[t],meta,folder)
            report["pairs"].append(dict(name=name,camera=camera,before=plate,after=frame))
        write_page(folder,report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("concept",type=Path)
    parser.add_argument("stills",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--title",default="Art direction")
    parser.add_argument("--pictures",help="Choose ticks in display order, separated by commas")
    args = parser.parse_args()
    try:
        ticks = [int(s) for s in args.pictures.split(",")] if args.pictures is not None else None
        report = reference(args.concept,args.stills,args.out,title=args.title,pictures=ticks)
        print(f'{len(report["pairs"])} game frames with concept art at {args.out/"index.html"}')
    except (OSError,ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
