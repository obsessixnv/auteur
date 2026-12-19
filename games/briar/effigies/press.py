"""Pack the wax and basalt separately to protect small features in close-up."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import struct
import subprocess
from tempfile import TemporaryDirectory

from atelier.cut import Form, LIB, mesh, mul

from . import MEMORIALS


class Chapel:
    def __init__(self, seat, draft):
        self.seat, self.guest, self.draft = seat, seat.guest, draft
        self.index = MEMORIALS.index(self.guest)
        tag = self.guest.name.lower()
        wax = mesh.Atlas(tag + "_beeswax", 896 if draft else 2048)
        stone = mesh.Atlas(tag + "_plinth", 640 if draft else 1536)
        self.atlases = [wax, stone]

        def stock(name, atlas, pivot=(0, 0, 0)):
            return Form(mesh.Part(tag+"_"+name, f"Briar {tag} {name}", atlas,
                                  {0: mul(pivot, .001)}, bone=0))

        self.wax = stock("votive", wax)
        self.rock = stock("memorial", stone)
        self.pear = stock("graft", wax, self.guest.fruit)
        self.drop = stock("dew", wax, self.guest.tear)
        self.stock = [self.wax, self.rock, self.pear, self.drop]

    def sculpt(self):
        from .altar import dais
        from .devotion import hands
        from .habit import dress
        from .mould import face
        from .offering import branch
        face(self)
        dress(self)
        hands(self)
        branch(self)
        dais(self)

    def triangles(self):
        return sum(len(f.part.tris) for f in self.stock)

    def colour(self, root):
        with TemporaryDirectory(dir=root) as work:
            folder, files = Path(work), []
            if not self.draft:
                path = folder/"witness"
                record = struct.Struct("<9f")
                with path.open("wb") as target:
                    for shape in self.stock:
                        points = [v[0] for v in shape.part.verts]
                        for i, j, k in shape.part.tris:
                            target.write(record.pack(*points[i], *points[j], *points[k]))
                files.append(str(path))

            def paint(book):
                dest = [str(root/f"{book.name}_{k}.png") for k in ("colour", "normal", "orm")]
                job = dict(size=book.size, seed=4935+107*self.index, charts=[c.job() for c in book.charts],
                           occluders=files, rays=32, reach=.187, bias=.0033, shade=.82, out=dest)
                script = folder/(book.name+".json")
                script.write_text(json.dumps(job, separators=(",", ":")))
                del job
                subprocess.run(["node", LIB/"wardrobe"/"bake.mjs", script], check=True)

            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(paint, [a for a in self.atlases if a.charts]))

    def save(self, root):
        for atlas in self.atlases:
            if atlas.charts:
                atlas.pack()
        s = self.seat
        records = s.anchor(0, (0, 0, 0))
        who = s.first + 1
        for form in self.stock:
            if not form.part.tris:
                continue
            saved = form.part.write(root)
            if form is self.pear or form is self.drop:
                offset = 75 if form is self.pear else 76
                pos = self.guest.fruit if form is self.pear else self.guest.tear
                if len(saved) != 1:
                    raise ValueError("Moving decoration exceeds the single mesh limit")
                records.extend(s.anchor(offset, pos))
                records.append(f"{s.first+offset}.model effigies/{saved[0][0]}.gltf")
                if form is self.drop:
                    records.append(f"{s.first+offset}.emission 4.7 2.19 .42")
            else:
                for name, _ in saved:
                    records.extend([f"{who}.mount {s.first}", f"{who}.model effigies/{name}.gltf"])
                    who += 1
        self.colour(root)
        return records
