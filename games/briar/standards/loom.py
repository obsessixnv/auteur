"""One staff and two cuts of wool share a fixed rest frame."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

from atelier.cut import LIB, Form, mesh

from .staff import raise_pole


class Loom:
    def __init__(self, bind, draft):
        self.bind, self.draft = bind, draft
        self.cloth = {}
        self.body = mesh.Part("staff", "Castle Ilex ironwork and halyards",
                              mesh.Atlas("fittings", 512 if draft else 1280), bind, bone=0)
        raise_pole(Form(self.body))

    def weight(self, point):
        """Bilinear weights between neighbouring vertical chains."""
        x, y, _ = point
        left, right = self.bind[1][0], self.bind[2][0]
        u = mesh.clamp((x*.001-left)/(right-left))
        step = self.bind[1][1]-self.bind[3][1]
        height = mesh.clamp(1+(self.bind[1][1]-y*.001)/step, 0, 3)
        lower = min(2, int(height))
        t = height-lower
        def row(i, w):
            if i == 0:
                return [(0, w)]
            return [(2*i-1, (1-u)*w), (2*i, u*w)]
        return row(lower, 1-t)+row(lower+1, t)

    def cut(self, torn):
        from .hang import dress
        name = "winter" if torn else "court"
        part = mesh.Part(name, "House of Ilex embroidered broadcloth",
                         mesh.Atlas(name, 768 if self.draft else 1792), self.bind,
                         bones=list(self.bind))
        dress(Form(part, skin=self.weight), torn)
        total = len(self.body.tris)+len(part.tris)
        if total > 18_000:
            raise ValueError(f"{name} standard uses {total} triangles")
        self.cloth[torn] = part
        return part

    def colour(self, root, part):
        book = part.atlas
        with TemporaryDirectory(dir=root) as work:
            folder, files = Path(work), []
            if not self.draft:
                path = folder/"wool"
                record = struct.Struct("<9f")
                with path.open("wb") as target:
                    # Do not let the other cut leave its shadow on this one.
                    for shape in [self.body, part] if part is not self.body else [part]:
                        points = [v[0] for v in shape.verts]
                        for i, j, k in shape.tris:
                            target.write(record.pack(*points[i], *points[j], *points[k]))
                files.append(str(path))
            dest = [str(root/f"{book.name}_{k}.png") for k in ("colour", "normal", "orm")]
            job = dict(size=book.size, seed=83461, charts=[c.job() for c in book.charts],
                       occluders=files, rays=24, reach=.197, bias=.005, shade=.74, out=dest)
            script = folder/"dye.json"
            script.write_text(json.dumps(job, separators=(",", ":")))
            del job
            subprocess.run(["node", LIB/"wardrobe"/"bake.mjs", script], check=True)

    def save(self, root, styles):
        root.mkdir(exist_ok=True, parents=True)
        parts = [self.body] + [self.cut(torn) for torn in sorted(styles)]
        for p in parts:
            p.atlas.pack()
            if len(p.write(root)) != 1:
                raise ValueError("Standard exceeds a single mesh")
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda p: self.colour(root, p), parts))
