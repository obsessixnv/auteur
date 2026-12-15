"""Sunwake's working boats and a floating sun. +X is the bow, Y is up."""
from math import cos, sin, tau

NAVY = "10233c"
RUBBER = "162634"
BEAD = "334559"
CREAM = "fff4cf"
BRASS = "ffb512"
GLASS = "185472"
SKY = "65cde0"
DECK = "b76331"


def join(mesh, lower, upper, paint):
    """Stitch two parallel outlines. A single point closes an end."""
    count = max(len(lower), len(upper))
    for i in range(count):
        a, b = lower[i % len(lower)], lower[(i+1) % len(lower)]
        c, d = upper[(i+1) % len(upper)], upper[i % len(upper)]
        corners = [a, b, c, d]
        if len(upper) == 1:
            corners.pop()
        if len(lower) == 1:
            corners.pop(0)
        mesh.face(corners, paint)


def circle(radius, sides):
    for i in range(sides if radius else 1):
        angle = tau*i/sides
        yield radius*cos(angle), radius*sin(angle)


def spindle(mesh, x, sides, profile):
    previous = None
    for height, radius, paint in profile:
        rim = [(x+u, height, -v) for u, v in circle(radius, sides)]
        if previous:
            join(mesh, previous, rim, paint)
        previous = rim


def fender(mesh, eye, side):
    # The upper rim meets the rail at the eye. Each tyre has a hollow
    # centre, rounded shoulder, tread and rolled inner lip.
    x, y, z = eye
    last = None
    for depth, radius, shade in [
        (0, .108, None), (.055, .115, RUBBER), (.068, .093, BEAD),
        (.068, .056, RUBBER), (0, .06, NAVY), (0, .108, RUBBER)
    ]:
        ring = [(x-side*v, y-.108+u, z+side*depth) for u, v in circle(radius, 8)]
        if last:
            join(mesh, last, ring, shade)
        last = ring


def outline(half, y, scale):
    port_side = [(scale*x, y, -scale*z) for x, z in half]
    return port_side + [(x, y, -z) for x, _, z in port_side[-2:0:-1]]


def port(art, mesh, points):
    """Octagonal brass porthole set directly into a cabin panel."""
    flat = [point for i in range(4) for point in
            (points[i], art.lerp(points[i], points[(i+1) % 4], .5))]
    centre = art.lerp(points[0], points[2], .5)
    normal = art.normal(*points[:3])
    for radius, depth, paint in [(.041, 0, CREAM), (.029, .008, BRASS)]:
        rim = [art.add(art.add(centre, art.mul(art.unit(art.sub(p, centre)), radius)),
                       art.mul(normal, depth)) for p in flat]
        join(mesh, flat, rim, paint)
        flat = rim
    join(mesh, flat, [centre], NAVY)


