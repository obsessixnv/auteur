"""Verify the district swap. Optionally pair native PBR views at identical lenses."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authoring.art_direction.pairs import compare
from authoring.project import ENGINE, digest, read, require, require_engine


# Eye, target and vertical field of view. Keep the low views well below
# a walking lens to expose vertical faces, chipped shoulders and reflections.
VIEWS = [
    ("Approach", (.25, 2.26, 13.41), (.1, 1.24, -2.77), 53),
    ("Inlay", (3.88, 2.73, 4.18), (0, .28, -.93), 51),
    ("Centre", (-.31, .485, .82), (.41, .03, -.78), 43),
    ("Drain", (3.65, .43, 4.14), (4.13, .01, 2.72), 39),
    ("Quay", (-.7, .45, 14.14), (-.09, 0, 12.76), 39),
]


def verify(control, paved):
    a, b = [read(root/"report.json") for root in (control, paved)]
    require(a["triangles"] < b["triangles"] <= a["budget"], "Expected the full district pair")
    require(digest(control/"navigation.ts") == digest(paved/"navigation.ts"),
            "The routes, supports or obstacles changed")

    def layout(root):
        nav = read(root/"navigation.json")
        # A new arrangement changes which point is closest to the bottom
        # of a joint. Every other field describes the same physical route.
        for path in nav["paths"]:
            require(path.pop("max_error") <= .01, "Visible support differs by over 1 cm")
            path.pop("worst_at")
            path.pop("source")
        return nav

    require(layout(control) == layout(paved), "The district layout changed")
    require([(m["id"], m["material"]) for m in a["models"]] ==
            [(m["id"], m["material"]) for m in b["models"]], "Different model slots")
    changed = {m["id"] for m in a["models"] if m["material"] == "paving"}
    require(changed, "Missing paving")
    skip = {f"{i}.relief" for i in changed}

    def rows(root):
        return [s for s in (root/"gate.fragment").read_text().splitlines()
                if s.partition(" ")[0] not in skip]

    require(rows(control) == rows(paved), "Expected identical bodies, lighting and collision")
    # The inlay and rails share a batch. Keep both intact while changing
    # the flagstones, their bedding, the iron grating and the five maps.
    stems = {f"mesh_{i}" for i in changed | {10064, 10096}}
    require({p.name for p in (control/"gate").iterdir()} ==
            {p.name for p in (paved/"gate").iterdir()}, "Different asset inventory")
    for p in (control/"gate").iterdir():
        if p.stem not in stems and not p.name.startswith("paving_"):
            require(digest(p) == digest(paved/"gate"/p.name), f"Unexpected change in {p.name}")
    print(f"Matched {len(b['models'])} batches, navigation, inlay and lighting")
    print(f"Triangles {a['triangles']:,} → {b['triangles']:,}")


def pictures(control, paved, out):
    require_engine(ENGINE)
    require(not out.exists() and not out.is_symlink(), "Choose a new comparison directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        stage = work/"survey.world"
        for label, root in (("control", control), ("paved", paved)):
            shutil.copytree(root/"gate", work/"gate")
            (work/label).mkdir()
            fragment = (root/"gate.fragment").read_text()
            for name, eye, target, fov in VIEWS:
                lens = (f"1.view {fov}\n1.position {' '.join(map(str, eye))}\n"
                        f"1.target {' '.join(map(str, target))}\n")
                stage.write_text(fragment + lens + "world.complete\n")
                subprocess.run([ENGINE, "survey", stage, "--pictures", "0", "--view", "1",
                                "--render", "pbr", "--size", "1280x720", "--step", "5",
                                "--out", work/label/name], check=True, timeout=120)
            shutil.rmtree(work/"gate")
        groups = [(name, work/"control"/name, work/"paved"/name) for name, *_ in VIEWS]
        report = compare(out, groups, labels=("Control", "Flagstone"),
                         title="District paving", same_state=True)
        require(all(p["changed"] for p in report["pairs"]), "A camera missed the change")
    print(out/"index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("paved", type=Path)
    parser.add_argument("--pictures", type=Path, help="new directory for the paired views")
    args = parser.parse_args()
    verify(args.control, args.paved)
    if args.pictures:
        pictures(args.control, args.paved, args.pictures)
