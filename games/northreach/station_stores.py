"""Radio room, windsock and reserve gear in the lee of the building."""
from math import cos, pi, sin, tau

from station_works import Works, floodlight, stencil
from workshop import X, Y, shift


def buoy(m, centre, radius=.329):
    """Canvas lifering with four bindings and scalloped grab line."""
    def sample(i, j):
        a, t = tau*i/32, tau*j/8
        radial = cos(a), sin(a), 0
        normal = shift((0, 0, sin(t)), (radial, cos(t)))
        return shift(centre, (radial, radius), (normal, radius*.258)), normal
    for i in range(32):
        colour = "stripe" if i % 8 in (3, 4) else "orange"
        for j in range(8):
            vertices, normals = zip(sample(i, j), sample(i+1, j), sample(i+1, j+1), sample(i, j+1))
            m.face(vertices, colour, normals=normals)
    cord = []
    for i in range(33):
        a = tau*i/32
        r = radius*(1.34+.121*cos(4*a))
        cord.append(shift(centre, (X, r*cos(a)), (Y, r*sin(a))))
    m.tube(cord, .014, "rope", 5)


def post_ring():
    m = Works()
    m.box((0, -.18, -.101), (.076, .864, .082), "zinc")
    m.box((0, .145, -.122), (.591, .064, .071), "frame")
    for x in (-.232, .232):
        m.box((x, .145, -.032), (.059, .081, .211), "frame")
    buoy(m, (0, 0, 0))
    return m


def dispatch():
    m = Works()
    m.box((0, 1.64, -2.05), (12.74, 3.28, 4.1), "navy")
    m.box((0, .21, -1.96), (12.94, .42, 4.31), "concrete")
    for i in range(10):
        x = (i-4.5)*1.26
        m.box((x, .717, .081), (1.26, .661, .129), "tin")
        m.box((x+.61, .734, .14), (.055, .653, .071), "frame")
        if i == 6:
            continue
        m.box((x, 1.81, .063), (1.25, 1.508, .143), "frame")
        for j in (-1, 1):
            mat = "glass" if i in (0, 1, 8) or i == 7 and j < 0 else "light"
            m.box((x+.294*j, 1.72, .138), (.532, 1.123, .054), mat)
            m.box((x+.294*j, 2.413, .138), (.532, .17, .054), "glass")
    for y in (1.08, 2.56):
        m.box((0, y, .178), (12.94, .104, .194), "zinc")
    # The storm door has a narrow wired light and two tread plates.
    x = 1.89
    m.box((x, 1.39, .186), (1.328, 2.478, .264), "frame")
    m.box((x, 1.39, .312), (1.137, 2.281, .164), "oxide")
    m.box((x, 1.768, .407), (.761, 1.067, .056), "navy")
    m.box((x, 1.768, .441), (.646, .913, .026), "light")
    m.box((x, .43, .408), (.953, .276, .041), "mesh")
    m.pipe((x-.436, .883, .438), (x-.436, 1.392, .438), .033, "brass", 7)
    for i in (0, 1):
        m.box((x, .06+.124*i, .912-.392*i), (1.646, .12, .427), "zinc")
    # Roof drip edge, downpipes, junction box and cantilevered floodlight.
    m.box((0, 3.298, -1.536), (13.61, .232, 5.412), "frame")
    m.box((0, 3.293, 1.17), (13.69, .182, .136), "oxide")
    for s in (-1, 1):
        m.box((s*6.28, 1.823, .108), (.174, 2.845, .228), "stripe")
        m.pipe((s*6.484, .041, 0), (s*6.484, 3.259, 0), .078, "zinc", 9)
        m.span((s*5.862, 2.42, .197), (s*5.862, 3.211, 1.026), .102, .103, "zinc")
    m.box((4.736, .761, .177), (1.377, .72, .403), "frame")
    for j in range(6):
        m.box((4.738, .528+j*.092, .391), (1.159, .046, .078), "zinc")
    for i, count in ((2, 4), (3, 5), (4, 3), (9, 3)):
        for j in range(count):
            m.box(((i-4.5)*1.26, 2.29-j*.069, .172), (1.116, .045, .025), "zinc")
    m.box((0, 3.932, .988), (5.938, 1.08, .3), "oxide")
    for x in (-2.648, 2.648):
        m.span((x, 3.41, -.217), (x, 4.244, .848), .086, .091, "frame")
    stencil(m, "RESCUE", (0, 3.932, 1.171), .798)
    for s in (-1, 1):
        for w, h in ((.548, .167), (.167, .548)):
            m.box((s*2.467, 3.932, 1.152), (w, h, .065 if h > w else .076), "stripe")
    # The whip aerial stands clear of the main radiating element.
    for x, h in ((-4.54, 7.24), (-3.86, 5.65)):
        m.pipe((x, 3.36, -1), (x, h, -1), .082, "zinc", 8, tip=.032)
    m.pipe((-4.54, 6.85, -1), (-4.54, 7.23, -1), .061, "oxide", 8)
    m.pipe((-4.54, 7.22, -1), (-4.54, 7.35, -1), .062, "torch", 8)
    for y in (5.29, 6.12, 6.46):
        m.pipe((-4.89, y, -1), (-4.12, y, -1), .034, "zinc", 7)
    return m


