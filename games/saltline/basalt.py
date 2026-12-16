"""Lava flows split by the sea. One joint direction runs through each skerry."""
from math import cos, hypot, sin, sqrt, tau
from random import Random

import sea
from sea import field
from workshop import art


def byte(n):
    return min(255, max(0, round(n)))


def stone():
    """Column faces, a dark intertidal strip and thin soil share one material.

    The veins in the colour texture cut into the corresponding height field.
    The second half of a joint has the same fracture on the other side of a
    UV seam. The upper faces use a separate patch of blown grass and lichen.
    """
    rng = Random(6981)
    w, h = 512, 512
    bend, flow, faults, ledges, flakes, grains = [
        field(rng, u, v) for u, v in [(6, 9), (24, 7), (15, 11), (11, 48), (57, 72), (177, 229)]
    ]
    albedo, finish, relief = [], [], []
    for j in range(h):
        colour, wet, profile = bytearray(), bytearray(), []
        for i in range(w):
            u, v = i/w, j/h
            a = bend(u, v)
            b = flow(u+.022*a, v)
            chips = flakes(u, v)
            grit = .69*grains(u, v)+.31*rng.uniform(-1, 1)
            x, y = u-.088*v+.011*a+.004*chips, v-u+.017*b+.004*grit
            # The inclined strata must repeat around the circumference.
            joint = faults(x, v+.012*b)
            bed = ledges(x, y)
            split = max(0, 1-13*abs(joint+.045*grit))
            crack = max(0, 1-8*abs(bed+.08*chips))
            height = .54*joint+.23*bed+.204*chips+.14*grit-.28*split-.16*crack
            rock = 66+21*a+19*b+14*joint+18*bed+14*chips+18*grit-39*split-18*crack
            spray = min(1, max(0, (v-.47+.026*a+.016*chips+.008*grit)*37))
            salt = max(0, 1-abs(v-.482+.015*a+.019*chips+.026*grit)*51)
            rust = max(0, b+.33*chips+.18*grit-.34)
            lichen = max(0, min(1, (a+.65*grit+.34*chips-.76)*2))
            if v > .961:
                # Sun-bleached tips and russet stems.
                tint = (133+124*b, 72+79*b, 12+28*b)
                rough = 197
            elif v > .66:
                # The mossy turf is torn up on the windward side.
                moss = min(1, max(0, .85+1.25*b+1.4*chips+grit))
                tint = (101*moss, 66*moss, 3*moss)
                height += .127*moss+.17*grit
                rough = 199+22*grit
            else:
                tint = (58*rust+99*lichen, 4+23*rust+83*lichen, 7+35*lichen)
                rock = rock*(1-.51*spray)+salt*121
                rough = 156+25*grit+16*chips-87*spray
            colour.extend(byte(rock+c) for c in tint)
            wet.extend((0, byte(rough), 8))
            profile.append(height)
        albedo.append(colour)
        finish.append(wet)
        relief.append(profile)
    normal = []
    for j in range(h):
        normals = bytearray()
        for i in range(w):
            x = 1.63*(relief[j][i-1]-relief[j][(i+1) % w])
            y = 1.63*(relief[(j+1) % h][i]-relief[j-1][i])
            k = 126/sqrt(x*x+y*y+1)
            normals.extend((128+round(k*x), 128+round(k*y), 128+round(k)))
        normal.append(normals)
    for name, rows in zip(("basalt", "joints", "tide"), (albedo, normal, finish)):
        art.png(name, w, h, rows)


def spindrift():
    """Breaking water blowing along the base of the cliffs."""
    rng = Random(4108)
    w, h = 256, 64
    eddy, vein, fleck = (field(rng, *dims) for dims in [(9, 4), (32, 7), (83, 24)])
    colour, normals, finish = [], [], []
    for j in range(h):
        base, normal, rough = bytearray(), bytearray(), bytearray()
        for i in range(w):
            u, v = i/w, j/h
            curl = eddy(u, v)
            tendril = vein(u+.016*curl, v+.21*curl)
            drop = fleck(u, v)+rng.uniform(-.42, .42)
            foam = max(0, min(1, 1.53-1.11*v+.67*curl+1.04*tendril+.63*drop))
            base.extend((byte(34+214*foam), byte(65+186*foam), byte(72+179*foam)))
            normal.extend((byte(128+48*tendril), byte(128+45*drop), 229))
            rough.extend((0, byte(66+116*foam), 16))
        colour.append(base)
        normals.append(normal)
        finish.append(rough)
    for name, rows in zip(("spindrift", "spray", "froth"), (colour, normals, finish)):
        art.png(name, w, h, rows)


