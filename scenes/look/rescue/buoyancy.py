"""Cut foam, edge piping, rescue harness and radio. Coordinates in millimetres."""
from math import cos, pi, sin, tau

from scenes.body.porter.loom import cross, sub, unit
from .model import lerp, mul
from .parts import Gear, AXES, X, Y, Z, rounded, shift

# Front halves wrap away from the throat to asymmetric utility mounts.
# Y, inner and outer X, projecting depth from the skin and edge curvature.
FRONT = [
    (1070, 29, 136, 166, .00295), (1075, 15, 151, 175, .00292),
    (1088, 8, 164, 183, .00260), (1110, 7, 169, 186, .00254),
    (1140, 8, 169, 187, .00252), (1175, 8, 169, 188, .00252),
    (1220, 8, 166, 189, .00252), (1260, 8, 163, 189, .00247),
    (1292, 9, 161, 189, .00236), (1325, 14, 162, 187, .00234),
    (1358, 34, 164, 184, .00228), (1388, 61, 166, 179, .00234),
    (1416, 82, 166, 166, .00226), (1436, 94, 165, 153, .00216),
    (1449, 102, 160, 134, .00204), (1457, 115, 154, 122, .00196)
]
BACK = [
    (1076, -134, 134, 154, .00195), (1083, -149, 149, 167, .00197),
    (1100, -160, 160, 169, .00193), (1136, -166, 166, 173, .00191),
    (1190, -168, 168, 181, .00180), (1245, -167, 167, 186, .00176),
    (1310, -163, 163, 191, .00169), (1363, -165, 165, 191, .00165),
    (1401, -169, 169, 182, .00165), (1424, -166, 166, 174, .00183),
    (1446, -155, 155, 158, .00184), (1457, -134, 134, 139, .00184)
]


def profile(cuts, x, y):
    for low, high in zip(cuts, cuts[1:]):
        if high[0] >= y:
            break
    t = min(1., max(0., (y-low[0])/(high[0]-low[0])))
    _, a, b, d, k = lerp(low, high, t)
    u = min(1., max(0., (x-a)/(b-a)))
    return d-k*x*x-14*(1-sin(pi*u)**.43)


def pad(g, side=1, rear=False):
    """Sculpt each piece as a foam panel with a rolled welt on its perimeter."""
    cuts = BACK if rear else FRONT
    direction = -1 if rear else 1
    n = 18 if rear else 12
    rows = []
    for y, start, stop, d, k in cuts:
        row = []
        for i in range(n+1):
            x = start+(stop-start)*i/n
            rise = profile(cuts, x, y)
            row.append((side*x, y, direction*rise))
        rows.append(row)
    flip = direction*side < 0
    g.grid(rows, "pack" if rear else "bladder", flip=flip)
    border = rows[0][:-1] + [r[-1] for r in rows[:-1]]
    border += rows[-1][:0:-1] + [r[0] for r in rows[:0:-1]]
    # The back of the foam beds into the suit. Roll the binding around
    # every visible edge, including the two separate front fastenings.
    inner = [(x*.96, y*.98+25, z-direction*(48 if rear else 55)) for x, y, z in border]
    seam = [(x*1.019, y*1.015-19, z-direction*8) for x, y, z in border]
    g.grid([inner, seam, border], "piping", closed=True, flip=flip)
    welt = []
    for p in seam:
        if not welt or sum(v*v for v in sub(p, welt[-1])) > 9**2:
            welt.append(p)
    g.tube(welt, 3.8, "edge", 6, loop=True)
    if not rear:
        # Thin raised seam down each outside corner.
        g.tube([(r[-2][0], r[-2][1], r[-2][2]+1) for r in rows], 2.4, "piping", 6)


def fitting(g, p, width, height, axes=AXES, bright=False):
    """Moulded two-piece release buckle, straps and visible catches."""
    u, v, w = axes
    def box(dx, dy, dz, a, b, c, mat, r=0, face=None):
        g.box(shift(p, (u, dx), (v, dy), (w, dz)), (a, b, c), mat, axes=axes, radius=r,
              bevel=1.1 if r else 0, front=face, facets=1)
    g.buckle(p, width, height*.84, 6, "matte", axes=axes, radius=6)
    box(-.12*width, 0, 1, width*.56, height, 13, "basalt", 4)
    box(.18*width, 0, 0, width*.38, height*.79, 10, "matte", 3)
    box(-.18*width, 0, 8, width*.36, height*.59, 4, "matte", 3, "tread")
    for s in (-1, 1):
        box(.17*width, s*height*.39, 3, width*.22, 6, 9, "red" if bright else "seal", 2)
    box(.14*width, 0, 6, width*.06, height*.35, 3, "edge")


