"""Split the large surfaces by material family and by how they move."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from struct import Struct
import subprocess
from tempfile import TemporaryDirectory

from atelier.cut import LIB, Form, add, cross, frame, mesh, mul, unit
from . import CROWN, FIRST

# Every tuft has one tightly furled flower. Each of its five petals
# opens around a separate axis at that flower's own receptacle.
# Parent, centre, outward normal, length, unfurl age.
FLOWERS = (
    (16, (-507, 942, 216), (.11, .779, .618), 32, 127),
    (1, (-1186, 1568, -119), (-.551, .35, .76), 77, 102),
    (1, (-988, 2158, -262), (-.51, .33, .77), 93, 112),
    (2, (1112, 1844, -795), (.52, .22, .89), 78, 115),
    (1, (-604, 2610, -187), (-.14, .43, .81), 71, 122),
    (2, (699, 2281, -722), (.62, .31, .75), 89, 128),
    (1, (-822, 2962, -431), (-.51, .57, .81), 92, 130),
    (2, (992, 2733, -529), (.47, .44, .9), 94, 135),
    (1, CROWN, (-.41, .531, .71), 103, 138),
    (2, (542, 3028, -501), (.55, .42, .62), 91, 143),
    (2, (129, 3426, -537), (.214, .77, .35), 86, 149),
)


def petal(i, j):
    from math import cos, pi, sin
    holder, centre, normal, width, delay = FLOWERS[i]
    axis = unit(normal)
    x, y, z = frame(axis)
    a = 2*pi*j/5+i*.847
    out = add(mul(x, cos(a)), mul(z, sin(a)))
    arm = cross(axis, out)
    return 17+i*5+j, add(centre, mul(out, width*.036)), (out, arm, axis)


def _data(data):
    return json.dumps(data, separators=(",", ":"), allow_nan=False)


def _action(at):
    joints = [(0, -70, 0), (-684, 247, -232), (741, 239, -979),
              (-548, 754, -83), (487, 737, -771), (-171, 651, 1), (156, 657, -126)]
    seed = FLOWERS[0][1]
    source = Path(__file__).with_name("action.ts").read_text()
    source = source.replace("/* AT */[0, 0, 0]", _data(at))
    pose = "console.log(JSON.stringify(orchardTwig(%s, 0, 0)))" % _data(seed)
    trace = subprocess.run(["node", "--input-type=commonjs-typescript", "-"],
                           text=True, input=source+"\n"+pose, check=True, stdout=subprocess.PIPE,
                           timeout=30)
    joints.extend(tuple(p) for p in json.loads(trace.stdout))
    joints.append(seed)
    flowers = []
    for i, (holder, centre, _, _, delay) in enumerate(FLOWERS):
        for j in range(5):
            n, pos, (_, axis, _) = petal(i, j)
            if n != len(joints):
                raise ValueError("The petal controls must be consecutive")
            joints.append(pos)
            flowers.append([holder, delay+((j*7+i)%9), *axis])
    source = source.replace("/* JOINTS */[]", _data(joints))
    source = source.replace("/* FLOWERS */[]", _data(flowers))
    return source, dict(enumerate(joints))


class Knot:
    def __init__(self, base, draft):
        self.base, self.draft = base, draft
        self.source, self.pos = _action(base)
        self.centres = {i: mul(p, .001) for i, p in self.pos.items()}
        self.books = [mesh.Atlas("root_"+tag, 896 if draft else size) for tag, size in
                      (("fibre", 2048), ("edge", 2048), ("bloom", 1792))]
        self.forms = []

    def form(self, name, page, mount, skin=None):
        """Mount can be a single pivot, or a chain starting with the owner."""
        args = dict(bone=mount) if type(mount) is int else dict(bones=list(mount))
        p = mesh.Part(name, "Briar Knot "+name, self.books[page], self.centres, **args)
        f = Form(p, skin=skin)
        self.forms.append(f)
        return f

    def sculpt(self):
        from .timber import rise
        from .lien import singer
        from .edge import blades
        from .blossom import blossom
        rise(self)
        singer(self)
        blades(self)
        blossom(self)

    def colour(self, root):
        with TemporaryDirectory(dir=root) as work:
            folder, files = Path(work), []
            if not self.draft:
                path = folder/"witness"
                record = Struct("<9f")
                with path.open("wb") as target:
                    for shape in self.forms:
                        # Keep opening petals bright on the inside.
                        if shape.part.name == "petals":
                            continue
                        points = [v[0] for v in shape.part.verts]
                        for i, j, k in shape.part.tris:
                            target.write(record.pack(*points[i], *points[j], *points[k]))
                files.append(str(path))

            def paint(book):
                dest = [str(root/f"{book.name}_{k}.png") for k in ("colour", "normal", "orm")]
                job = dict(size=book.size, seed=34962, charts=[c.job() for c in book.charts],
                           occluders=files, rays=28, reach=.197, bias=.0045, shade=.79, out=dest)
                script = folder/(book.name+".json")
                script.write_text(_data(job))
                del job
                subprocess.run(["node", LIB/"wardrobe"/"bake.mjs", script], check=True)

            with ThreadPoolExecutor(max_workers=3) as pool:
                list(pool.map(paint, [a for a in self.books if a.charts]))

    def finish(self, dest):
        folder = dest/"knot"
        folder.mkdir(parents=True, exist_ok=True)
        rules = dest/"rules"
        rules.mkdir(parents=True, exist_ok=True)
        (rules/"knot.ts").write_text(self.source)
        count = sum(len(f.part.tris) for f in self.forms)
        if count > 220_000:
            raise ValueError(f"{count} triangles at the Knot")
        for a in self.books:
            if a.charts:
                a.pack()
        records = ["value.briar_knot_active 0"]
        for i, p in self.centres.items():
            n = FIRST+i
            xyz = " ".join(f"{v:.10g}" for v in add(p, self.base))
            records.extend([f"{n}.body static", f"{n}.shape ball .007",
                            f"{n}.collision off", f"{n}.position {xyz}"])
        owner = FIRST+80
        for f in self.forms:
            if not f.part.tris:
                continue
            p = f.part
            parts = p.write(folder)
            if p.bones:
                keys = " ".join(str(FIRST+j) for j in p.bones[1:])
                records.append(f"{FIRST+p.bones[0]}.deform knot/{p.name}.gltf {keys}")
            else:
                for name, _ in parts:
                    records.extend([f"{owner}.mount {FIRST+p.bone}", f"{owner}.model knot/{name}.gltf"])
                    if p.name == "seed":
                        records.append(f"{owner}.emission 2.2 .88 .122")
                    owner += 1
        self.colour(folder)
        return "\n".join(records)+"\n"
