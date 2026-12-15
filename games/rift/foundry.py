"""Refinery modules in metres. The foot of each structure is the placement origin."""

from math import cos, hypot, sin, tau
from random import Random


IRON, RUST, ZINC, TAR, PAINT, STRIPES, DUCT, NUMBER, LAMP, RED, WALL, PIPE = range(12)


def plate_maps(art):
    """Shared 4 x 3 sheet. Bake wear into all three channels at the same locations."""
    rng = Random(7747)
    size = 128
    colours = [
        (72, 78, 80), (132, 67, 39), (168, 161, 143), (36, 39, 43),
        (230, 141, 34), (242, 165, 44), (60, 63, 66), (63, 67, 68),
        (255, 227, 151), (255, 55, 16), (119, 108, 94), (102, 98, 89),
    ]
    sheets = [[bytearray() for _ in range(3*size)] for _ in range(3)]
    for tile, base in enumerate(colours):
        # Vertical runoff and blistering under flaked paint.
        runoff = [rng.random()**4 for _ in range(size)]
        damage = [bytearray(size) for _ in range(size)]
        for _ in range(115):
            cx, cy = rng.randrange(size), rng.randrange(size)
            r = rng.choice((1, 1, 1, 2, 2, 3)) + int(min(cx, cy, 127-cx, 127-cy) < 14)
            for y in range(max(cy-r, 0), min(cy+r, size)):
                for x in range(max(cx-r, 0), min(cx+r, size)):
                    if (x-cx)**2+(y-cy)**2 < r*r*rng.uniform(.36, 1.4):
                        damage[y][x] = 1
        stains = [bytearray(size) for _ in range(size)]
        for _ in range(25):
            cx, cy = rng.randrange(3, size-3), rng.choice((8, 8, 12, 12, 46, 79))
            reach = rng.randrange(6, 90)
            for x in range(cx-2, cx+3):
                for y in range(cy, min(cy+reach, size)):
                    stains[y][x] = int((1-abs(x-cx)/3)*(1-(y-cy)/reach)*rng.uniform(100, 177))
        for y in range(size):
            row = tile//4*size+y
            colour, normals, finish = (sheet[row] for sheet in sheets)
            for x in range(size):
                rgb = base
                edge = min(x, y, 127-x, 127-y)
                fade = .73 + min(edge, 16)*.017 - runoff[x]*y/480
                grain = rng.gauss(0, 7)
                rough, metal = 133, 152
                dx, dy = int(grain), rng.randint(-7, 7)
                if tile in (LAMP, RED):
                    fade = min(1.08, .45+edge*.045)
                    grain, rough, metal = 0, 56, 13
                else:
                    if tile == STRIPES and (x+y*.22) % 40 < 19:
                        rgb = (29, 28, 26)
                    if tile == NUMBER:
                        # Two large faded stencil glyphs, interrupted at the bridges.
                        four = (18 < x < 30 and 26 < y < 79 or
                                30 <= x < 59 and 65 < y < 79 or
                                43 < x < 55 and 32 < y < 103)
                        seven = 67 < x < 109 and 26 < y < 40 or 40 <= y < 103 and 101 < x+.39*y < 115
                        if (four or seven) and y not in (47, 48, 90, 91):
                            rgb = (234, 224, 192)
                    if tile == DUCT and 13 < x < 114 and 12 < y < 115:
                        fade *= .14+.125*(y % 10)
                        dy = 62 if y % 10 < 7 else -89
                    if tile in (WALL, DUCT, NUMBER, IRON, PAINT, STRIPES):
                        if edge in (5, 6, 7):
                            fade *= (.39, .24, 1.3)[edge-5]
                            if x in (edge, 127-edge):
                                dx = (72 if x < 64 else -72)*(6-edge)
                            else:
                                dy = (72 if y < 64 else -72)*(edge-6)
                        # Recessed rivets.
                        if (min(x, 127-x)-12)**2+(min(y, 127-y)-12)**2 < 7:
                            fade *= .23 if y % 104 < 12 else 1.35
                    if tile in (PAINT, STRIPES, NUMBER):
                        rough, metal = 169, 39
                    if stains[y][x]:
                        t = stains[y][x]/255
                        rgb = tuple(c*(1-t)+r*t for c, r in zip(rgb, (94, 46, 21)))
                        rough, metal = 190, 65
                    if damage[y][x] or (edge == 8 and rng.random() < .56):
                        rgb = (105, 61, 39) if grain < 9 else (145, 136, 117)
                        rough, metal = 210, 41
                        dy += int(grain*2)
                colour.extend(max(0, min(255, int(c*fade+grain))) for c in rgb)
                scale = 127.5/(dx*dx + dy*dy + 127*127)**.5
                normals.extend(round(127.5+scale*c) for c in (dx, dy, 127))
                finish.extend((255 if tile in (LAMP, RED) else 0, rough, metal))
    for name, sheet in zip(('foundry', 'scale', 'slag'), sheets):
        art.png(name, size*4, size*3, sheet)