def wrap(g, y, width, height, front, rear):
    # Webbing wraps to the forward buckle. Centreline measured on a
    # superellipse to keep the middle of the tape off the cushion.
    pts = []
    for i in range(41):
        a = tau*i/40
        f = cos(a)
        z = (front if f >= 0 else rear)*abs(f)**.81*(1 if f >= 0 else -1)
        x = width*sin(a)
        pts.append((x, y, z))
    g.strap(pts, height, 6, "web", mul(Y, -1))
    # Stitched selvedge follows the loaded edges of the harness.
    for sign in (-1, 1):
        g.tube([(a*1.012, b+sign*(height/2-3), c*1.012) for a, b, c in pts[:-1]],
               1.65, "keeper", 5, loop=True)
    fitting(g, (0, y, front+5), 84 if height > 30 else 67, height+7, bright=True)
    for side in (-1, 1):
        x = (113 if height > 30 else 91)*side
        dz = front*(1-(x/width)**2)**.405
        w = unit((side*.55, 0, 1))
        g.box((x, y, dz+2), (19, height+8, 11), "basalt", axes=(cross(Y, w), Y, w),
              radius=3, bevel=1.2, front="web", facets=1)


def shoulders(g):
    for s in (-1, 1):
        # Wide yoke across each shoulder. The binding is continuous from
        # the waist to the rear of the pack.
        p = [(s*x, y, z) for x, y, z in [
            (108, 1085, 135), (107, 1114, 161), (106, 1160, 166),
            (105, 1214, 167), (104, 1275, 171), (100, 1330, 171),
            (105, 1370, 165), (118, 1400, 148), (128, 1435, 125),
            (135, 1453, 100), (139, 1465, 73), (141, 1474, 48),
            (142, 1479, 11), (142, 1479, -18), (140, 1473, -54),
            (135, 1466, -82), (124, 1451, -116), (116, 1425, -156),
            (107, 1390, -175), (100, 1345, -181), (98, 1270, -180),
            (101, 1210, -170), (106, 1128, -161), (106, 1095, -140)]]
        # A thick foam liner conforms to the slope of the shoulder.
        under = []
        for i in range(7, 19):
            n = unit(cross(X, sub(p[i+1], p[i-1])))
            under.append(shift(p[i], (n, -17)))
        g.strap(under, 68, 34, "piping", end=True)
        g.strap(p[8:18], 73, 24, "nylon", end=True)
        g.strap(p, 43, 7, "web", end=True)
        # Reflective flashes on top with a dark margin.
        crown = []
        for i in range(8, 18):
            tangent = sub(p[i+1], p[i-1])
            crown.append(shift(p[i], (unit(cross(X, tangent)), 15)))
        g.strap(crown, 53, 4, "edge", end=True)
        flash = [shift(q, (unit(cross(X, sub(p[i+1], p[i-1]))), 2.8))
                 for i, q in enumerate(crown, 8)]
        g.strap(flash, 43, 3, "silver", end=True)
        for k in (-1, 1):
            g.tube([(a+k*31, b, c) for a, b, c in crown], 2.8, "piping", 6)
        # Orient each item to match its position on the curved front.
        z = 171
        axis = unit((s*.44, 0, 1))
        axes = cross(Y, axis), Y, axis
        g.buckle((105*s, 1289, z), 53, 24, 6, "zinc", axes=axes)
        g.box((105*s, 1288, z+2), (44, 13, 9), "seal", axes=axes, radius=3, bevel=1.2)
        g.buckle((103*s, 1364, z-1), 49, 39, 7, "basalt", axes=axes)
        g.box((103*s, 1365, z+2), (42, 30, 11), "matte", axes=axes,
              radius=4, front="web", bevel=2)


