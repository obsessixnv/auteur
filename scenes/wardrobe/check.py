"""Verify the wardrobe on the upstream combat study with the pinned engine.

    python3 -B scenes/wardrobe/check.py OUT [--full] [--pictures] [--package]

Three takes of scenes/combat/make.py --impact are written: plain, dressed
and dressed again. Every state, value, sound and contact of the dressed
take must equal the plain one. The drawn joints are then examined on the
recorded poses, the hand equipment against its contact volumes and closed
fists, and the painted maps for flat or black areas. A --fragment --impact
take must receive the same drawings and files as the standalone drill and
give them all back. --pictures needs a graphics adapter and writes split
comparisons of the same states.
"""
import argparse
from math import acos, degrees, radians
from pathlib import Path
import re
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from authoring import wardrobe
from authoring.project import ENGINE, require
from authoring.wardrobe import fit, png
from scenes.combat import check as study, make as combat
from scenes.wardrobe import make as fixture

STEP = 5                         # pictures between joint examinations
EXTREMES = (567,)                # the deepest lean of the drill
STIR, LEAN = radians(8.), radians(50.)   # least swing over the drill, most lean past a pivot's own limit
BLACK, SPREAD = .08, 9.          # share of near-black texels, least tone spread of a map in 8-bit steps
SHOTS = (("portrait:100", True, (40,)), ("portrait:200", True, (40,)), ("shoulder:100", False, (96, 236)),
         ("shoulder:200", False, (150, 567)), ("stand:100:215", True, (40,)), ("stand:200:35", True, (40,)),
         ("torso:100:160", True, (40,)), ("torso:200:320", True, (40,)), ("profile:200", False, (567,)),
         ("duel", False, (150, 507)))
DRAWING = re.compile(r"^\d+\.(deform|model|mount)\s")


def structure(folder, name="scene.world"):
    return [line for line in (folder/name).read_text().splitlines() if not DRAWING.match(line)]


def worn(folder, name="scene.world"):
    """The drawing lines of both actors."""
    lines = [line for line in (folder/name).read_text().splitlines() if DRAWING.match(line)]
    return [line for line in lines if any(base <= int(line.split(".")[0]) < base+wardrobe.SPAN for base in (100, 200))]


def joints(dressed, reference, report, ticks):
    base = report["base"]
    watched = [base+k for k in range(18)]+[swing["id"] for swing in report.get("swings", [])]
    rows = study.replay(dressed, f"pose{base}", "--watch", ",".join(f"body:{n}" for n in watched))
    study.identical(reference, dressed/f"pose{base}.hashes")
    seen = fit.daylight(dressed, report, rows, ticks)
    open_ = {name: worst for name, worst in seen["worst"].items() if worst["open"]}
    for name, worst in open_.items():
        print(f"  OPEN {name}: {worst['open']} rays at picture {worst['tick']}, {worst['pictures']} pictures")
    require(not open_, f"{report['design']} shows daylight at {', '.join(open_)}. First samples {seen['open'][:3]}")
    print(f"{base} {report['design']}: {len(fit.PROBES)} joints closed from {seen['rays']:,} directions "
          f"over {len(ticks)} poses of {seen['triangles']:,} triangles")