def uv(tile, u, v):
    return ((tile % 4 + .035 + .93*u)/4, (tile//4 + .035 + .93*v)/3)


class Fabricator:
    """Closed members with weld points at both ends, including circular pipe runs."""

    def __init__(self, art):
        self.art = art
        self.mesh = art.Mesh('foundry')

    def span(self, a, b, section, tile, taper=1, panels=1, smooth=False):
        art = self.art
        axis = art.unit(art.sub(b, a))
        # Vertical members have their front at +Z. Horizontal members along
        # X have their width along Y and their depth along Z.
        right = art.unit(art.cross(axis, (0, 0, 1) if abs(axis[2]) < .99 else (0, 1, 0)))
        back = art.cross(axis, right)
        offsets = [art.add(art.mul(right, x), art.mul(back, y)) for x, y in section]
        lo = [art.add(a, offset) for offset in offsets]
        hi = [art.add(b, art.mul(offset, taper)) for offset in offsets]
        count = len(section)
        length = hypot(*art.sub(a, b))
        diameter = max(max(abs(x), abs(y)) for x, y in section)*2
        # Planar mapping on the end caps keeps rust continuous across each
        # triangle fan, especially when looking down on a gallery.
        cap_tile = IRON if tile in (NUMBER, STRIPES, DUCT) else tile

        def cap(k):
            x, y = section[k]
            return uv(cap_tile, .5+x/diameter, .5+y/diameter)

        for i in range(count):
            j = (i+1) % count
            u0 = (i % panels)/panels
            u1 = u0 + 1/panels
            v0, v1 = 0, 1
            if tile not in (STRIPES, DUCT, NUMBER):
                aspect = panels*hypot(*art.sub(lo[i], lo[j]))/length
                if aspect < .65:
                    crop = (.65-aspect)/1.3
                    u0, u1 = crop+u0*(1-2*crop), crop+u1*(1-2*crop)
                elif aspect > 1.5:
                    v0, v1 = .5-.75/aspect, .5+.75/aspect
            coords = [uv(tile, u0, v1), uv(tile, u1, v1), uv(tile, u1, v0), uv(tile, u0, v0)]
            if tile in (NUMBER, STRIPES, DUCT) and not smooth and i % 2:
                coords = [uv(TAR, 0, 0), uv(TAR, 0, 1), uv(TAR, 1, 1), uv(TAR, 1, 0)]
            elif axis[0] > .99 and tile == STRIPES:
                coords = [uv(tile, 0, 0), uv(tile, 0, 1), uv(tile, 1, 1), uv(tile, 1, 0)]
            normals = [art.unit(offsets[k]) for k in (i, j, j, i)] if smooth else None
            self.mesh.face([lo[i], lo[j], hi[j], hi[i]], uv=coords, normals=normals)
            self.mesh.face([a, lo[j], lo[i]], uv=[uv(cap_tile, .5, .5), cap(j), cap(i)])
            self.mesh.face([b, hi[i], hi[j]], uv=[uv(cap_tile, .5, .5), cap(i), cap(j)])
        return hi

    def bar(self, a, b, width, tile=IRON, depth=None):
        w, d = width/2, (depth or width)/2
        return self.span(a, b, [(-w, -d), (w, -d), (w, d), (-w, d)], tile)

    def pipe(self, a, b, radius, tile=PIPE, n=8, taper=1, panels=2):
        section = [(radius*cos(tau*i/n), radius*sin(tau*i/n)) for i in range(n)]
        return self.span(a, b, section, tile, taper, panels, True)

    def line(self, points, radius, tile=PIPE, n=8):
        for a, b in zip(points, points[1:]):
            self.pipe(a, b, radius, tile, n)

    def export(self, name, description):
        self.mesh.export(name, description, normal_map='scale', finish_map='slag')


def beacon(m, p):
    x, y, z = p
    for rise, radius, tile in ((.1, .14, TAR), (.23, .117, RED), (.31, .12, LAMP), (.35, .141, IRON)):
        q = (x, y+rise, z)
        m.pipe(p, q, radius, tile)
        p = q


def refinery(art):
    m = Fabricator(art)
    # Primary distillation vessel. Separate segments break the patina at the
    # joints and put real lips above and below the riveted jacket.
    p = (0, 0, 0)
    for y, radius, top, tile in [
            (.54, 2.12, 2.12, IRON), (1.2, 2.05, 1.66, RUST),
            (3.4, 1.66, 1.66, WALL), (3.57, 1.75, 1.75, TAR),
            (5, 1.66, 1.66, DUCT), (5.42, 1.66, 1.4, RUST),
            (7, 1.4, 1.4, WALL), (7.2, 1.44, 1.44, IRON),
            (9, 1.4, 1.4, WALL), (9.21, 1.46, 1.46, ZINC),
            (10.4, 1.4, 1.4, RUST), (11.62, 1.4, 1.4, DUCT),
            (13.73, 1.4, 1.4, WALL), (14, 1.44, 1.44, TAR),
            (15.8, 1.4, 1.4, WALL), (16, 1.44, 1.44, IRON),
            (16.9, 1.4, 1.4, RUST), (17.52, 1.4, .94, ZINC),
            (17.82, .94, .94, TAR), (18.23, 1, 1, PAINT),
            (19.57, .88, .88, IRON), (19.8, .97, .97, TAR),
            (20.36, .86, .86, DUCT), (20.58, .98, .98, RUST)]:
        q = (0, y, 0)
        m.pipe(p, q, radius, tile, 24, top/radius, 4)
        p = q

    for level, base, radius in ((5, 3.57, 2.42), (10.4, 9.21, 2.18), (16, 14, 2.18)):
        # Leave a notch in the gallery and the safety rails for the cage.
        deck = []
        for i in range(24):
            r = 1.53 if i in (15, 16, 17) else radius
            deck.append((r*cos(tau*i/24), r*sin(tau*i/24)))
        sockets = m.span((0, level, 0), (0, level+.2, 0), deck, IRON)
        for i in range(0, 24, 2):
            if i == 16:
                continue
            a = sockets[i]
            b = sockets[(i+2) % 24]
            m.bar((0, base, 0), a, .115, RUST)
            pole = (a[0], level+1.15, a[2])
            m.bar(a, pole, .055, ZINC)
            if i != 14:
                m.bar(pole, (b[0], pole[1], b[2]), .058, PAINT)
            if i in (14, 18):
                m.bar(pole, (-1.24 if i == 14 else -.77, pole[1], 1.79), .05, PAINT)
            if i in (0, 12):
                beacon(m, pole)
    # Offset condenser banks and stepped risers. The smaller return lines
    # run past the deck edge rather than through the walkway.
    for side, top in ((-1, 14), (1, 9)):
        x = side*2.39
        p = (x, 0, -.36)
        for h, r, tile in ((.48, .63, TAR), (1.2, .53, RUST), (3.4, .53, WALL),
                           (3.6, .59, IRON), (4.9, .53, PIPE), (5, .61, TAR),
                           (top-1.6, .53, PIPE), (top-1, .56, PAINT),
                           (top-.74, .6, TAR), (top-.53, .48, RUST)):
            q = (x, h, -.36)
            m.pipe(p, q, r, tile, 16, panels=4)
            p = q
        # High pressure elbow with projecting unions.
        knee = (x*.9, top, -.36)
        m.line([p, (x, top-.22, -.36), knee, (0, top, 0)], .26, ZINC, 12)
        m.pipe(knee, (x*.79, top, -.32), .35, IRON, 12)
        if side < 0:
            for y in (7, 9.21, 11.62):
                anchor = (x, y, -.36)
                m.bar((0, y, 0), anchor, .2, TAR)
                m.pipe(anchor, (x, y+.14, -.36), .57, IRON, 16)
        for h in (1.2, 3.4, 5):
            m.bar((0, h, 0), (x, h, -.36), .22, TAR)
        for j in range(3):
            z = .51+.24*j
            pos = x-side*j*.17
            h = top + (0, 0.21, 1.4)[j] if side > 0 else (14, 15.8, 16.9)[j]
            tile = (PAINT, RUST, ZINC)[j]
            joints = [y for y in (1.2, 3.4, 5, 7, 9.21, 11.62, 14) if y < h-.4]
            route = [(pos, y, z) for y in joints]
            m.line([(pos, 0, z), *route, (pos, h-.21, z), (pos*.9, h, z), (0, h, 0)], .097, tile)
            for a in route:
                m.pipe(a, (pos, a[1]+.13, z), .13, TAR)
                m.bar((x, a[1], -.36), a, .094, RUST)
    # A caged service ladder on the camera side.
    steps = 40
    for x in (-1.24, -.77):
        foot = (x, 1.2, 1.79)
        m.bar((0, 1.2, 0), foot, .09)
        for i in range(steps):
            y = 1.2 + i*.4
            m.bar((x, y, 1.79), (x, y+.4, 1.79), .058, IRON)
            if x < -1:
                m.bar((x, y, 1.79), (-.77, y, 1.79), .046, ZINC)
                if i % 4 == 2:
                    m.line([(x, y, 1.79), (-1.37, y, 2.17), (-1.25, y, 2.42),
                            (-.76, y, 2.42), (-.64, y, 2.17), (-.77, y, 1.79)], .028, PAINT, 5)
    for x in (-1.25, -.76):
        for i in range(9):
            y = 2+i*1.6
            m.bar((x, y, 2.42), (x, y+1.6, 2.42), .032, IRON)
    for y, h, tile, z in ((1.2, 1.86, STRIPES, 1.8), (7.2, 1.74, NUMBER, 1.52),
                           (11.62, 1.94, DUCT, 1.52), (14, 1.04, PAINT, 1.52)):
        point = (.38, y, z)
        m.bar((0, y, 0), point, .19)
        upper = (.38, y+h, z)
        m.bar(point, upper, 1.8, tile, .2)
        m.bar(upper, (0, y+h, 0), .21)
        for pivot in (point, upper):
            for x in (-.56, 1.32):
                end = (x, pivot[1], z)
                m.bar(pivot, end, .095, IRON, .266)
                m.pipe(end, (x, pivot[1], z+.165), .05, ZINC, 6)
        for x in (-.56, 1.32):
            m.bar((x, y, z), (x, y+h, z), .083, RUST, .252)
    for x in (-.75, .75):
        p = (x, 20.58, 0)
        m.bar((0, 20.58, 0), p, .09)
        q = (x, 22.35 if x < 0 else 21, 0)
        m.pipe(p, q, .057, ZINC)
        beacon(m, q)
        if x < 0:
            for z in (-.72, .72):
                foot = (0, 20.58, z)
                m.bar((0, 20.58, 0), foot, .103)
                m.bar(foot, q, .032, TAR)
    # Sprinkler feed wrapping around the high pressure side of the jacket.
    for i, tile in enumerate((RUST, ZINC)):
        z = 1.46+i*.19
        x = 1.45+i*.185
        pts = [(0, 5.42, 0), (x, 5.42, .17*i), (x, 7.7, 0),
               (x, 8, .26), (x, 8, 1.04), (x, 8.32, z),
               (x, 12.8, z), (x, 13.73, .41), (0, 13.73, 0)]
        m.line(pts, .079, tile)
        for anchor in (pts[5], pts[6]):
            m.pipe(anchor, (x, anchor[1]+.17, z), .114, TAR)
    m.export('stack', 'Distillation battery with corroded walking galleries, pressure drums and oil lines')


def crossing(art, bays=10):
    m = Fabricator(art)
    for i in range(bays+1):
        x = (i-bays/2)*3
        a, b = .14, 1.57
        m.bar((x, a, -.84), (x, a, .84), .23, TAR)
        m.bar((x, b, -.84), (x, b, .84), .18, IRON)
        if i < bays:
            m.bar((x, a, -.84), (x+3, a, .84), .13)
        for z in (-.84, .84):
            m.bar((x, a, z), (x, b, z), .174, RUST)
            if i < bays:
                m.bar((x, a, z), (x+3, a, z), .28, IRON, .235)
                m.bar((x, b, z), (x+3, b, z), .16, ZINC, .195)
                m.bar((x, a, z), (x+1.5, b, z), .16, PIPE, .12)
                m.bar((x+1.5, b, z), (x+3, a, z), .16, PIPE, .12)
                m.bar((x+1.5, b, z), (x+1.5, a, z), .08, IRON)
            if 0 < i < bays:
                # Clamped gussets at each truss node and zinc bolt heads.
                for anchor, rise in ((a, .37), (b, -.37)):
                    p = (x, anchor, z)
                    m.bar(p, (x, anchor+rise, z), .335, IRON, .281)
                    m.pipe(p, (x, anchor, z*1.225), .07, ZINC, 6)
                    m.pipe((x, anchor+rise, z), (x, anchor+rise, z*1.215), .047, PIPE, 6)
            if i % 2:
                p = (x, 1.77, z)
                m.bar((x, b, z), p, .26, TAR)
                beacon(m, p)
            if i < bays and i % 3 == 0:
                # Broad panels identify the obstacle from a distance.
                p = (x, a, z*1.215)
                m.bar((x, a, z), p, .14)
                m.bar((x, .85, p[2]), (x+3, .85, p[2]), 1.35, STRIPES, .095)
                for end, offset in ((x, 1), (x+3, -1)):
                    m.bar((end, a, p[2]), (end, .85, p[2]), .082, TAR, .167)
                    m.bar((end, .85, p[2]), (end, b, p[2]), .082, TAR, .167)
                    m.bar((end, b, z), (end, b, p[2]), .083, RUST)
                    m.bar((end, b, p[2]), (end+offset*1.5, b, p[2]), .1, IRON, .17)
                    m.bar((end, a, p[2]), (end+offset*1.5, a, p[2]), .09, IRON, .167)
            if i+2 <= bays and i % 3 == 1:
                # Flexible conduits in the gaps.
                for k, tile in enumerate((TAR, PIPE)):
                    def cable(j):
                        f = j/6
                        return (x+6*f, b-(.61+k*.2)*4*f*(1-f), z*(1.2+.08*k))
                    m.line([(x, b, z), *(cable(j) for j in range(7)), (x+6, b, z)], .033-.009*k, tile, 5)
    for z, h, r, tile in ((-.41, .58, .24, RUST), (.18, .5, .15, TAR), (.49, .85, .115, PAINT)):
        for i in range(bays):
            x = (i-bays/2)*3
            p = (x, h, z)
            q = (x+.18, h, z)
            m.pipe(p, q, r*1.24, IRON, 12)
            m.pipe(q, (x+3, h, z), r, tile, 12)
            m.bar((x, .14, .84), p, .08, PIPE)
    m.export('truss' if bays==10 else 'bay', 'Gas main crossing with steel Warren trusses and ochre clearance boards')


def support(art):
    m = Fabricator(art)
    p = (0, 0, 0)
    for y, w, d, tile in [
            (.62, 3.08, 3, IRON), (.97, 2.94, 2.95, RUST), (1.14, 2.73, 2.74, TAR),
            (2.31, 1.95, 1.92, WALL), (2.56, 2.2, 2.18, IRON),
            (4.39, 1.95, 1.92, DUCT), (4.56, 2.19, 2.18, ZINC),
            (6.49, 1.95, 1.92, WALL), (6.65, 2.19, 2.18, IRON),
            (8.19, 1.95, 1.92, DUCT), (8.4, 2.7, 2.72, TAR),
            (8.57, 3.04, 2.92, ZINC), (9.31, 3.12, 3, STRIPES),
            (9.53, 3.14, 3.04, IRON)]:
        q = (0, y, 0)
        m.bar(p, q, w, tile, d)
        p = q
    for s in (-1, 1):
        for t in (-1, 1):
            x, z = 1.21*s, 1.21*t
            foot = (x, .62, z)
            m.bar((0, .62, 0), foot, .21)
            for i, (y, h) in enumerate(((.62, 2.56), (2.56, 4.56), (4.56, 6.65), (6.65, 8.4))):
                p, q = (x, y, z), (x, h, z)
                m.bar(p, q, .31, RUST)
                m.bar(p, (x, y+.28, z), .405, IRON)
                m.pipe(p, (x, y, z+t*.24), .095, ZINC, 6)
                m.pipe((x, y+.28, z), (x, y+.28, z+t*.24), .061, TAR, 6)
                m.bar(p, (0, y, 0), .13, TAR)
                m.bar(p, (-x, h, z) if i % 2 else (x, h, -z), .148, ZINC)
                if s == 1:
                    m.bar(p, (-x, y, z), .138, IRON)
                if t == 1:
                    m.bar(p, (x, y, -z), .138, IRON)
            # Telescoping corner dampers beside the pipe gallery.
            for lo, hi in ((1.14, 2.56), (3.04, 4.56), (5.04, 6.65), (7.12, 8.4)):
                pos = (s*1.03, hi, t*1.366)
                m.bar((x, hi, z), pos, .118, IRON)
                for bottom, radius, tile in ((hi-.24, .141, TAR), (hi-.58, .12, ZINC),
                                              (hi-.7, .144, PIPE), (lo+.15, .137, PAINT),
                                              (lo, .149, IRON)):
                    q = (pos[0], bottom, pos[2])
                    m.pipe(pos, q, radius, tile)
                    pos = q
                m.bar(pos, (x, lo, z), .102, TAR)
            tip = (x, 9.53, z)
            m.bar((0, 9.53, 0), tip, .1)
            beacon(m, tip)
        for j, tile in enumerate((IRON, PAINT, ZINC, RUST)):
            x, z = s*1.27, .73-.51*j
            p = (x, .62, z)
            m.bar((0, .62, 0), p, .125)
            for y, r, mat in ((1.38, .19, TAR), (3.3, .14, tile), (3.5, .18, IRON),
                               (5.48, .14, tile), (5.74, .18, IRON), (8.4, .14, tile)):
                q = (x, y, z)
                m.pipe(p, q, r, mat, 12)
                p = q
        # Bundled hose loops leading from the jack to the lower manifold.
        for j, tile in enumerate((RUST, PIPE, TAR)):
            z = s*(1.28+.07*j)
            r = .04+.008*j
            nodes = [(0, 1.14, 0), (-.8, 1.14, z), (-.8, 1.56+.1*j, z),
                     (-.65, 1.74+.1*j, z), (.6, 1.74+.1*j, z),
                     (.8, 1.93+.1*j, z), (.8, 2.56, z), (0, 2.56, 0)]
            m.line(nodes, r, tile, 6)
        for y, h, tile in ((2.56, 1.48, STRIPES), (4.56, 1.86, NUMBER), (6.65, 1.45, DUCT)):
            p = (0, y, 1.37*s)
            m.bar((0, y, 0), p, .17)
            m.bar(p, (0, y+h, p[2]), 1.81, tile, .115)
            for x in (-.92, .92):
                m.bar(p, (x, y, p[2]), .095, IRON, .2)
                m.bar((x, y, p[2]), (x, y+h, p[2]), .076, RUST, .17)
                m.bar((x, y+h, p[2]), (0, y+h, p[2]), .1, IRON, .218)
                m.bar((x, y+h, p[2]), (x, y+h, 0), .12, TAR)
            if tile == DUCT:
                for j in range(5):
                    point = (0, y+.15+j*.25, p[2])
                    left, right = (-.89, point[1], p[2]), (.89, point[1], p[2])
                    m.bar(left, right, .11, IRON, .3)
                    m.bar(left, (-.92, y, p[2]), .042, TAR)
    m.export('pier', 'Reinforced oil transfer pylon with jacketing, hazard lintel and inspection hatches')


def build(art):
    plate_maps(art)
    refinery(art)
    crossing(art)
    support(art)
    crossing(art,2)
    fragments(art)


def fragments(art):
    m=Fabricator(art)
    m.bar((0,0,0),(0,1.9,0),1.97,DUCT)
    for y in (0,1.9):
        for s in (-1,1):
            m.bar((0,y,0),(0,y,s*1.21),.16,TAR)
            for x in (-1.21,1.21):
                p=(x,y,s*1.21)
                m.bar((0,y,s*1.21),p,.17,RUST)
                if y==0:
                    m.bar(p,(x,1.9,s*1.21),.31,RUST)
                    m.bar(p,(-x,1.9,s*1.21),.128,ZINC)
                    m.pipe(p,(x,.48,s*1.21),.22,IRON)
    m.export('column','Separated steel pylon jacket')
    m=Fabricator(art)
    m.bar((-.47,0,0),(.47,0,0),.38,STRIPES,.09)
    m.bar((.47,0,0),(.55,.16,0),.31,IRON,.08)
    m.export('panel','Torn clearance marker')
