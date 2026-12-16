"""Covered bunkering point. The tank and its pipework are beyond the yard rail."""
from math import cos, pi, sin, tau

from station_works import Works, floodlight, stencil
from workshop import art


def tank():
    m = Works()
    centre, radius = 1.73, 1.17
    # Roll the end caps into the straight barrel. Describing both by their
    # meridians gives the thin red identification bands a continuous surface.
    cap = [(.43*sin(a*pi/12)+2.64, radius*cos(a*pi/12), a*pi/12) for a in range(6)]
    stations = [(-x, r, -a) for x, r, a in cap[::-1]]
    stations += [(x, radius, 0) for x in (-2.43, -2.17, 0, 2.17, 2.43)]+cap
    n = 32
    def vertex(x, r, slope, t):
        p = x, centre+r*cos(t), r*sin(t)
        normal = art.unit((radius*sin(slope), .43*cos(slope)*cos(t), .43*cos(slope)*sin(t)))
        return p, normal
    for j in range(n):
        a, b = tau*j/n, tau*(j+1)/n
        for p, q in zip(stations, stations[1:]):
            vertices, normals = zip(vertex(*p, a), vertex(*p, b), vertex(*q, b), vertex(*q, a))
            ink = "oxide" if 2.18 < abs((p[0]+q[0])/2) < 2.42 else "stripe"
            m.face(vertices, ink, normals=normals)
        for side in (-1, 1):
            p = vertex(*stations[0 if side < 0 else -1], a)[0]
            q = vertex(*stations[0 if side < 0 else -1], b)[0]
            tri = [(side*3.07, centre, 0), p, q]
            m.face(tri if side == 1 else tri[::-1], "stripe")
    # Skids and saddle clamps with a flange on each of the through-bolts.
    for side in (-1, 1):
        x = side*1.76
        m.box((x, .274, 0), (.67, .54, 2.24), "concrete")
        m.box((x, .58, 0), (.53, .14, 2.13), "frame")
        m.pipe((x-.066, centre, 0), (x+.066, centre, 0), radius+.021, "zinc", n)
        for d in (-1, 1):
            m.span((x, .568, .96*d), (x, 1.36, 1.11*d), .18, .16, "frame")
            m.pipe((x, .56, .96*d), (x, .69, .96*d), .135, "zinc", 8)
    m.box((0, 1.79, 1.17), (2.96, 1.06, .12), "navy")
    for x in (-1.35, 1.35):
        for y in (1.39, 2.19):
            m.pipe((x, y, 1.227), (x, y, 1.265), .037, "alum", 6)
    stencil(m, "FUEL", (0, 1.79, 1.264), .719)
    # A bolted inspection cover, vent risers and the supply manifold.
    m.pipe((.87, 2.75, 0), (.87, 3.04, 0), .395, "frame", 16)
    m.pipe((.87, 3.043, 0), (.87, 3.1, 0), .48, "zinc", 16)
    for i in range(12):
        t = i*tau/12
        x, z = .87+.416*cos(t), .416*sin(t)
        m.pipe((x, 3.09, z), (x, 3.145, z), .037, "alum", 6)
    for i in (-1.16, -.73):
        m.tube([(i, 2.87, 0), (i, 3.32, 0), (i, 3.51, -.18),
                (i, 3.51, -.38), (i, 3.37, -.51)], .074, "frame", 9)
        m.pipe((i, 2.87, 0), (i, 3.04, 0), .147, "brass", 10)
    path = [(3.01, centre, 0), (3.4, centre, 0), (3.51, 1.58, 0),
            (3.51, .42, 0), (3.51, .28, .17), (3.51, .28, 1.18),
            (3.37, .28, 1.36), (2.9, .28, 1.36)]
    m.tube(path, .106, "oxide", 10)
    for x in (3.09, 3.21):
        m.pipe((x, centre, 0), (x+.057, centre, 0), .209, "zinc", 12)
    return m