def check(out, *, full=False, pictures=False, package=False):
    out = Path(out).resolve()
    out.mkdir(parents=True)
    plain, dressed, again = out/"plain", out/"dressed", out/"again"
    for folder in (plain, dressed, again):
        combat.make(folder, draft=not full, impact=True)
    started = time.time()
    reports = wardrobe.dress(dressed, draft=not full)
    seconds = time.time()-started
    wardrobe.dress(again, draft=not full)
    first, second = fit.manifest(dressed), fit.manifest(again)
    require(first["files"] == second["files"]
            and (dressed/"scene.world").read_bytes() == (again/"scene.world").read_bytes(), "A second build differs")
    print(f"{len(first['files'])} generated files are byte-identical in a second build, {seconds:.0f} s each")
    require(structure(plain) == structure(dressed), "Dressing changed a line that is not a drawing")
    for report in reports:
        base = report["base"]
        ids = [mesh["id"] for mesh in report["meshes"]]
        require(all(base <= n < base+wardrobe.SPAN for n in ids) and len(set(ids)) == len(ids), "Stray drawing ID")
        require(all(mesh["triangles"] <= fit.MESH for mesh in report["meshes"])
                and report["triangles"] <= fit.TRIANGLES, f"{report['design']} exceeds its triangle budget")
        print(f"{base} {report['design']}: {report['triangles']:,} of {fit.TRIANGLES:,} triangles, "
              f"{len(ids)} meshes on IDs {min(ids)} to {max(ids)}")

    reference = study.replay(plain, "first")
    original = study.replay(dressed, "first")
    study.identical(plain/"first.hashes", dressed/"first.hashes")
    require(reference == original, "A value, sound or contact changed")
    watched = [base+slot for base in (100, 200) for slot in (0, 2, 4, 5, 6, 7, 8, 9, 12, 15, 16, 17)]
    poses = study.replay(dressed, "drawn", "--watch", ",".join(f"body:{n}" for n in watched))
    study.identical(plain/"first.hashes", dressed/"drawn.hashes")
    contacts = study.events(original)
    study.observe(contacts, poses, True, dressed/"first.tsv")
    print(f"all {study.TICKS+1} states, values, sounds and {len(contacts)} contacts equal the plain study")

    data = wardrobe.rig(dressed/"rules")
    ticks = sorted(set(range(0, study.TICKS+1, STEP)) | set(EXTREMES) | {tick for tick, *_ in contacts})
    for report, suit, guards in zip(reports, data["suits"], data["guards"]):
        joints(dressed, plain/"first.hashes", report, ticks)
        shield = [surface for surface in guards if surface["body"] == report["base"]+17]
        held = fit.gear(dressed, report, suit, shield)
        print("  hand equipment: " + ", ".join(f"{key} {value*1000:.1f} mm" if "cover" not in key
              else f"{key} {100*value:.0f}%" for key, value in held.items()))
        for name, tone in fit.maps(dressed, report).items():
            require(tone["black"] <= BLACK and tone["spread"] >= SPREAD,
                    f"{name} is flat or black: {tone}")
        tones = fit.maps(dressed, report).values()
        print(f"  colour maps: at most {100*max(t['black'] for t in tones):.1f}% near black, "
              f"tone spread from {min(t['spread'] for t in tones):.0f} of 255")

    wardrobe.undress(again)
    require((again/"scene.world").read_bytes() == (plain/"scene.world").read_bytes()
            and not (again/wardrobe.FOLDER).exists() and not (again/wardrobe.MANIFEST).exists(),
            "Undressing left a trace")
    print("undressed take is byte-identical to the plain one")

    part = out/"fragment"
    combat.make(part, fragment=True, draft=not full, impact=True)
    bare = (part/"combat.fragment").read_bytes()
    before = structure(part, "combat.fragment")
    wardrobe.dress(part, draft=not full)
    require(fit.manifest(part)["files"] == first["files"] and worn(part, "combat.fragment") == worn(dressed)
            and structure(part, "combat.fragment") == before, "A fragment is dressed differently from the drill")
    wardrobe.undress(part)
    require((part/"combat.fragment").read_bytes() == bare and not (part/wardrobe.FOLDER).exists()
            and not (part/wardrobe.MANIFEST).exists(), "Undressing a fragment left a trace")
    print(f"a --fragment --impact take receives the same {len(worn(dressed))} drawings and "
          f"{len(first['files'])} files, and undresses to its original bytes")

    # Cloth on pivots of its own. The pivots and their values are world state, so
    # the hashes are new. Everything the fight decides must stay as it was.
    loose, twin = out/"sway", out/"sway-again"
    for folder in (loose, twin):
        combat.make(folder, draft=not full, impact=True)
    swung = wardrobe.dress(loose, draft=not full, sway=True)
    wardrobe.dress(twin, draft=not full, sway=True)
    require(fit.manifest(loose)["files"] == fit.manifest(twin)["files"]
            and (loose/"scene.world").read_bytes() == (twin/"scene.world").read_bytes(), "A second sway build differs")
    moving = study.replay(loose, "first")
    study.replay(twin, "first")
    study.identical(loose/"first.hashes", twin/"first.hashes")
    own = lambda state: {k: v for k, v in state.items() if not k.startswith("ws")}
    require([(tick, own(state), sound) for tick, state, sound, _ in moving]
            == [(tick, own(state), sound) for tick, state, sound, _ in original],
            "Sway changed a value or sound of the fight")
    require(study.events(moving) == contacts, "Sway changed a contact")
    pivots = [swing for report in swung for swing in report["swings"]]
    require(pivots and all(report["swings"] for report in swung), "An outfit has no hanging cloth")
    for report in swung:
        require(all(mesh["triangles"] <= fit.MESH for mesh in report["meshes"])
                and report["triangles"] <= fit.TRIANGLES, f"{report['design']} exceeds its triangle budget")
        joints(loose, loose/"first.hashes", report, ticks)
    traced = study.replay(loose, "swing", "--watch", ",".join(f"body:{n}" for swing in pivots
                                                                for n in (swing["id"], swing["parent"])))
    widest = {}
    for tick, _, _, pose in traced:
        for swing in pivots:
            a, b = pose[swing["id"]][3:], pose[swing["parent"]][3:]
            angle = 2*acos(min(1., abs(sum(x*y for x, y in zip(a, b)))))
            widest[swing["id"]] = max(widest.get(swing["id"], 0.), angle)
            require(angle <= swing["limit"]+LEAN, f"Pivot {swing['id']} swung {degrees(angle):.0f} degrees on {tick}")
    require(all(angle >= STIR for angle in widest.values()), f"A hanging pivot never stirred: {widest}")
    wardrobe.undress(twin)
    require((twin/"scene.world").read_bytes() == (plain/"scene.world").read_bytes()
            and not (twin/"rules"/wardrobe.SWAY).exists() and not (twin/wardrobe.FOLDER).exists(),
            "Undressing a sway take left a trace")
    print(f"sway: {len(pivots)} hanging pivots repeat in a second build and run, change no value, sound or contact "
          f"of the fight, swing {', '.join(f'{degrees(a):.0f}' for a in widest.values())} degrees at most, "
          "keep every joint closed and undress cleanly")

    if package:
        study.execute(dressed, ENGINE, "build", "scene.world", "--levels", "game.levels", "--rules", "rules",
                      "--target", "native", "--out", out/"build", name="build")
        targets = list((out/"build").iterdir())
        require(len(targets) == 1, "Expected one native package")
        moved = out/"relocated"
        targets[0].rename(moved)
        runner = moved/("game.exe" if sys.platform == "win32" else "game")
        study.execute(out, runner, "--verify", study.TICKS, "--inputs", dressed/"drill.log",
                      "--hashes", "shipped.hashes", "--trace", "shipped.tsv", name="shipped")
        study.identical(plain/"first.hashes", out/"shipped.hashes")
        require(study.table(out/"shipped.tsv") == original, "Package event trace mismatch")
        print("the relocated native package repeats every state, value and sound")

    if pictures:
        (out/"pictures").mkdir()
        spent = {plain: 0., dressed: 0.}
        for shot, hold, wanted in SHOTS:
            name = shot.replace(":", "_")
            for folder in (plain, dressed):
                (folder/"shots").mkdir(exist_ok=True)
                fixture.retarget(folder, shot, hold)
                started = time.time()
                study.execute(folder, ENGINE, "run", "scene.world", "--levels", "game.levels", "--rules", "rules",
                              "--inputs", "drill.log", "--ticks", max(wanted), "--hashes", name+".hashes",
                              "--pictures", ",".join(map(str, wanted)), "--out", folder/"shots"/name,
                              "--render", "pbr", "--size", "1280x720", name=name)
                spent[folder] += time.time()-started
            study.identical(plain/(name+".hashes"), dressed/(name+".hashes"))
            for tick in wanted:
                a, b = (folder/"shots"/name/f"tick_{tick:06}.png" for folder in (plain, dressed))
                require(a.is_file() and b.is_file(), f"SKIPPED picture {name} {tick}. No graphics adapter?")
                png.split(a, b, out/"pictures"/f"{name}_{tick}_split.png")
                png.beside(a, b, out/"pictures"/f"{name}_{tick}_pair.png")
        print(f"split and paired pictures of equal states are in {out/'pictures'}. The {len(SHOTS)} offline runs took "
              f"{spent[plain]:.0f} s plain and {spent[dressed]:.0f} s dressed, loading included")
    print("wardrobe check passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--full", action="store_true", help="2048 px maps and all shading rays")
    parser.add_argument("--pictures", action="store_true", help="render split comparisons, needs graphics")
    parser.add_argument("--package", action="store_true", help="build and verify a relocated native package")
    check(**vars(parser.parse_args()))
