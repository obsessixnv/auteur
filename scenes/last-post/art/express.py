"""Make five joined, chamfered glTF surfaces for the railway parcel game."""
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1]/"look"/"semi-realistic"),
                str(HERE.parents[1]/"look"/"realistic")]
import forms
import paint
from props import BENCH, PARTS
from post_ink import Atlas

SEED = 51071
# Section heights are fractions of the long axis. The other number is
# the distance from the physics surface in millimetres. Keep a continuous
# lower face between the straps so the parcel rests firmly on the bearers.
PROFILES = {
    "express": [(-1., 5), (-.993, 0), (-.94, 0), (-.932, 9),
                (-.765, 9), (-.755, 0), (-.688, 0), (-.678, 9),
                (.678, 9), (.688, 0), (.755, 0), (.765, 9),
                (.932, 9), (.94, 0), (.993, 0), (1., 5)],
    "rack": [(-1., 6), (-.989, 0), (-.855, 0), (-.829, 12),
             (.775, 12), (.833, 0), (.981, 0), (1., 5)],
    "beacon": [(-1., 0), (-.86, 0), (-.827, 14), (.73, 14),
               (.84, 0), (1., 0)],
    "dock": [(-1., 18), (-.3, 0), (.83, 0), (1., 6)],
    "foot": [(-1., 4), (-.9, 0), (.08, 0), (.70, 18), (1., 20)]
}
PROMPTS = {
    "express": "paired alpine express parcel, brass end guards, teal webbing, winged letter",
    "rack": "red enamel parcel rack, ivory chevrons, brass crown",
    "beacon": "receiving pedestal, teal enamel and gold arrows",
    "dock": "post office landing tray, ivory envelope on a green target",
    "foot": "receiving pedestal base, cast steel with a brass lip"
}


def loop(axis, half, t, inset, radius):
    """Trace the chamfered section anticlockwise around the positive axis."""
    o, a, b = [half[(axis+j)%3] for j in range(3)]
    p = o*t
    hi, lo, side = a-inset, -a+inset, b-inset
    if axis == 0:
        lo = -a
    r = min(radius, (hi-lo)*.3, side*.55)
    yz = [(lo+r,-side), (hi-r,-side), (hi,-side+r), (hi,side-r),
          (hi-r,side), (lo+r,side), (lo,side-r), (lo,-side+r)]
    return [(p,y,z) if axis == 0 else (z,p,y) for y,z in yz]


def panel(point, half, i, parcel):
    """Keep both inscriptions legible, with a thin strip for each bevel."""
    x,y,z = [v/d for v,d in zip(point,half)]
    if parcel:
        if i % 2:
            return x if i in (3,5) else -x, (1 if i in (1,3) else -1)*(.94+.05*y)
        return {0: (-x, y), 2: (x, -z), 4: (x,y), 6: (-x,z)}[i]
    if i % 2:
        return .96+.04*x, y
    return {0: (z,y), 2: (x,y), 4: (-z,y), 6: (-x,y)}[i]


def design(name, size, dest, kilograms):
    parcel = name == "express"
    axis = 0 if parcel else 1
    half = [s*.5 for s in size]
    radius = .019 if parcel else .011
    loops = [loop(axis, half, t, mm*.001, radius) for t,mm in PROFILES[name]]
    mesh = forms.Mesh()
    ink = Atlas(name, SEED, kilograms)
    for a, b in zip(loops, loops[1:]):
        for i in range(8):
            j = (i+1) % 8
            corners = [a[i], a[j], b[j], b[i]]
            uv = [ink.side(*panel(p,half,i,parcel), lid=parcel and i in (2,6))
                  for p in corners]
            mesh.face(corners,uv)
    for cap, sign in ((loops[0],-1),(loops[-1],1)):
        points = cap if sign == 1 else cap[::-1]
        uv = []
        for point in points:
            x,y,z = [v/d for v,d in zip(point,half)]
            u,v = (-sign*z,y) if parcel else (x,-sign*z)
            uv.append(ink.end(u,v))
        mesh.face(points,uv)
    for dim, xyz in zip(size, zip(*mesh.positions)):
        assert math.isclose(max(xyz)-min(xyz), dim, abs_tol=1e-8), name
    ink.write()
    mesh.save(name, name)
    (dest/(name+".recipe")).write_text(
        f"provider fixture\nprompt Sonnenpass, {PROMPTS[name]}\nseed {SEED}\n"
        f"scale 1\ntriangles {len(mesh.indices)//3}\ncost 0\n")


def bake(dest):
    forms.MODELS = paint.MODELS = dest
    dimensions = {}
    rows = BENCH.read_text().splitlines()
    kilograms = next(r.split()[1] for r in rows if r.startswith("4.mass "))
    for row in rows:
        key, sep, values = row.partition(".shape box ")
        if sep and int(key) in PARTS:
            name = PARTS[int(key)]
            size = tuple(map(float,values.split()))
            if dimensions.setdefault(name,size) != size:
                raise ValueError(f"{name} cannot fit both parts")
    if set(dimensions) != set(PROFILES):
        raise ValueError("the bench and its designs disagree")
    for name, size in dimensions.items():
        design(name, size, dest, kilograms)


if __name__ == "__main__":
    bake(Path(sys.argv[1]))
