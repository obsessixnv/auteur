"""One figure's equipment: parts, atlases, layer shading and export."""
from array import array
import json
from math import cos, sin, radians
from pathlib import Path
import subprocess
import tempfile

from .mesh import Atlas, Part, add, sub, unit, Y

HERE = Path(__file__).resolve().parent
LEGS = [0, 10, 11, 12, 13, 14, 15]
BODICE = [1, 2, 4, 5, 6, 7, 8, 9]
# Limb groups turned outward before layer shading, so that an arm hanging
# beside the ribs in the bind does not blacken both.
GROUPS = ((4, 5, 6), (7, 8, 9), (10, 11, 12), (13, 14, 15))
SPREAD = (-38., 38., -9., 9.)
NAMES = ("pelvis", "waist", "chest", "head", "larm", "lfore", "lhand", "rarm", "rfore", "rhand",
         "lthigh", "lshin", "lfoot", "rthigh", "rshin", "rfoot", "weapon", "guard")


class Outfit:
    """Collect surfaces for one figure in bind space at the reference height."""
    def __init__(self, name, title, rig, weapon, *, draft=False, sway=False):
        self.name, self.title, self.draft, self.sway = name, title, draft, sway
        self.c = [tuple(p[k] for k in "xyz") for p in rig["bind"]]
        self.block, self.weapon = rig["block"], weapon
        self.atlases, self.parts = {}, {}
        self.swings = []

    def swing(self, part, parent, anchor, length, *, down=(0., -1., 0.), keep=None, stiffness=55., damping=5.5,
              limit=.6, level=.35):
        """A hanging pivot for cloth on a weighted part, or None when sway is off.

        The pivot sits at anchor on its parent slot and trails it as a damped
        pendulum of the given length. down is its rest direction and keep the
        outward direction it may not swing against, both in the parent's
        frame. level is the share of true vertical in the rest direction.
        Weight cloth to the returned slot as to any other.
        """
        if not self.sway:
            return None
        slot = len(self.c)
        self.c.append(tuple(anchor))
        down, keep = unit(down), unit(keep) if keep else None
        part.bones = list(part.bones)+[slot]
        self.swings.append(dict(slot=slot, parent=parent, anchor=tuple(anchor), length=length, down=tuple(down),
                                keep=tuple(keep) if keep else None, stiffness=stiffness, damping=damping,
                                limit=limit, level=level))
        return slot

    def atlas(self, key, size=2048):
        if key not in self.atlases:
            self.atlases[key] = Atlas(f"{self.name}_{key}", 512 if self.draft else size)
        return self.atlases[key]

    def legs(self, atlas="legs"):
        """The weighted mesh owned by the pelvis."""
        return self._part("legs", "Hose, skirts and footwear", atlas, bones=LEGS)

    def bodice(self, atlas="bodice"):
        """The weighted mesh owned by the waist."""
        return self._part("bodice", "Body garment, sleeves and mantle", atlas, bones=BODICE)

    def on(self, slot, atlas=None, prompt=None):
        """Rigid equipment that follows one pivot."""
        if slot >= 16:
            return self._part(NAMES[slot], prompt or "Hand equipment", atlas or "gear", bone=slot,
                              scene=slot-15, gear=True)
        home = "torso" if slot in (1, 2) else "head" if slot == 3 else "arms" if slot < 10 else "lower"
        return self._part(NAMES[slot], prompt or f"Fitted plates and fittings on the {NAMES[slot]}",
                          atlas or home, bone=slot)

    def _part(self, key, prompt, atlas, *, bones=None, bone=None, scene=0, gear=False):
        if key not in self.parts:
            part = Part(f"{self.name}_{key}", f"{self.title}: {prompt}", self.atlas(atlas), self.c,
                        bones=bones, bone=bone, scene=scene)
            if gear:
                part.origin = (0., 0., 0.)
            part.slot = bone if bone is not None else bones[0]
            self.parts[key] = part
        return self.parts[key]

    # -- layer shading pose ---------------------------------------------------
    def _spread(self, p, n, weights, part):
        if part.scene:
            return p, n
        if weights is None:
            shares = [1. if part.bone in group else 0. for group in GROUPS]
        else:
            shares = [sum(w for k, w in weights if part.bones[k] in group) for group in GROUPS]
        q, m = p, n
        for group, angle, share in zip(GROUPS, SPREAD, shares):
            if share <= 0:
                continue
            a = radians(angle)
            pivot = self.c[group[0]]
            d = sub(p, pivot)
            turned = add(pivot, (d[0]*cos(a)-d[1]*sin(a), d[0]*sin(a)+d[1]*cos(a), d[2]))
            q = add(q, tuple(share*(t-s) for t, s in zip(turned, p)))
            tn = (n[0]*cos(a)-n[1]*sin(a), n[0]*sin(a)+n[1]*cos(a), n[2])
            m = add(m, tuple(share*(t-s) for t, s in zip(tn, n)))
        return q, unit(m, Y)

    def bake(self, folder, *, rays=None, jobs=6, keep=None):
        """Pack every atlas, shade the layers and paint the maps."""
        folder = Path(folder)
        work = Path(keep) if keep else Path(tempfile.mkdtemp(prefix="bake-", dir=folder))
        work.mkdir(exist_ok=True, parents=True)
        scenes = {}
        spread = {}          # chart -> (points, normals) in the shading pose
        for part in self.parts.values():
            tris = scenes.setdefault(part.scene, array("f"))
            posed = []
            for p, n, chart, u, v, weights in part.verts:
                q, m = self._spread(p, n, weights, part)
                posed.append(q)
            for a, b, c in part.tris:
                for k in (a, b, c):
                    tris.extend(posed[k])
            # Each chart is a grid in vertex order, so its first appearance
            # supplies the posed copy of the whole grid.
            seen = set()
            for index, (p, n, chart, u, v, weights) in enumerate(part.verts):
                if id(chart) in seen or id(chart) in spread:
                    continue
                seen.add(id(chart))
                count = chart.cols*chart.rows
                if getattr(chart, "planar", False):
                    pairs = [self._spread(q, m, weights, part) for q, m in zip(chart.points, chart.normals)]
                else:
                    pairs = [self._spread(part.verts[index+k][0], part.verts[index+k][1],
                                          part.verts[index+k][5], part) for k in range(count)]
                spread[id(chart)] = pairs
        files = []
        for key in sorted(scenes):
            file = work/f"scene{key}.bin"
            file.write_bytes(scenes[key].tobytes())
            files.append(str(file))
        order = sorted(scenes)
        running = []
        for key, atlas in self.atlases.items():
            density = atlas.pack()
            charts = []
            for chart in atlas.charts:
                record = chart.job()
                pairs = spread[id(chart)]
                r = lambda values: [round(c, 6) for p in values for c in p]
                record["q"] = r([p for p, _ in pairs])
                record["m"] = r([n for _, n in pairs])
                record["scene"] = order.index(chart.scene)
                charts.append(record)
            job = dict(size=atlas.size, seed=255, occluders=files, charts=charts,
                       rays=rays or (10 if self.draft else 40), reach=.19,
                       out=[str(folder/f"{atlas.name}_{kind}.png") for kind in ("colour", "normal", "orm")])
            file = work/f"{atlas.name}.json"
            file.write_text(json.dumps(job, separators=(",", ":")))
            running.append((atlas, density, file))
        active = []
        def wait(process, atlas):
            out, err = process.communicate()
            if process.returncode:
                raise RuntimeError(f"Baking {atlas.name} failed\n{err[-3000:]}")
        for atlas, density, file in running:
            if len(active) >= jobs:
                wait(*active.pop(0))
            active.append((subprocess.Popen(["node", str(HERE/"bake.mjs"), str(file)], text=True,
                                            stdout=subprocess.PIPE, stderr=subprocess.PIPE), atlas))
        for item in active:
            wait(*item)
        if not keep:
            for file in work.iterdir():
                file.unlink()
            work.rmdir()
        return {atlas.name: dict(size=atlas.size, charts=len(atlas.charts), texels_per_metre=round(d, 1))
                for atlas, d, _ in running}

    def write(self, folder, base, size, *, occlusion=True, mounts=20, hang=70):
        """Write meshes after baking. Returns world lines and a mesh table.

        A hanging pivot of swing takes the ID base+hang+k in the order made.
        """
        folder = Path(folder)
        lines, table = [], []
        body = lambda k: base+k if k < len(NAMES) else base+hang+k-len(NAMES)
        path = lambda stem: f"{folder.name}/{stem}.gltf"
        for key, part in self.parts.items():
            gear = part.scene > 0
            part.prune()
            written = part.write(folder, 1. if gear else size, occlusion)
            for index, (stem, triangles) in enumerate(written):
                slot = part.slot
                if part.bones:
                    line = f"{base+slot}.deform {path(stem)} " + " ".join(str(body(k)) for k in part.bones[1:])
                    owner = base+slot
                    lines.append(line)
                elif slot in (3, 16, 17) and index == 0:
                    owner = base+slot
                    lines.append(f"{owner}.model {path(stem)}")
                else:
                    owner = base+mounts+slot+20*index
                    lines += [f"{owner}.mount {base+slot}", f"{owner}.model {path(stem)}"]
                table.append(dict(id=owner, pivot=base+slot, mesh=stem, triangles=triangles,
                                  atlas=part.atlas.name, weighted=bool(part.bones)))
        return lines, table
