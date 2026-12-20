"""Generate and fit the inhabitants of The Sable Orchard to Auteur's humanoid."""
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path
import json
import struct
import subprocess
from tempfile import TemporaryDirectory
from typing import Iterable

from .cut import LIB, Form, mesh, mul

# The bake, posed opening and installed rule must use one revision.
CLOTH = Path(__file__).with_name("cloth.ts").read_text(encoding="utf-8")

HEIGHT = dict(grafter=1.84, warden=1.92, cutter=1.77, regent=2.45, sealer=1.72)
BUDGET = dict(grafter=145_000, warden=90_000, cutter=90_000, regent=180_000, sealer=90_000)
PIVOTS = ("girdle", "waist", "ribs", "head", "arm_l", "cuff_l", "hand_l",
          "arm_r", "cuff_r", "hand_r", "thigh_l", "shin_l", "sole_l", "thigh_r",
          "shin_r", "sole_r", "weapon", "shield")


def _role(kind):
    """Costume names are explicit. Their rig and equipment stay on the office."""
    return "warden" if kind in ("miller", "cantor", "reeve") else kind


def _mounts(kind):
    for pivot, name in enumerate(PIVOTS):
        if pivot != 17 or _role(kind) == "warden":
            yield pivot, pivot, name
    # The crown follows the head, on a separate chart budget from the face.
    if kind == "regent":
        yield 18, 3, "crown"


def _bones(kind):
    return sorted(_bind()[1]) if kind == "grafter" else list(range(18))


def _typescript(tail):
    code = "\n".join((LIB/"combat"/file).read_text() for file in ("motion.ts", "humanoid.ts"))
    result = subprocess.run(["node", "--input-type=commonjs-typescript", "-"],
                            text=True, input=code+"\n"+tail, stdout=subprocess.PIPE,
                            check=True, timeout=30)
    return json.loads(result.stdout)


@cache
def _bind():
    b = _typescript(CLOTH+"\nconsole.log(JSON.stringify({h: humanoidBlock.height, "
                          "at: humanoidBind(), cloth: briarTailBind()}))")
    centers = {i: (p["x"], p["y"], p["z"]) for i, p in enumerate(b["at"])}
    centers.update({70+i: (p["x"], p["y"], p["z"]) for i, p in enumerate(b["cloth"])})
    return b["h"], centers


def check_attire(out: Path, kinds: Iterable[str]) -> None:
    """Detect an earlier bind pose before copying a pre-baked wardrobe."""
    centers = _bind()[1]
    for kind in sorted(set(kinds)):
        file = out/"atelier"/f"{kind}_cloth.gltf"
        doc = json.loads(file.read_text(encoding="utf-8"))
        bones = _bones(kind)
        if kind == "grafter":
            glove = json.loads((file.parent/"grafter_hand_l.gltf").read_text())
            if not glove.get("skins") or glove["skins"][0]["joints"] != list(range(7)):
                raise ValueError("Rebuild the Grafter with the articulated left glove")
        skin = doc["skins"][0]
        matrices = doc["accessors"][skin["inverseBindMatrices"]]
        # wardrobe.mesh writes absolute root and root-relative children.
        pose = [list(centers[0])]
        pose.extend([v-u for u, v in zip(centers[0], centers[i])] for i in bones[1:])
        if (skin["joints"] != list(range(len(bones))) or matrices["count"] != len(bones)
                or [node.get("translation") for node in doc["nodes"][:len(bones)]] != pose):
            raise ValueError(f"{kind} cloth has a different bind pose. "
                             "Rebuild without --attire or supply a matching wardrobe.")


