"""Walking routes for the wax room and its approach, baked from combat solids."""

import json
import math
from pathlib import Path


def _open(a, b, walls, radius):
    """Conservative clearance for a route between two empty corners."""
    for x, z, rx, rz in walls:
        left, right = 0., 1.
        for start, end, centre, margin in ((a[0], b[0], x, rx), (a[1], b[1], z, rz)):
            step = end-start
            if abs(step) < 1e-8:
                if abs(start-centre) <= margin+radius:
                    continue
                break
            t = (centre-start)/step
            half = (margin+radius)/abs(step)
            left, right = max(left, t-half), min(right, t+half)
            if left > right:
                break
        else:
            return False
    return True


def _arcade(terrain):
    x, y, z = terrain.named["face0"]["at"]
    room = next(f for f in terrain.floors if f["w"]<x<f["e"] and f["n"]<z<f["s"] and f["y"]==y)
    front = next(f for f in terrain.floors if f["w"]==room["e"] and f["y"]==y)
    centre = (front["n"]+front["s"])/2
    walls = []
    for box in terrain.obstacles:
        x, z, rx, rz = (box[k] for k in ("x", "z", "rx", "rz"))
        # A flush perimeter wall cannot obstruct a route on its inside.
        if (x <= room["w"]+.01 or x-rx >= front["e"] or
                z <= room["n"]+.01 or z >= room["s"]-.01):
            continue
        # The lintel occupies the doorway only above the fighting plane.
        if abs(x-room["e"])<.01 and abs(z-centre)<.01:
            continue
        walls.append([round(v,5) for v in (x,z,rx,rz)])

    # A clear turn beyond each jamb and pier. Keep the route along the
    # inside of the hall even where the exterior corners are open.
    points = []
    def inside(a, deck):
        return (deck["w"]+.22 < a[0] < deck["e"]-.22 and
                deck["n"]+.42 < a[1] < deck["s"]-.42)
    for x,z,rx,rz in walls:
        if abs(x-room["e"])<.01 and abs(z-centre)>front["s"]-front["n"]:
            continue
        for i,j in ((-1,-1),(-1,1),(1,-1),(1,1)):
            a = (round(x+i*(rx+.54),5),round(z+j*(rz+.54),5))
            if not (inside(a,room) or inside(a,front)) or not _open(a,a,walls,.405):
                continue
            if all(math.dist(a,p)>.24 for p in points):
                points.append(a)

    # Every edge is bidirectional. The game only attaches the two
    # moving endpoints when a direct approach is obstructed.
    costs = [[math.dist(a,b) if _open(a,b,walls,.388) else math.inf for b in points] for a in points]
    for k,row in enumerate(costs):
        for other in costs:
            reach = other[k]
            if math.isfinite(reach):
                for i,tail in enumerate(row):
                    other[i] = min(other[i],reach+tail)
    if not costs or any(not math.isfinite(d) for d in costs[0]):
        raise ValueError("Check the approach and corners in the House of Wax")
    return dict(walls=walls, points=points, costs=[[round(v,3) for v in row] for row in costs],
                west=room["w"],east=front["e"],north=room["n"],south=room["s"])


def build(rules_dir, terrain, ids=()):
    """Install optional western pursuit and return its value declarations."""
    ids = sorted(set(ids))
    path = Path(rules_dir)/"hunter.ts"
    if not ids:
        path.write_text("function briarHunt(w: World,f: CombatView,all: readonly CombatView[],"
                        "kind: BriarKind): CombatIntent | undefined { return undefined }\n"
                        "function briarSearching(w: World,id: number): boolean { return false }\n",
                        encoding="utf-8")
        return ""
    data = json.dumps(dict(ids=ids,**_arcade(terrain)), separators=(",",":"), allow_nan=False)
    code = Path(__file__).with_name("hunter.ts").read_text(encoding="utf-8")
    path.write_text(f"const briarArcade: BriarArcade = {data}\n"+code, encoding="utf-8")
    keys = "phase seen x z node until gaze".split()
    return "".join(f"value.hunt{who}_{k} 0\n" for who in ids for k in keys)