class Skerry:
    def __init__(self, seed, x, z, dip):
        self.rng = Random(seed)
        self.x, self.z = x, z
        self.dip = dip
        self.stone = art.Mesh("basalt")
        self.surf = art.Mesh("spindrift")
        self.erosion = Random(seed+510)
        self.wind = Random(seed+819)

    def breaker(self, shore):
        # The sea mesh stays still. Its normal map moves over the swells.
        # Let both edges of the ribbons cut back under the same surface.
        rng = self.rng
        rows, u = [], 0
        for p, q in zip(shore, shore[1:]+shore[:1]):
            dx, dz = q[0]-p[0], q[2]-p[2]
            length = hypot(dx, dz)
            segments = max(2, round(length/.81))
            for i in range(segments):
                x, _, z = art.lerp(p, q, i/segments)
                band = []
                width = rng.uniform(.64, 2.71)
                for d, lift in ((-.82, -.21), (.24, rng.uniform(.091, .31)), (1., -.098)):
                    a, b = x-dz*width*d/length, z+dx*width*d/length
                    swell = sea.swell_height(a+self.x, b+self.z)
                    band.append((a, sea.LEVEL+swell+lift, b))
                rows.append((u, band))
                u += length/segments/8
        for (u0, a), (u1, b) in zip(rows, rows[1:]+[(u, rows[0][1])]):
            for k in (0, 1):
                pts = a[k+1], b[k+1], b[k], a[k]
                uv = (u0, (k+1)/2), (u1, (k+1)/2), (u1, k/2), (u0, k/2)
                for j in (1, 2):
                    tri = pts[0], pts[j], pts[j+1]
                    # The outside edge folds back on itself in tight coves.
                    if art.normal(*tri)[1] > .1:
                        self.surf.face(tri, uv=[uv[0], uv[j], uv[j+1]])

    def tussock(self, p):
        rng = self.wind
        h = rng.uniform(.14, .43)
        for i in range(5):
            lean = rng.uniform(-.1, .34)
            a = tau*i/5
            blade = art.add(p, (.17*cos(a), .016, .17*sin(a)))
            tip = art.add(p, (lean+.19*cos(a), h*rng.uniform(.65, 1.28), .17*sin(a)+.03))
            u = rng.random()
            uv = [(u, .965), (u+.024, .965), (u+.016, .996)]
            self.stone.face([p, blade, tip], uv=uv)
            self.stone.face([blade, p, tip], uv=uv)

    def ledge(self, x, z, rx, rz, height, *, crown=.56, turf=False, n=9, surf=True, flat=False):
        """One slab split from an inclined flow, with its own chipped edges."""
        rng = self.rng
        # Break large faces along shared edges. A cache per slab welds the
        # displacement across UV seams and over the turf at the rim.
        cracks = {}
        def edge(p, q):
            key = (p, q) if p < q else (q, p)
            if key not in cracks:
                rough = self.erosion.uniform
                u, y, v = art.lerp(p, q, .5)
                length = min(4., hypot(*art.sub(p, q)))
                scale = length*min(1., max(0., y*2))
                if flat and y == height:
                    scale *= min(1., max(0., (hypot((u-x)/rx, (v-z)/rz)-.57)*4))
                cracks[key] = (u+scale*rough(-.17,.17), y+scale*rough(-.093,.093), v+scale*rough(-.17,.17))
            return cracks[key]

        def triangle(pts, uv, depth):
            if not depth:
                self.stone.face(pts, uv=uv)
                if turf and not flat and uv[0][1] > .66 and self.wind.random() < .18:
                    self.tussock(pts[0])
                return
            middle = [edge(pts[i-1], pts[i]) for i in range(3)]
            tex = [art.lerp(uv[i-1], uv[i], .5) for i in range(3)]
            triangle(middle, tex, depth-1)
            for i in range(3):
                j = (i+1) % 3
                triangle((middle[i], pts[i], middle[j]), (tex[i], uv[i], tex[j]), depth-1)

        # Small talus needs no extra edges. Reserve the second pass for
        # tall faces close enough for their cracks to break the skyline.
        depth = int(height > 1.95 and surf)+int(height > 8.5 and surf and abs(self.x) < 70)
        phase = rng.random()*tau
        offset = rng.random()
        corners = []
        for i in range(n):
            angle = phase+tau*(i+rng.uniform(-.23, .23))/n
            radius = rng.uniform(.79, 1.18)
            corners.append((rx*radius*sin(angle), rz*radius*cos(angle)))
        # Every split has a distinct leaning top. A bevel at the upper edge
        # and a foot eroded by the waves interrupt the long vertical faces.
        roll = rng.uniform(-.21, .21)
        rings = [(-1.3, .92), (.17, 1), (.48, .79+.33*crown), (.85, .21+.92*crown), (1., crown)]
        if height < 2:
            rings = [rings[0], rings[1], rings[3], rings[4]]
        sections = []
        for i, (dx, dz) in enumerate(corners):
            level = 1 if flat else rng.uniform(.88, 1.04)+roll*dx/rx
            section = []
            for j, (elevation, width) in enumerate(rings):
                if j == 0:
                    y = elevation
                elif j == 1:
                    y = rng.uniform(-.21, .14)
                else:
                    y = height*level*elevation
                    if j != len(rings)-1:
                        y *= rng.uniform(.84, 1.04)
                scale = width*rng.uniform(.91, 1.08)
                section.append((x+dx*scale+y*self.dip, y, z+dz*scale-.067*y))
            sections.append(section)
        if surf:
            self.breaker([s[1] for s in sections])
        def cliff(p, u):
            return u, .55-.061*min(p[1], 1.5)-.392*max(0, p[1]-1.5)/max(4, height)
        def cap(p):
            return offset+p[0]/10, (.84 if turf else .247)+.135*(p[2]-z)/max(rz*1.35, 2)
        u = offset
        top = (x+self.dip*height, height, z-.067*height)
        for a, b in zip(sections, sections[1:]+sections[:1]):
            v = u+hypot(*art.sub(a[1], b[1]))/9
            for j in range(1, len(a)):
                p, q, r, s = a[j-1], b[j-1], b[j], a[j]
                triangle([p, q, r], [cliff(p, u), cliff(q, v), cliff(r, v)], depth)
                triangle([p, r, s], [cliff(p, u), cliff(r, v), cliff(s, u)], depth)
            pts = top, a[-1], b[-1]
            triangle(pts, list(map(cap, pts)), depth)
            u = v

    def scree(self, x, z, rx, rz, count, size):
        rng = self.rng
        for i in range(count):
            angle = i*tau/count+rng.uniform(-.37, .37)
            spread = rng.uniform(.75, 1.29)
            r = size*rng.uniform(.21, 1)
            self.ledge(x+rx*spread*sin(angle), z+rz*spread*cos(angle), r, r*rng.uniform(.51, 1.2),
                       .22+r*rng.uniform(.36, 1.08), n=6, surf=False, crown=.48)

    def export(self, lines, body, key, name):
        for i, (mesh, normal, finish, desc) in enumerate((
            (self.stone, "joints", "tide", "Broken basalt faces with a wet tide mark and thin turf"),
            (self.surf, "spray", "froth", "Spindrift collecting in the clefts at high water"),
        )):
            label = name+("_wash" if i else "")
            dims = tuple(max(axis)-min(axis) for axis in zip(*mesh.edges))
            mesh.export(label, desc, normal_map=normal, finish_map=finish, assembly=True)
            body(key+i, dims, (self.x, 0, self.z))
            lines.extend([f"{key+i}.collision off", f"{key+i}.model models/{label}.gltf"])
            if i:
                lines.append(f"{key+i}.flow -.064 0")
                lines.append(f"{key+i}.emission .29 .34 .37")
