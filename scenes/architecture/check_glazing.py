"""Check the glazing swap and compare freshly lit PBR shots from the quay to the chapel."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authoring.art_direction.buffer import decode
from authoring.art_direction.pairs import compare
from authoring.project import ENGINE, digest, read, require, require_engine


WHEEL, CHAPEL, IRON = 11944, 14344, 14296
# The long shots use the district's own street and gallery views.
DISTANT = [("Quay", 18, WHEEL), ("Gallery", 22, WHEEL)]
# Eye, target and vertical field of view, in metres and degrees.
VIEWS = [
    ("Wheel", WHEEL, (-1.42, 8.82, -4.74), (.02, 8.91, -9.1), 42),
    ("Stairs", CHAPEL, (.164, 3.62, -20.42), (0, 4.57, -26.91), 49),
    ("Lancets", CHAPEL, (-.07, 4.33, -24.41), (0, 4.26, -26.93), 38),
    ("Oblique", CHAPEL, (-1.573, 4.032, -25.161), (-.05, 4.25, -26.93), 39),
    ("Bird", CHAPEL, (.946, 4.428, -25.898), (.94, 4.327, -26.93), 38),
]


def navigation(paved, glazed):
    require(digest(paved/"navigation.ts") == digest(glazed/"navigation.ts"),
            "The routes, supports or obstacles changed")
    a, b = [read(root/"navigation.json") for root in (paved, glazed)]
    require(len(a["sights"]) == len(b["sights"]) == 10, "Expected all ten district sights")
    # Keep every camera and ray fixed. Only the two replaced surfaces can
    # change the first triangle, including the old projecting iron mullion.
    for name in ("gallery", "chapel"):
        sights = [[s for s in plan["sights"] if s["name"] == name] for plan in (a, b)]
        require(all(len(group) == 1 for group in sights), f"Expected one {name} sight")
        (before,), (after,) = sights
        left, right = before.pop("hit"), after.pop("hit")
        if name == "gallery":
            require(left["id"] == right["id"] == WHEEL and left["material"] == "glass"
                    and left["source"] == right["source"] == "fronton/window/lights"
                    and abs(left["distance"]-right["distance"]) <= .01,
                    "The gallery lost the gate rose")
        else:
            old, new = before.pop("source"), after.pop("source")
            require(old == "passage/chapel" and left["source"] == "passage/chapel[1]/mullion"
                    and left["id"] == IRON and left["material"] == "iron"
                    and right["id"] == CHAPEL and right["source"] == new == "passage/lights/toll/glass"
                    and .04 <= right["distance"]-left["distance"] <= .055,
                    "Expected the bell just behind the former centre mullion")
        require(right["material"] == "stained", f"{name} missed the new glass")
    require(a == b, "Navigation or a sightline changed")


def verify(paved, glazed):
    a, b = [read(root/"report.json") for root in (paved, glazed)]
    require(a["triangles"] < b["triangles"] <= a["budget"], "Expected the full district pair")
    require("paving" in a["surfaces"] and "stained" not in a["surfaces"], "Expected paving")
    require(a["surfaces"] == {k: v for k, v in b["surfaces"].items() if k != "stained"},
            "An unrelated material changed")
    navigation(paved, glazed)
    require([(m["id"], m["at"]) for m in a["models"]] ==
            [(m["id"], m["at"]) for m in b["models"]], "A model moved or changed slot")

    lights = {WHEEL, CHAPEL}
    require({m["id"] for m in b["models"] if m["material"] == "stained"} == lights,
            "Expected one stained model in the passage and one over the gate")
    for name in ("gate.fragment", "scene.world"):
        changes = {f"{i}.emission" for i in lights}

        def rows(root):
            return [r for r in (root/name).read_text().splitlines() if r.partition(" ")[0] not in changes]

        require(rows(paved) == rows(glazed), f"A lens, lamp, body or finish changed in {name}")

    def assets(root):
        return {p.name for p in (root/"gate").iterdir()}

    maps = {f"stained_{channel}.png" for channel in ("base", "normal", "finish", "height")}
    require(assets(paved) | maps == assets(glazed), "Expected a single new atlas")
    touched = {f"mesh_{i}" for i in lights | {IRON}}
    for p in (paved/"gate").iterdir():
        if p.stem not in touched:
            require(digest(p) == digest(glazed/"gate"/p.name), f"Unexpected change in {p.name}")
    print(f"Matched {len(b['models'])} batches, navigation, paving, lamps and all lenses")
    print(f"Triangles {a['triangles']:,} → {b['triangles']:,}")


def visible_change(name, before, after, subject):
    # A new bounce field can change a wall even with the whole window hidden.
    # Count only samples where the intended glass is nearest in both pictures.
    a, b = [decode((root/"tick_000000.survey").read_bytes()) for root in (before, after)]
    glass = str(subject)
    samples = [i for i, (x, y) in enumerate(zip(a.slots, b.slots, strict=True))
               if a.owners[x]["id"] == b.owners[y]["id"] == glass]
    changed = sum(abs(a.luma[i]-b.luma[i]) >= 8 for i in samples)
    require(len(samples) >= 16 and changed * 2 >= len(samples),
            f"{name} changed {changed} of {len(samples)} visible glass samples")
    visible = [i for i, slot in enumerate(b.slots) if b.owners[slot]["id"] == glass]
    density = sorted(b.colour_scale[i] for i in visible)
    print(f"{name} changed {changed}/{len(samples)} shared samples on model {glass}, "
          f"p10 {density[len(visible)//10]:.2f} colour texels per pixel")


def pictures(paved, glazed, out):
    require_engine(ENGINE)
    require(not out.exists() and not out.is_symlink(), "Choose a new comparison directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        stage = work/"survey.world"
        shots, lens = DISTANT.copy(), ""
        for i, (name, subject, eye, target, fov) in enumerate(VIEWS, 100):
            shots.append((name, i, subject))
            lens += (f"{i}.view {fov}\n{i}.position {' '.join(map(str, eye))}\n"
                     f"{i}.target {' '.join(map(str, target))}\n")
        for label, root in (("paved", paved), ("glazed", glazed)):
            shutil.copytree(root/"gate", work/"gate")
            rows = lens + (root/"scene.world").read_text()
            stage.write_text(rows)
            irradiance = label+".irr"
            subprocess.run([ENGINE, "bounce", stage, "--include", "10000:19999",
                            "--min", "-20,-5,-34", "--max", "25,16,27", "--grid", "49,23,66",
                            "--samples", "96", "--jobs", "3", "--out", work/irradiance],
                           check=True, timeout=300)
            stage.write_text(f"world.irradiance {irradiance} 1.25\n"+rows)
            subprocess.run([ENGINE, "bounce", stage], check=True, timeout=120)
            (work/label).mkdir()
            for name, i, _ in shots:
                subprocess.run([ENGINE, "survey", stage, "--pictures", "0", "--view", str(i),
                                "--render", "pbr", "--size", "1280x720", "--step", "5",
                                "--out", work/label/name], check=True, timeout=120)
            shutil.rmtree(work/"gate")
        groups = [(name, work/"paved"/name, work/"glazed"/name) for name, *_ in shots]
        report = compare(out, groups, labels=("Amber", "Stained glass"),
                         title="District glazing", same_state=True)
        require(all(p["changed"] for p in report["pairs"]), "A camera missed the change")
        for group, (_, _, subject) in zip(groups, shots, strict=True):
            visible_change(*group, subject)
    print(out/"index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paved", type=Path)
    parser.add_argument("glazed", type=Path)
    parser.add_argument("--pictures", type=Path, help="new directory for baked comparison views")
    args = parser.parse_args()
    verify(args.paved, args.glazed)
    if args.pictures:
        pictures(args.paved, args.glazed, args.pictures)
