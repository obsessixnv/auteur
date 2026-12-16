"""Twin service bays on the high side of the rescue yard."""
from math import cos, sin, tau

from station_works import Works, floodlight, stencil
from station_stores import buoy, case
from workshop import art


def house():
    m = Works()
    # Long rainscreen walls. Ribbed red cladding sits above the concrete sill.
    m.box((0, 3.06, -9.1), (15.22, 6.12, .23), "tin")
    for s in (-1, 1):
        for j in range(6):
            z = -8.25+1.5*j
            m.box((s*7.5, 3.06, z), (.16, 6.12, 1.5), "tin")
            m.box((s*7.6, 3.04, z-.73), (.075, 6.08, .08), "oxide")
            if j in (1, 2, 3, 5):
                m.box((s*7.58, 4.77, z), (.13, 1.25, 1.29), "frame")
                for k in (-1, 1):
                    colour = "light" if j+k in (1, 2, 4) else "glass"
                    m.box((s*7.65, 4.77, z+.304*k), (.04, 1.08, .562), colour)
        m.box((s*7.56, .28, -4.46), (.31, .56, 9.35), "concrete")
        # Roof seams stand proud of the two pitches.
        for j in range(9):
            z = -9.04+1.12*j
            m.span((0, 7.61, z), (s*7.91, 6.02, z), 1.12, .142, "frame")
            m.span((0, 7.7, z-.56), (s*7.91, 6.11, z-.56), .084, .074, "zinc")
        m.span((0, 7.6, .5), (s*7.91, 6.01, .5), .14, .26, "stripe")
        m.pipe((s*7.83, 5.94, -9.58), (s*7.83, 5.94, .46), .135, "zinc", 10)
        m.tube([(s*7.83, 5.96, -.4), (s*7.83, 5.6, -.4), (s*7.68, 5.4, -.4),
                (s*7.68, .31, -.4), (s*7.86, .115, -.4)], .09, "zinc", 10)
        for h in (.91, 2.64, 4.32):
            m.pipe((s*7.68, h, -.4), (s*7.68, h+.085, -.4), .109, "frame", 8)
    for z in (-9.12, .02):
        tri = [(-7.56, 6, z), (7.56, 6, z), (0, 7.56, z)]
        m.face(tri if z > 0 else tri[::-1], "tin", uvs=[(0, 1), (1, 1), (.5, 0)])
    m.pipe((0, 7.68, -9.59), (0, 7.68, .54), .14, "zinc", 10)
    # Folded-steel uprights and the lintel backing the station name.
    for x, w in [(-6.89, 1.3), (0, 1.68), (6.89, 1.3)]:
        m.box((x, 2.26, -.12), (w, 4.52, .26), "tin")
        m.box((x, .235, -.03), (w, .47, .24), "concrete")
        for d in (-1, 1):
            m.box((x+d*(w/2-.064), 2.27, .036), (.155, 4.54, .24), "oxide")
    for j in range(10):
        m.box((1.5*j-6.75, 5.29, -.09), (1.5, 1.8, .26), "tin")
    m.box((0, 5.47, .134), (10.08, 1.4, .26), "frame")
    m.box((0, 5.47, .251), (9.94, 1.29, .064), "navy")
    for y in (4.829, 6.111):
        m.box((0, y, .304), (10.06, .048, .11), "alum")
    stencil(m, "NORTH REACH", (0, 5.47, .326), .868)
    # The roll-up doors are at different heights. A clerestory crosses the
    # closed leaf. The raised door reveals the orange bow in the second bay.
    for s in (-1, 1):
        x = 3.55*s
        closed = s < 0
        base = .04 if closed else 3.29
        count = 6 if closed else 2
        step = (4.5-base)/count
        for i in range(count):
            y = base+step*(.5+i)
            m.box((x, y, -.12), (5.41, step, .15), "shutter")
            m.box((x, y-step/2, -.037), (5.39, .041, .055), "frame")
        m.box((x, base+.035, -.041), (5.44, .101, .093), "tire")
        if closed:
            for j in range(-2, 3):
                u = x+1.015*j
                m.box((u, 3.39, -.02), (.965, .56, .125), "frame")
                m.box((u, 3.39, .045), (.83, .429, .054), "light" if j < 1 else "glass")
            m.box((x, 1.23, -.025), (1.3, .11, .13), "navy")
            m.pipe((x-.51, 1.23, .056), (x+.51, 1.23, .056), .035, "alum", 8)
        m.box((x, 4.53, .42), (6.62, .18, 1.13), "frame")
        m.box((x, 4.55, .954), (6.65, .19, .084), "zinc")
        for d in (-1, 1):
            u = x+2.72*d
            m.box((u, 2.25, .055), (.232, 4.51, .277), "stripe")
            m.span((u, 4.04, .242), (u, 4.48, .834), .074, .089, "zinc")
            m.box((u, .581, .18), (.31, 1.18, .139), "frame")
            for j in range(3):
                m.span((u-.14, .053+.37*j, .256), (u+.14, .257+.37*j, .256), .167, .036, "yellow")
        label = "01" if closed else "02"
        m.box((x*1.76, 5.36, .12), (1.77, 1.22, .176), "oxide")
        stencil(m, label, (x*1.76, 5.34, .24), .83)
    # Flagged guards flank a recessed fire point on the dividing post.
    m.box((0, 1.44, .18), (.78, 1.16, .37), "frame")
    m.box((0, 1.44, .366), (.69, 1.08, .049), "oxide")
    m.box((0, 1.71, .391), (.46, .205, .037), "stripe")
    m.pipe((.24, 1.21, .427), (.24, 1.45, .427), .028, "alum", 7)
    for x in (-6.77, -.43, .43, 6.77):
        m.box((x, .049, .91), (.39, .098, .39), "frame")
        m.pipe((x, .077, .91), (x, 1.08, .91), .119, "yellow", 10)
        for y in (.63, .876):
            m.pipe((x, y, .91), (x, y+.108, .91), .123, "frame", 10)
        m.pipe((x, 1.079, .91), (x, 1.12, .91), .117, "alum", 10, tip=.092)
    # Racks, tool board and a short boarding ladder inside the open bay.
    for y in (.16, 1.331, 2.532):
        m.box((3.72, y, -8.446), (6.652, .102, .859), "frame")
    for x in (.46, 2.39, 5.03, 7.03):
        m.box((x, 1.3, -8.12), (.086, 2.6, .088), "zinc")
    for j in range(5):
        x = .964+j*1.35
        case(m, x, .215, -8.498, "kit" if j % 2 else "navy")
        if j != 2:
            case(m, x, 1.399, -8.498, "oxide" if j < 2 else "yellow")
    # A ladder rests on the hoist platform. The lamp hangs from its purlin.
    m.box((6.67, 3.042, -4.74), (1.492, .176, 2.348), "frame")
    for z in (-3.765, -5.69):
        m.span((6.04, 2.97, z), (7.41, 1.675, z), .103, .14, "zinc")
    m.box((3.72, 5.86, -3.64), (7.54, .221, .138), "frame")
    for x in (3.27, 3.79):
        m.pipe((x, 4.65, -3.64), (x, 5.81, -3.64), .019, "zinc", 6)
    for x in (6.38, 6.982):
        m.pipe((x, .04, -2.46), (x, 3.13, -3.612), .056, "zinc", 8)
    for j in range(10):
        y = .173+j*.304
        z = -2.46-.373*(y-.04)
        m.pipe((6.38, y, z), (6.982, y, z), .041, "alum", 7)
    m.box((1.275, 1.62, -3.97), (1.26, 3.24, .231), "navy")
    buoy(m, (1.275, 1.703, -3.752))
    # Conduit runs up to the emergency horn and the vent on the gable.
    m.tube([(.532, .141, .237), (.532, 3.058, .237), (.361, 3.267, .237),
            (.235, 3.267, .237)], .034, "zinc", 7)
    m.box((.126, 3.26, .176), (.464, .502, .296), "frame")
    m.pipe((.126, 3.26, .319), (.126, 3.26, .458), .181, "oxide", 12)
    m.pipe((.126, 3.26, .457), (.126, 3.26, .501), .124, "torch", 12)
    m.box((0, 6.718, .083), (1.746, .746, .152), "frame")
    for j in range(5):
        m.box((0, 6.471+j*.122, .161), (1.592, .048, .132), "zinc")
    # Weather hood over the exhaust flue on the far pitch.
    m.pipe((4.3, 6.46, -6.33), (4.3, 8.31, -6.33), .286, "zinc", 12)
    m.pipe((4.3, 8.24, -6.33), (4.3, 8.66, -6.33), .367, "frame", 12, tip=.263)
    m.pipe((4.3, 8.64, -6.33), (4.3, 8.77, -6.33), .457, "zinc", 12, tip=.162)
    return m