def windsock():
    m = Works()
    m.pipe((0, 0, 0), (0, 6.66, 0), .092, "zinc", 9, tip=.045)
    m.pipe((0, 6.29, 0), (0, 6.61, 0), .079, "oxide", 8)
    rings = []
    for j in range(6):
        x = .53+.48*j
        r = .349-.04*j
        y = 6.41-.025*j**1.64
        ring = [(x, y+r*cos(i*tau/12), .074*sin(j*.91)+r*sin(i*tau/12)) for i in range(12)]
        if rings:
            prev = rings[-1]
            for i in range(12):
                face = [prev[i-1], prev[i], ring[i], ring[i-1]]
                m.face(face, "orange" if j % 2 else "edge")
                m.face(face[::-1], "oxide" if j % 2 else "concrete")
        rings.append(ring)
    for i in (0, 4, 8):
        m.pipe((0, 6.42, 0), rings[0][i], .022, "frame", 6)
    return m


def case(m, x, y, z, ink):
    m.box((x, y+.234, z), (1.196, .468, .851), ink)
    m.box((x, y+.491, z), (1.226, .094, .886), "frame")
    m.box((x, y+.55, z), (1.198, .039, .856), ink)
    for s in (-1, 1):
        u = x+s*.422
        m.box((u, y+.265, z), (.108, .541, .879), "tire")
        m.box((u, y+.424, z+.44), (.121, .156, .044), "zinc")
        m.box((u, y+.424, z+.469), (.069, .084, .026), "frame")
    m.box((x, y+.296, z+.437), (.395, .129, .038), "frame")
    m.pipe((x-.146, y+.287, z+.476), (x+.146, y+.287, z+.476), .027, "zinc", 7)


def stores():
    m = Works()
    for x in (-3.29, -.59, 2.11):
        for z in (-.57, .57):
            m.box((x, 1.208, z), (.137, 2.416, .137), "frame")
        if x < 2:
            m.span((x, .128, -.571), (x+2.7, 2.428, -.571), .066, .068, "zinc")
            m.span((x, 2.428, -.571), (x+2.7, .128, -.571), .066, .068, "zinc")
        for y in (.16, 1.438, 2.42):
            m.box((x, y, .568), (.148, .188, .159), "yellow")
    for y in (.149, 1.412, 2.43):
        m.box((-.586, y, 0), (5.58, .139, 1.418), "zinc")
    for i, ink in enumerate(("kit", "oxide", "navy", "yellow")):
        x = -2.61+i*1.35
        case(m, x, .22, 0, ink)
        if i != 2:
            case(m, x, .795, 0, "navy" if i % 2 else "kit")
        if i < 2:
            case(m, x, 1.49, 0, "orange" if i else "oxide")
    # White emergency floats, each with a separate collar and neck.
    for j in range(4):
        x = -.21+.586*j
        m.pipe((x, 1.49, 0), (x, 2.04, 0), .232, "stripe", 12)
        m.pipe((x, 2.04, 0), (x, 2.22, 0), .232, "orange", 12, tip=.106)
        m.pipe((x, 2.213, 0), (x, 2.295, 0), .109, "tire", 9)
    for x in (2.78, 3.54):
        m.pipe((x, 0, 0), (x, .962, 0), .342, "kit", 16)
        for h in (.022, .343, .632, .94):
            m.pipe((x, h, 0), (x, h+.062, 0), .362, "frame", 16)
        m.pipe((x-.179, .962, .086), (x-.179, .995, .086), .086, "brass", 9)
    return m


def build(lines, place):
    place(460, dispatch(), "dispatch", "Radio room and storm door beneath a lit canopy",
          (-1.24, 0, 11.83), pi)
    place(461, floodlight(), "baylamp", "Caged amber downlight", (-3.13, 3.012, 11.003), pi)
    lines.append("461.light 1 .68 .43 18100 5")
    place(462, stores(), "stores", "Ready cases and reserve floats on a braced steel rack",
          (14.89, 0, -.448), -pi/2)
    place(463, windsock(), "windsock", "Striped wind cone and cable bridle", (8.22, 0, 12.51), .39)
    ring = post_ring()
    for key, (x, z, yaw) in enumerate(((-9.093, -5.23, pi/2), (9.093, -19.34, -pi/2),
                                        (6.32, -28.093, 0), (-5.97, 6.093, pi)), 464):
        place(key, ring, "lifering", "Throw ring and grab line on a metal cradle",
              (x, 1.016, z), yaw)
