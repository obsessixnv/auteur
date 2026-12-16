"""One continuous walkable slab. Gratings, joints and paint all sit at grade."""
from math import hypot
from random import Random

from basalt import byte
from sea import field
from workshop import art


def paint():
    rng = Random(865)
    # The whole surface gets one print, so the aggregate and the pools of
    # standing water run across slab boundaries without a mirrored repeat.
    scale = 40
    width, height = 18*scale, 34*scale
    wet, rain, stain, grit = (field(rng, u, v) for u, v in
                              [(9, 22), (25, 67), (21, 33), (123, 241)])
    tiles = [[rng.uniform(-8, 8) for i in range(6)] for j in range(10)]
    colour, relief, finish = [], [], []
    for j in range(height):
        row, bump, wear = bytearray(), bytearray(), bytearray()
        v = (j+.5)/height
        z = v*34-28
        slab_z, along = divmod(z+28, 3.4)
        sz = min(along, 3.4-along)
        for i in range(width):
            u = (i+.5)/width
            x = u*18-9
            slab_x, across = divmod(x+9, 3)
            sx = min(across, 3-across)
            edge = min(9-abs(x), 17-abs(z+11))
            salt = stain(u, v)
            sand = grit(u, v)
            chip = 2*rng.random()-1
            slick = wet(u, v)+.54*rain(u, v)+.23*sand+.1*chip
            puddle = max(0., min(1., (slick-.29)*4))
            # The wheel marks sweep from the truck apron into the yard.
            tracks = abs(hypot(x+9, z+12)-7.62)
            rubber = max(0., 1-4.9*abs(tracks-.94)) if z < -12 else 0
            fleck = 12*chip+16*chip**5
            value = (tiles[int(slab_z)][int(slab_x)]+11*salt+10*sand+fleck
                     -14*rubber-15*puddle-12*max(0., 1-edge))
            rough = 148+13*chip-83*puddle-26*rubber-19*slick
            metal = 10
            rgb = 86, 85, 80
            # A wet chamfer along each saw cut, with occasional spalled edges.
            seam = min(sx, sz)
            height_x, height_y = 0, 0
            if seam < .056+.018*chip+.02*sand:
                if seam < .018+.011*chip:
                    rgb = 26, 27, 24
                    rough = 70
                    value *= .4
                elif sx < sz:
                    height_x = -51 if across < 1.5 else 51
                else:
                    height_y = 51 if along < 1.7 else -51
                value -= 8

            # Paired loading lines at the apron, ochre scuffs along the
            # pedestrian route and splayed hatching where the rail turns.
            route = abs(abs(x)-2.15)
            hatch = edge < .73 and (abs(x)-abs(z+11)) % 1.07 < .4
            bay = (-24 < z < -16 and x < -5.2) or (-13 < z < -7 and x > 5.2)
            stop = min(abs(abs(z+(20 if x < 0 else 10))-(4 if x < 0 else 3)), abs(abs(x)-5.2))
            ivory = route < .075 and -24 < z < 2 and (z+27) % 4.1 < 2.64
            amber = hatch or .73 <= edge < .84 or (bay and stop < .17)
            if (ivory or amber) and seam > .019 and chip+.72*sand+.31*salt > -.93:
                rgb = (206, 197, 167) if ivory else (211, 147, 42)
                value += 5*sand-15*rubber
                puddle *= .32
                rough = 166-48*puddle+19*chip
            # Cast-iron heel-proof grilles in the two linear drains.
            slot = abs(abs(x)-6.62)
            if slot < .168:
                metal = 145
                rough = 96+13*chip
                value *= .52
                if slot > .14 or abs((z+.5) % 1-.5) < .024:
                    rgb = 114, 110, 97
                elif slot > .024 and j % 4 < 2:
                    rgb = 12, 14, 14
                    metal = 15
                    height_y = 60 if j % 4 == 0 else -60
                else:
                    rgb = 67, 68, 64
            # Mortised lashing eyes near the edge of each outer bay.
            socket = hypot(abs(x)-7.53, along-1.7)
            if socket < .155:
                rgb = (117, 110, 96) if socket > .11 or abs(along-1.7) < .024 else (21, 24, 21)
                metal = 172
                value *= .47
                rough = 85
            row.extend((byte(rgb[0]+value), byte(rgb[1]+value), byte(rgb[2]+value)))
            wet_grit = 1-.9*puddle
            dx = wet_grit*(12*chip+8*chip**5+height_x)
            dy = wet_grit*(rng.uniform(-14, 14)+height_y)
            bump.extend((byte(128+dx), byte(128+dy), 252))
            wear.extend((0, byte(rough), metal))
        colour.append(row)
        relief.append(bump)
        finish.append(wear)
    for name, pixels in zip(("hardstand", "pebble", "slick"), (colour, relief, finish)):
        art.png(name, width, height, pixels)


def slab(mesh, centre, width, length, uv):
    x, y, z = centre
    top = [(x+u*width/2, y, z+v*length/2) for u, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    base = [(a, y-.6, b) for a, _, b in top]
    mesh.face(top, uv=uv)
    mesh.face(base[::-1], uv=uv[::-1])
    for i in range(4):
        mesh.face([base[i-1], base[i], top[i], top[i-1]],
                  uv=[(.31, .49), (.36, .49), (.36, .41), (.31, .41)])


def build(lines, body):
    paint()
    deck = art.Mesh("hardstand")
    uv = [(0, 1), (1, 1), (1, 0), (0, 0)]
    slab(deck, (0, .3, 0), 18, 34, uv)
    deck.export("yard", "Flat rain-slick working apron with loading paint and drainage",
                normal_map="pebble", finish_map="slick")
    apron = art.Mesh("hardstand")
    slab(apron, (-13.5, 0, -20), 9, 10, [(.5*u, .7+.3*v) for u, v in uv])
    slab(apron, (19.5, 0, -15.75), 21, 43.5, uv)
    slab(apron, (7.5, 0, 11), 33, 10, [(.57*v, 1-u) for u, v in uv])
    apron.export("apron", "Outer paving under the engine, tank and service bays",
                 normal_map="pebble", finish_map="slick", assembly=True)
    body(405, (48, .6, 53.5), (0, 0, 0))
    lines += ["405.collision off", "405.model models/apron.gltf"]