def pouch(g, pos, width, axes=AXES, oversized=False):
    u, v, w = axes
    h = 104 if oversized else 91
    g.box(pos, (width, h, 42), "piping", axes=axes, radius=14, bevel=6, front="flap", facets=3)
    g.box(shift(pos, (v, .31*h), (w, 19)), (width-4, .45*h, 13), "seal",
          axes=axes, radius=7, bevel=3, front="flap", facets=2)
    g.box(shift(pos, (v, 3), (w, 26)), (26, 34, 5), "edge", axes=axes, radius=3, bevel=1, front="web")
    g.buckle(shift(pos, (v, -11), (w, 27)), 29, 16, 5, "steel", axes=axes, radius=4)
    # Piping and two bar tacks at the sewn corners.
    loop = [shift(pos, (u, x), (v, y), (w, 20.5))
            for x, y in rounded(0, 0, width/2-8, h/2-8, 10, 3)]
    g.tube(loop, 1.6, "basalt", 6, loop=True)
    for side in (-1, 1):
        g.box(shift(pos, (u, side*(width/2-16)), (v, .16*h), (w, 26)),
              (10, 5, 3), "red", axes=axes)
    for s in (-1, 1):
        a = shift(pos, (u, s*(width/2-15)), (v, -h/2+14), (w, 18))
        g.tube([a, shift(a, (w, 5))], 4.2, "zinc", 8, end="slot")


def back(g):
    pad(g, rear=True)
    axes = mul(X, -1), Y, mul(Z, -1)
    g.box((0, 1328, -189), (248, 180, 51), "piping", axes=axes,
          radius=32, bevel=12, front="pack", facets=4)
    # Piping, roll-top slit, drag handle and retroreflective back legend.
    pts = [(x, y, -212) for x, y in rounded(0, 1328, 116, 82, 24, 4)]
    g.tube(pts, 3.2, "basalt", 6, loop=True)
    g.box((0, 1397, -215), (191, 8, 6), "edge", axes=axes, radius=3, front="zip")
    g.box((0, 1361, -216), (196, 50, 5), "seal", axes=axes, radius=3, front="rescue")
    g.strap([(-76, 1417, -175), (-63, 1448, -180), (-44, 1463, -181),
             (44, 1463, -181), (63, 1448, -180), (76, 1417, -175)], 25, 9, "web", Z)
    g.box((0, 1463, -181), (84, 17, 29), "basalt", axes=axes, radius=6, bevel=4, front="tread")
    for s in (-1, 1):
        g.box((s*76, 1300, -216), (47, 43, 6), "edge", axes=axes, radius=4, front="reflect")
        g.strap([(s*76, 1401, -198), (s*77, 1420, -197),
                 (s*71, 1433, -185)], 23, 7, "edge")
    g.buckle((0, 1298, -227), 53, 62, 8, "zinc", radius=17)
    g.box((0, 1276, -228), (50, 29, 12), "matte", axes=axes, radius=6, front="web")
    pouch(g, (0, 1172, -187), 170, axes, True)


def waist(out):
    g = Gear(2)
    wrap(g, 1017, 185, 45, 129, 137)
    for side in (-1, 1):
        n = unit((.46*side, 0, 1))
        axes = cross(Y, n), Y, n
        g.strap([(side*121, 934, 105), (side*90, 970, 124),
                 (side*72, 998, 127), (side*70, 1040, 123)], 28, 5, "web", axes[0], end=True)
        g.buckle((side*89, 971, 130), 47, 62, 7, "zinc", axes=axes, radius=14)
        g.box((side*76, 994, 129), (36, 23, 13), "matte", axes=axes, radius=5, bevel=2, front="web")
    # Short release tail with a striped tab.
    g.strap([(29, 1014, 134), (37, 1002, 144), (39, 972, 150), (37, 947, 152)], 20, 3, "red", end=True)
    g.box((37, 946, 152), (27, 24, 7), "basalt", radius=3, bevel=1, front="caution")
    g.save(out, "belt", "Load belt with paired leg ties, rounded hardware and a high visibility release tab")