class Bench:
    def __init__(self, kind, draft):
        self.kind, self.draft = kind, draft
        height, centers = _bind()
        self.centers = dict(centers)
        self.scale = HEIGHT[_role(kind)]/height
        self.hero = kind == "grafter"
        self.regent = kind == "regent"
        self.warden = _role(kind) == "warden"
        self.cutter = kind == "cutter"
        pixels = 2048 if self.hero or self.regent else 1536
        res = 768 if draft else pixels
        self.books = [mesh.Atlas(f"{kind}_{name}", res) for name in ("linen", "plate", "hide")]
        self.skin = mesh.Part(f"{kind}_cloth", f"Briar {kind} sewn layers", self.books[0],
                              self.centers, bones=_bones(kind))
        self.rigid = {}
        for i, pivot, name in _mounts(kind):
            book = 1 if i in (1, 2, 3, 4, 5, 7, 8, 16) else 2
            if self.cutter:
                # The combed pelt has many small UV islands. Give the
                # mask and working edge space on quieter pages.
                book = 1 if i in (2, 4, 7) else 0 if i in (3, 5, 8) else 2
            if self.regent:
                book = 0 if i in (3, 18) else 1 if i in (1, 2, 4, 5, 7, 8, 16) else 2
            if kind == "sealer":
                book = 1 if i in (3, 16) else 2
            self.rigid[i] = mesh.Part(f"{kind}_{name}", f"Briar {kind} {name}",
                                      self.books[book], self.centers, bone=pivot)

    def form(self, pivot):
        part = self.rigid[pivot]
        # Hand equipment has fixed combat dimensions in metres.
        return Form(part, mul(part.origin, 1000), scale=1./self.scale if part.bone in (16, 17) else 1.)

    def seam(self, pivot, weight=None):
        return Form(self.skin, mul(self.centers[pivot], 1000), skin=pivot if weight is None else weight)

    def bake(self, root, parts):
        """The baker sees the weapons apart from the figure to avoid a cast
        shadow from the weapon's bind position appearing in the costume."""
        with TemporaryDirectory(dir=root) as work:
            occluders = []
            if not self.draft:
                face = struct.Struct("<9f")
                for on_weapon in (False, True):
                    path = Path(work)/f"ao_{int(on_weapon)}"
                    with path.open("wb") as file:
                        for part in parts:
                            if (part.bone in (16, 17)) != on_weapon:
                                continue
                            points = [v[0] for v in part.verts]
                            for _, _, chart, *_ in part.verts:
                                chart.scene = int(on_weapon)
                            for a, b, c in part.tris:
                                file.write(face.pack(*points[a], *points[b], *points[c]))
                    occluders.append(str(path))

            def paint(book):
                dest = [str(root/f"{book.name}_{k}.png") for k in ("colour", "normal", "orm")]
                job = dict(size=book.size, seed=31051, charts=[c.job() for c in book.charts],
                           occluders=occluders, rays=28, reach=.145, bias=.0045, shade=.81, out=dest)
                script = Path(work)/(book.name+".json")
                script.write_text(json.dumps(job, separators=(",", ":")))
                del job
                subprocess.run(["node", LIB/"wardrobe"/"bake.mjs", script], check=True)

            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(paint, [a for a in self.books if a.charts]))

    def save(self, root):
        all_parts = [self.skin, *self.rigid.values()]
        total = sum(len(p.tris) for p in all_parts)
        if total > BUDGET[_role(self.kind)]:
            raise ValueError(f"{self.kind} costs {total} triangles, budget {BUDGET[_role(self.kind)]}")
        for atlas in self.books:
            atlas.pack()
        for p in all_parts:
            if len(p.tris) > mesh.LIMIT:
                raise ValueError(f"{p.name} exceeds {mesh.LIMIT} triangles with {len(p.tris)}")
            p.write(root, self.scale)
        self.bake(root, all_parts)


def build(out: Path, kinds: Iterable[str], *, draft: bool) -> None:
    """Bake once per distinct costume. Warden costumes are warden, miller, cantor and reeve."""
    from .costume import dress

    root = Path(out)/"atelier"
    root.mkdir(parents=True, exist_ok=True)
    for kind in sorted(set(kinds)):
        bench = Bench(kind, draft)
        dress(bench)
        bench.save(root)


def equip(kind: str, base: int) -> str:
    """Mount on the 18 posed bodies already supplied for this actor."""
    rest = " ".join(str(base+i) for i in _bones(kind)[1:])
    lines = [f"{base}.deform atelier/{kind}_cloth.gltf {rest}"]
    for i, pivot, name in _mounts(kind):
        if kind == "grafter" and i == 6:
            joints = " ".join(str(base+j) for j in range(76, 82))
            lines.append(f"{base+75}.deform atelier/grafter_hand_l.gltf {joints}")
            continue
        art = base+20+i
        lines.extend([f"{art}.mount {base+pivot}", f"{art}.model atelier/{kind}_{name}.gltf"])
        # Primary rigid pieces on the eleven hurt zones and striking edge.
        if i == pivot and pivot in (1, 2, 3, 4, 5, 7, 8, 10, 11, 13, 14, 16):
            lines.append(f"{base+pivot}.stains mount {art}")
    return "\n".join(lines)+"\n"


def cloth(kind: str, base: int, pose) -> str:
    """Place the trailing cloth and fitted glove at their initial world poses."""
    if kind != "grafter":
        return ""
    initial = _typescript(CLOTH+"\nconsole.log(JSON.stringify(briarDrape("+
                          json.dumps(pose)+", 0, motionVec())))")
    lines = []
    for i, part in enumerate(initial):
        art = base+70+i
        p, q = part["position"], part["rotation"]
        pos = " ".join(f"{p[k]:.10g}" for k in "xyz")
        rot = " ".join(f"{q[k]:.10g}" for k in "xyzw")
        lines.extend([f"{art}.body static", f"{art}.collision off", f"{art}.shape ball .01",
                      f"{art}.position {pos}", f"{art}.rotation {rot}"])
        lines.extend(f"value.pleat_{art}_{axis} 0" for axis in "xyz")
    p, q = pose[6]["position"], pose[6]["rotation"]
    pos = " ".join(f"{p[k]:.10g}" for k in "xyz")
    rot = " ".join(f"{q[k]:.10g}" for k in "xyzw")
    for art in range(base+75, base+82):
        lines.extend([f"{art}.body static", f"{art}.collision off", f"{art}.shape ball .007",
                      f"{art}.position {pos}", f"{art}.rotation {rot}"])
    return "\n".join(lines)+"\n"
