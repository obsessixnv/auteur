"""Generate a review take of the upstream combat study, dressed or as it was.

The simulation, drill, stage and contact readings are those of
scenes/combat/make.py. This fixture only selects the lens and, unless
--plain is given, replaces the drawings with the wardrobe.
"""
import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from authoring.project import require
from scenes.combat import make as combat

SHOTS = ("duel", "portrait", "profile", "shoulder", "hands", "boots", "torso", "stand", "orbit")


def shot_name(shot):
    parts = shot.split(":")
    require(parts[0] in SHOTS and len(parts) <= 3, f"Unknown shot {shot}. Choose from {', '.join(SHOTS)}")
    require(parts[0] == "duel" or (len(parts) > 1 and parts[1] in ("100", "200")),
            "Name the actor, for example portrait:100 or orbit:200:90")
    return shot


def retarget(folder, shot, hold=False):
    """Point an existing take at another review lens. States do not change."""
    folder = Path(folder)
    kept = folder/"study.main.ts"
    if not kept.exists():
        kept.write_text((folder/"rules"/"main.ts").read_text())
    main = kept.read_text()
    run = re.search(r"const result = (\w+)\(w,(.+?),(\{.*\})\)\n", main)
    view = re.search(r"const view = (\w+)\(result\.actors\)", main)
    require(run and view, "The upstream study rule changed. Update this fixture")
    text = (HERE/"shots.ts").read_text().replace("WARDROBE_SHOT", shot_name(shot))
    text = text.replace("WARDROBE_HOLD", "true" if hold else "false")
    text = text.replace("WARDROBE_WIDE", view[1])
    main = main.replace(run[0], f"const result = {run[1]}(w,wardrobeHold ? wardrobeIdle : {run[2]},{run[3]})\n")
    main = main.replace(view[0], "const view = wardrobeView(w,result.actors)")
    (folder/"rules"/"shots.ts").write_text(text)
    (folder/"rules"/"main.ts").write_text(main)


def make(out, *, plain=False, shot="duel", hold=False, draft=False, outfits=None, sway=False, **study):
    """Write one take. Extra keywords go to scenes.combat.make.make."""
    out = Path(out)
    combat.make(out, draft=draft, **study)
    if not plain:
        from authoring import wardrobe
        wardrobe.dress(out, draft=draft, outfits=outfits, sway=sway)
    if not study.get("fragment"):
        retarget(out, shot, hold)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--plain", action="store_true", help="keep the upstream suits for comparison")
    parser.add_argument("--shot", default="duel", help="duel, portrait:100, shoulder:200, orbit:100:90 ...")
    parser.add_argument("--hold", action="store_true", help="both actors keep their stance")
    parser.add_argument("--draft", action="store_true", help="quick low-resolution maps")
    parser.add_argument("--sway", action="store_true", help="cloth trails the body on pivots of its own")
    parser.add_argument("--gate", type=Path, help="include a generated gate/gate.fragment")
    parser.add_argument("--impact", action="store_true", help="include impact responses")
    parser.add_argument("--lunge", metavar="ACTION", help="the authored Step or Hold")
    parser.add_argument("--wall", action="store_true")
    parser.add_argument("--fragment", action="store_true", help="a dressed combat.fragment for a host scene")
    args = vars(parser.parse_args())
    args = {k: v for k, v in args.items() if v not in (None, False) or k in ("plain", "hold", "draft", "sway")}
    make(**args)