def front(g):
    for side in (-1, 1):
        pad(g, side)
    centreline = [(0, y, z) for y, z in
                  [(1072, 126), (1085, 162), (1160, 173), (1270, 175), (1320, 172), (1345, 146)]]
    g.strap(centreline, 45, 6, "seal", end=True)
    g.strap([(0, y, z+4) for x, y, z in centreline], 12, 4, "zip")
    g.box((0, 1319, 178), (22, 30, 12), "steel", radius=6, bevel=2, front="slot")
    g.tube([(-5, 1321, 184), (-8, 1315, 188), (-15, 1294, 192),
            (-10, 1288, 193), (0, 1291, 190), (5, 1321, 184)], 2.6, "braid", 6)
    shoulders(g)
    wrap(g, 1104, 188, 39, 193, 184)
    wrap(g, 1240, 194, 27, 200, 190)
    for side in (-1, 1):
        normal = unit((side*.39, 0, 1))
        axes = cross(Y, normal), Y, normal
        pouch(g, (side*86, 1177, 183), 118, axes)


def radio(out):
    g = Gear(0)
    # Hand mic on the shoulder. The tight turns are a moulded kink
    # protector transitioning to a coiled lead and side radio pouch.
    w = unit((-.36, .12, 1))
    u = unit(cross(Y, w))
    v = cross(w, u)
    axes = (u, v, w)
    p = (-94, 1348, 187)
    g.box(p, (65, 87, 30), "seal", axes=axes, radius=12, bevel=5, front="comms", facets=4)
    for i in range(5):
        a = shift(p, (w, 15), (v, i*7-4))
        g.box(a, (40, 3.6, 3), "matte", axes=axes, radius=1.5, bevel=.7)
    for a in (-1, 1):
        for b in (-1, 1):
            q = shift(p, (w, 14), (u, 24*a), (v, 34*b))
            g.tube([q, shift(q, (w, 2))], 2.1, "steel", 8, end="slot")
    g.box(shift(p, (u, -32), (v, 3)), (7, 48, 20), "red", axes=axes, radius=3, bevel=1.4)
    g.box(shift(p, (v, 44)), (26, 7, 15), "arc", axes=axes, radius=3, bevel=1)
    g.tube([(-105, 1310, 191), (-106, 1282, 195)], [8, 6], "seal", 9)
    coil = []
    for i in range(97):
        a = tau*i/8
        q = i/96
        r = 6
        coil.append((-111-41*q+r*cos(a), 1284-84*q, 195-11*q+r*sin(a)))
    coil += [(-147, 1196, 189), (-151, 1189, 188), (-151, 1176, 173), (-145, 1170, 153), (-136, 1170, 154)]
    g.tube(coil, 2.5, "seal", 6)
    g.tube([(-152, 1181, 177), (-137, 1177, 165)], [5, 8], "matte", 8)
    # Slim waterproof light and a physical lanyard on the other shoulder.
    w = unit((.38, 0, 1))
    axes = cross(Y, w), Y, w
    g.box((102, 1344, 186), (48, 80, 31), "arc", axes=axes, radius=12, bevel=5, front="hatch")
    g.box((105, 1332, 201), (27, 41, 5), "matte", axes=axes, radius=4, bevel=1, front="label")
    g.tube([(101, y, 186) for y in (1380, 1387, 1402, 1405)], [19, 19, 18, 15], "lamp", 16, end="led")
    for i, c in enumerate(["seal", "red", "arc"]):
        g.tube([(101, 1376+i*5, 186), (101, 1381+i*5, 186)], 21.3, c, 14, cap=False)
    g.tube([(94, 1307, 181), (80, 1298, 190), (72, 1284, 191), (64, 1266, 194),
            (58, 1264, 195), (53, 1270, 195), (55, 1293, 191), (76, 1321, 187), (89, 1330, 174)],
           2.8, "braid", 7)
    # A bonded tab lies directly on the sloping shoulder web.
    tab = [(106, 1387, 162), (118, 1400, 155), (128, 1421, 142), (132, 1433, 134)]
    g.strap(tab, 36, 5, "reflect", axis=X, end=True)
    g.save(out, "comms", "Shoulder mic with a sprung cord and retained emergency light")


def make(out):
    g = Gear(0)
    front(g)
    back(g)
    g.save(out, "pfd", "Split red flotation vest with a lifting handle, compression straps and utility pockets")
    waist(out)
    radio(out)