def inshore():
    """Inflatable sponsons lofted around a raised keel on a yard cradle."""
    m = Works()
    for z in (-1.68, -4.71):
        m.box((0, .195, z), (2.31, .22, .29), "zinc")
        for s in (-1, 1):
            m.box((s*.95, .15, z), (.35, .3, .61), "timber")
            m.span((0, .294, z), (s*1.14, .67, z), .42, .247, "timber")
    stations = [(-7.41, 1.29, 1.18), (-6.9, 1.31, 1.18), (-4, 1.39, 1.13),
                (-2.03, 1.3, 1.17), (-1.16, 1.15, 1.27), (-.46, .72, 1.47),
                (-.14, .37, 1.56), (0, .035, 1.63)]
    rings = []
    for z, w, h in stations:
        keel = [(-w, h, z), (-w*.71, h-.364, z), (0, h-.691, z), (w*.71, h-.364, z), (w, h, z)]
        if rings:
            prev = rings[-1]
            for j in range(4):
                m.face([prev[j], prev[j+1], keel[j+1], keel[j]], "navy" if j in (1, 2) else "stripe")
            m.face([prev[0], keel[0], keel[-1], prev[-1]], "frame")
        rings.append(keel)
    for ring in (rings[-1], rings[0][::-1]):
        centre = art.lerp(ring[0], ring[-1], .5)
        for j in range(4):
            m.face([centre, ring[j], ring[j+1]], "navy")
    for side in (-1, 1):
        def ring(z, w, h):
            return [(side*w+.304*cos(i*tau/12), h+.324*sin(i*tau/12), z)
                    for i in range(12)]
        profiles = [ring(*station) for station in stations]
        m.shell(profiles, ["orange"]*(len(profiles)-1), "tire", "orange")
        points = [(side*w, h, z) for z, w, h in stations]
        for i in (0, 2, 4):
            p, q = points[i:i+2]
            m.pipe(art.lerp(p, q, .21), art.lerp(p, q, .39), .322, "stripe", 12)
        m.tube([(s+.31*side, h, z) for s, h, z in points], .042, "tire", 7)
        m.tube([(side*.924, 1.31, -3.2), (side*.8, 1.94, -2.91),
                (side*.61, 2.04, -1.67), (side*.57, 1.43, -1.31)], .037, "alum", 7)
        m.tube([(side*.87, 1.03, -5.2), (side*.79, 2.94, -5.44),
                (0, 2.94, -5.44)], .081, "zinc", 9)
        m.pipe((side*.516, 1.676, -3.176), (side*.516, 2.409, -3.176), .048, "alum", 8)
        m.tube([(side*.41, 1.922, -.34), (side*.21, 1.953, -.09),
                (side*.177, 1.98, .055)], .026, "rope", 7)
    m.pipe((-.36, 1.617, .024), (.36, 1.617, .024), .085, "tire", 9)
    m.pipe((0, 1.228, .015), (0, 1.228, .112), .086, "zinc", 9)
    m.pipe((-.542, 2.414, -3.176), (.542, 2.414, -3.176), .043, "alum", 8)
    m.box((0, 1.19, -3.36), (1.16, 1.32, 1.09), "stripe")
    m.box((0, 2.024, -3.48), (1.05, .72, .46), "glass")
    m.box((0, 3.03, -5.42), (.89, .14, .38), "frame")
    m.box((0, 3.105, -5.42), (.71, .074, .28), "light")
    return m


def build(lines, place):
    origin, heading = (17.53, 0, -25.22), -1.02
    def at(x, y, z):
        return art.add(origin, art.yaw(heading, (x, y, z)))
    place(420, house(), "boathouse", "Twin bays of the North Reach lifeboat station", origin, heading)
    place(421, inshore(), "inshore", "Inshore boat under repair in the open bay", at(3.55, 0, -.36), heading)
    place(424, floodlight(), "baylamp", "Caged amber downlight", at(3.53, 4.52, -3.64), heading)
    lines.append("424.light 1 .69 .4 24200 6")
    for key, x in enumerate((-3.55, 3.55), 422):
        place(key, floodlight(), "baylamp", "Caged amber downlight", at(x, 4.283, .726), heading)
        lines.append(f"{key}.light 1 .64 .33 38500 7")