def shelter():
    m = Works()
    m.box((0, .051, -.13), (9.31, .101, 5.2), "road")
    # The long fascia is thinner than the open web supporting the roof.
    for j in range(6):
        x = (j-2.5)*1.57
        m.box((x, 2.06, -2.37), (1.57, 4.12, .17), "tin")
        m.box((x, 4.37, .08), (1.57, .146, 5.86), "frame")
        m.box((x-.75, 4.46, .08), (.049, .074, 5.85), "zinc")
    m.box((0, 4.316, 2.97), (9.59, .249, .18), "zinc")
    m.box((0, 4.32, 3.065), (9.57, .124, .041), "oxide")
    for s in (-1, 1):
        x = 4.36*s
        m.box((x, 2.01, -.22), (.16, 4.02, 4.28), "navy")
        m.box((x, 2.03, 1.97), (.252, 4.063, .252), "frame")
        m.box((x, .54, 1.97), (.32, 1.08, .363), "yellow")
        for y in (.4, .675):
            m.box((x, y, 1.97), (.33, .118, .371), "frame")
        m.span((x, 3.14, 1.98), (x-.88*s, 4.19, 1.98), .176, .18, "zinc")
        m.span((x, 3.14, 1.98), (x, 4.19, 2.9), .176, .187, "zinc")
        for y in (3.89, 4.229):
            m.box((x, y, .06), (.28, .123, 5.75), "frame")
        # Double guard bars and a small plinth for the pressure gear.
        m.box((s*3.11, .13, 1.68), (1.73, .24, 1.34), "concrete")
        for y in (.47, .83):
            m.pipe((x, y, 2.27), (s*2.15, y, 2.27), .066, "yellow", 9)
        for u in (4.11, 2.24):
            m.pipe((s*u, .23, 2.27), (s*u, .88, 2.27), .083, "frame", 8)
    m.box((0, 4.19, 1.97), (8.97, .241, .264), "frame")
    # Sliding pressure cabinet, dials with separate needles, and delivery hose.
    m.box((2.97, .986, 1.68), (1.018, 1.54, .58), "oxide")
    m.box((2.97, .986, 1.981), (.908, 1.41, .059), "frame")
    m.box((2.97, 1.34, 2.014), (.83, .428, .018), "navy")
    for x, h in ((2.78, .063), (3.16, -.036)):
        m.pipe((x, 1.36, 2.02), (x, 1.36, 2.079), .166, "zinc", 15)
        m.pipe((x, 1.36, 2.079), (x, 1.36, 2.084), .136, "stripe", 15)
        m.span((x, 1.36, 2.097), (x+h, 1.451, 2.097), .012, .018, "oxide")
    for j in range(5):
        m.box((2.96, .57+.074*j, 2.013), (.64, .034, .032), "zinc")
    # Cast flanges and an orange feed reel with three turns of black hose.
    c = (-3.16, 1.39)
    m.box((c[0], .79, 1.19), (.256, 1.56, .31), "frame")
    m.pipe((*c, 1.08), (*c, 1.95), .268, "frame", 16)
    for z in (1.21, 1.823):
        m.pipe((*c, z), (*c, z+.061), .594, "oxide", 24)
    for i in range(3):
        m.pipe((*c, 1.28+.18*i), (*c, 1.455+.18*i), .446, "tire", 24)
    m.pipe((*c, 1.87), (*c, 2.01), .145, "brass", 12)
    for i in range(6):
        a = i*tau/6
        x, y = c[0]+.38*cos(a), c[1]+.38*sin(a)
        m.pipe((x, y, 1.88), (x, y, 1.904), .11, "frame", 10)
    m.tube([(-2.78, 1.51, 1.64), (-2.54, 1.06, 1.67), (-2.48, .57, 1.66),
            (-2.34, .27, 1.7), (-2.09, .152, 1.8), (-1.62, .152, 1.84),
            (-1.12, .152, 2.23), (-.83, .152, 2.53), (-.66, .054, 2.86),
            (-.34, .054, 3.41), (.04, .054, 4.46),
            (.11, .054, 5.3), (.68, .054, 6.22), (.69, -.13, 6.31)], .054, "tire", 8)
    m.box((.69, .012, 6.31), (.467, .024, .427), "frame")
    m.pipe((.69, .018, 6.31), (.69, .069, 6.31), .154, "brass", 11)
    return m


def build(lines, place):
    origin, heading = (16.41, 0, -10), -pi/2
    place(440, tank(), "bunkertank", "Bunded tank with split bands, bolted hatch and feed pipe",
          origin, heading)
    place(441, shelter(), "fuelbay", "Refuelling bay with meter cabinet and hose drum",
          origin, heading)
    place(442, floodlight(), "baylamp", "Caged amber downlight", (14.69, 3.9, -10), heading)
    lines.append("442.light 1 .68 .43 27800 5")