def tug(art, name, enamel, trim, shade):
    mesh = art.Mesh()
    deck_y = .143
    wheel_x = .115
    cap_y = .617
    hull = [(.655, 0), (.622, .146), (.55, .254), (.444, .334), (.265, .381),
            (.08, .39), (-.112, .39), (-.296, .381), (-.49, .332),
            (-.597, .238), (-.618, 0)]
    previous = [(0, -.26, 0)]
    for y, scale, paint in [
        (-.26, .77, NAVY), (-.166, .89, shade), (-.14, .91, CREAM),
        (.057, .976, enamel), (.08, .98, trim), (.091, 1, NAVY),
        (.151, 1, RUBBER), (.175, .985, CREAM), (.177, .93, trim),
        (deck_y, .91, enamel)
    ]:
        edge = outline(hull, y, scale)
        join(mesh, previous, edge, paint)
        if paint == RUBBER:
            for i in (4, 7):
                fender(mesh, edge[i], -1)
                fender(mesh, edge[-i], 1)
        previous = edge

    # Planked deck laid around an offset wheelhouse. The funnel foundation
    # and the foredeck bollard land on the centre seam.
    house = [(.241, 0), (.241, .103), (.241, .19), (.19, .244), (.095, .244),
             (0, .244), (-.095, .244), (-.19, .244), (-.241, .19),
             (-.241, .103), (-.241, 0)]

    def cabin(y, scale):
        return [(x+wheel_x, y, z) for x, y, z in outline(house, y, scale)]

    base = cabin(deck_y, 1)
    seam = [art.lerp(a, b, .5) for a, b in zip(previous, base)]
    join(mesh, previous, seam, DECK)
    join(mesh, seam, base, "e59850")
    previous = base
    for y, scale, paint in [
        (.206, 1, enamel), (.315, .99, CREAM), (.334, 1, BRASS),
        (.349, 1, NAVY), (.495, 1.048, GLASS), (.524, 1.06, CREAM),
        (.53, 1.18, NAVY), (.574, 1.18, enamel), (.594, 1.113, trim)
    ]:
        edge = cabin(y, scale)
        if y == .315:
            for i in range(len(edge)):
                points = [previous[i-1], previous[i], edge[i], edge[i-1]]
                if i in (4, 7, 14, 17):
                    port(art, mesh, points)
                else:
                    mesh.face(points, CREAM)
        elif paint == GLASS:
            for i in range(len(edge)):
                # Alternate posts and glazing with a pale sky reflection.
                a, b, c, d = previous[i-1], previous[i], edge[i], edge[i-1]
                u, v = art.lerp(a, b, .19), art.lerp(d, c, .19)
                mesh.face([a, u, v, d], CREAM)
                l, r = art.lerp(u, v, .53), art.lerp(b, c, .78)
                mesh.face([u, b, r, l], GLASS)
                mesh.face([l, r, c, v], SKY)
        else:
            join(mesh, previous, edge, paint)
        previous = edge
    join(mesh, previous, [(wheel_x, cap_y, 0)], enamel)

    spindle(mesh, seam[10][0], 10, [
        (deck_y, 0, None), (.145, .143, NAVY), (.277, .143, shade),
        (.311, .113, BRASS), (.65, .108, NAVY), (.725, .108, CREAM),
        (.789, .108, enamel), (.809, .128, NAVY), (.85, .128, RUBBER),
        (.862, .097, BEAD), (.761, .086, NAVY), (.761, 0, RUBBER)
    ])
    spindle(mesh, seam[0][0], 6, [
        (deck_y, 0, None), (.147, .062, NAVY), (.23, .046, BEAD),
        (.247, .069, NAVY), (.264, .069, RUBBER), (.264, 0, BRASS)
    ])
    spindle(mesh, wheel_x, 6, [
        (cap_y, 0, None), (.619, .063, BRASS), (.68, .052, NAVY),
        (.727, .046, "fff59b"), (.741, .05, BRASS), (.76, 0, BRASS)
    ])
    mesh.export(name, "Wheelhouse, roof light, funnel and four tyre fenders", finish_map="gloss")


def lantern(art):
    mesh = art.Mesh()
    # Twelve rising rays cradle the orb. The pointed crown is part
    # of the collar, leaving a continuous silhouette from every angle.
    crown = .21
    previous = [(0, -.258, 0)]
    for y, radius, paint in [
        (-.17, .35, "ab3510"), (-.099, .416, "ec710d"),
        (-.041, .46, BRASS), (.012, .46, "9e4012"), (.04, .47, "ffd94f"),
        (.074, .441, BRASS), (.109, .408, "a63f09"),
        (crown, .401, "ff8d0b"), (crown, .364, "ffda18"), (.098, .309, "ec710d"),
        (.218, .319, "ffbb0a"), (.353, .292, "ffde2c"),
        (.472, .231, "ffec69"), (.538, .141, "fff595"), (.568, 0, "fffcd5")
    ]:
        ring = [(x, y+(.094*(-1)**i if y == crown else 0), -z)
                for i, (x, z) in enumerate(circle(radius, 24))]
        join(mesh, previous, ring, paint)
        previous = ring
    mesh.export("sun", "Solar lantern with a brass flotation collar", finish_map="gloss")


def models(art):
    tug(art, "skipper", "f2391b", "ff8540", "b61920")
    tug(art, "mate", "164be6", "43c5ff", "102b96")
    lantern(art)
