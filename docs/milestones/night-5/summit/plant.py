"""Independent planted-foot and stop measurements for the Summit courses."""
from itertools import groupby, pairwise
import math

from courses import demand


def rotation(row, key):
    """Rotation rows from the recorded xyzw unit quaternion of the shoe."""
    x,y,z,w = (row[key+"q"+axis] for axis in "xyzw")
    demand(abs(x*x+y*y+z*z+w*w-1)<.0001, f"invalid shoe rotation at {row['t']}")
    return (
        (1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
        (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
        (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)),
    )


def planted_distance(a,b,key):
    """Distance across a flat board of one point of shoe material.

    Take the lowest point on the lower face averaged over the two
    observations. A tied pair of corners uses its midpoint. Choosing
    different local points on either side would count a rolling edge as
    a slip. The exam checks the box dimensions against the original rig.
    """
    before,after = rotation(a,key), rotation(b,key)

    def edge(axis,half):
        coefficient = (before[1][axis]+after[1][axis])*.5
        return 0 if abs(coefficient)<1e-7 else -math.copysign(half,coefficient)

    local = edge(0,.0725), -.045, edge(2,.143)
    demand(min(before[1][1],after[1][1])>0, f"shoe upside down at {a['t']}")

    def change(axis):
        centre = key+"xyz"[axis]
        return b[centre]-a[centre]+sum((v-u)*s for u,v,s in
                                      zip(before[axis],after[axis],local,strict=True))

    return math.hypot(change(0),change(2))


def stances(rows,side):
    """Yield the start, per-tick travel and longest planted stretch."""
    for on,track in groupby(rows,lambda r: bool(r[side])):
        if not on:
            continue
        track = list(track)
        distance = [planted_distance(a,b,side[0]) for a,b in pairwise(track)]
        still = max((len(list(group)) for good,group in
                     groupby(distance,lambda d:60*d<=.05) if good),default=0)
        yield int(track[0]["t"]), distance, still


def check_run(rows,landings,alternations):
    """Keep the original flight and steering tests separate from grip."""
    stable = []
    worst = 0.
    for side in ["left","right"]:
        for t,distances,still in stances(rows,side):
            if t>312 or t+len(distances)<144:
                continue
            drift = sum(distances)
            worst = max(worst,drift)
            demand(drift<=.05, f"{side} shoe slid {drift:.5f} m during support from {t}")
            if (t,side) in landings and still>=3:
                stable.append((t,side))
    changes = alternations(sorted(stable))
    demand(changes>=4,f"only {changes} alternating plants, worst slip {worst:.5f} m")
    return f"plants {changes} slip_m {worst:.5f}"


def rest_motion(rest):
    """Measure peak 3D speed and displacement of both body segments."""
    peak=drift=0.
    for point,velocity in [("p","v"),("chest_","chest_v")]:
        def position(row):
            return tuple(row[point+k] for k in "xyz")
        origin = position(rest[0])
        for r in rest:
            speed = math.hypot(*(r[velocity+k] for k in "xyz"))
            delta = math.dist(position(r),origin)
            demand(math.isfinite(speed) and math.isfinite(delta),"nonfinite stop")
            peak=max(peak,speed)
            drift=max(drift,delta)
    demand(peak<.15 and drift<.05,f"3D stop speed {peak:.5f} drift {drift:.5f}")
    return peak,drift
