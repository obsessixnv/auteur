"""Bake the Keep's damp ashlar and architectural colour, normal and finish maps."""
from math import atan2, cos, floor, hypot, pi, sin, sqrt
from pathlib import Path
from random import Random
from workshop import art


# A four by four sheet. The rose occupies the first four tiles at top left.
TILES = {
    'rose': (0, 0), 'red': (2, 0), 'amber': (3, 0),
    'slate': (2, 1), 'ember': (3, 1), 'moon': (3, 1.5),
    'stone': (0, 2), 'shadow': (1, 2), 'ivory': (2, 2), 'moss': (3, 2),
    'iron': (0, 3), 'gold': (1, 3), 'lead': (2, 3), 'black': (3, 3),
}
PIGMENT = {
    'stone': ('978c80', 158, 3), 'shadow': ('665e59', 161, 5),
    'ivory': ('c4b8a0', 148, 3), 'moss': ('626655', 186, 3),
    'iron': ('474248', 96, 188), 'gold': ('bd8a4c', 97, 183),
    'lead': ('586466', 121, 152), 'black': ('17161c', 191, 6)
}
SIZE = 768


def clip(x):
    return min(255, max(0, round(x)))


def clouds(rng, n, k):
    """Tileable smooth value noise."""
    vals = [[rng.uniform(-1, 1) for _ in range(k)] for _ in range(k)]
    table = []
    for i in range(n):
        pos = k*i/n
        left = floor(pos)
        t = pos-left
        table.append((left, (left+1)%k, t*t*(3-2*t)))
    for a, b, t in table:
        line = [(1-t)*x+t*y for x, y in zip(vals[a], vals[b])]
        for i, j, u in table:
            yield line[i]*(1-u)+line[j]*u


def noise(rng, n):
    return zip(*(clouds(rng, n, k) for k in (6, 21, 65, 188)))


def maps(name, samples, size=SIZE):
    colour, finish = bytearray(), bytearray()
    h = []
    for rgb, height, roughness, metallic, mask in samples:
        colour.extend(map(clip, rgb))
        finish.extend((clip(mask), clip(roughness), clip(metallic)))
        h.append(height)
    assert len(h) == size*size
    relief = bytearray()
    for i in range(len(h)):
        x = i%size
        a = h[i-1 if x else i+size-1] - h[i+1 if x<size-1 else i-size+1]
        b = h[(i+size)%len(h)] - h[i-size]
        length = 127/sqrt(1+a*a+b*b)
        relief.extend((clip(128+length*a), clip(128+length*b), clip(128+length)))
    for ext, raw in (('', colour), ('_normal', relief), ('_finish', finish)):
        art.png('keep_'+name+ext, size, size,
                (raw[i:i+size*3] for i in range(0, len(raw), size*3)))


def ashlar():
    """Random length courses. Chips, runoff and mortar share a height field."""
    rng = Random(852)
    n = SIZE
    courses = []
    rows = 10
    for _ in range(rows):
        cols = rng.choice((5, 6, 6, 7))
        cuts = [0]+[(j+rng.uniform(-.31, .31))*n/cols for j in range(1,cols)]+[n]
        stones = [(lo, high, rng.uniform(-17, 15), rng.uniform(-.14, .14))
                  for lo, high in zip(cuts, cuts[1:])]
        courses.append((rng.random()*n, stones))
    for i, (large, cloud, grain, grit) in enumerate(noise(rng, n)):
        x, y = i%n, i//n
        wear = 1.65*grain+1.12*grit
        v = (y + wear + .83*cloud)*rows/n
        yoff, stones = courses[floor(v)%rows]
        u = (x+yoff+wear+1.6*cloud)%n
        for lo, hi, tint, tilt in stones:
            if u < hi:
                break
        dy = min(v%1, 1-v%1)*n/rows
        dx = min(u-lo, hi-u)
        rim = min(dx, dy) - max(0, grit+grain-.41)*5.5
        bevel = max(0, min(1, (rim-1.6)/4))
        occlusion = 1-max(0, min(1, (rim-.4)/7.6))
        damp = max(0, .54*large+.27*cloud+.15*grain+.11*grit)
        lichen = max(0, (large+.53*cloud+.22*grit-.71)*2.1)
        vein = .5+.5*cos(.045*x+large*5+grain*.73)
        dust = rng.uniform(-5.4, 5.4)
        luma = (113+tint+cloud*11+grain*13+grit*9+dust-occlusion*54
                +9*vein+tilt*(v%1-.5)*53-damp*38)
        pigment = (luma+7-lichen*13, luma+lichen*2, luma-4-lichen*19)
        h = (1.66*bevel+.41*cloud+.29*grain+.16*grit+.015*dust+
             (.35*vein+tilt*7*(v%1))*bevel)
        yield pigment, h, 177-damp*103+occlusion*39+grit*14, 4, 0


def glass(x, y, tile, grain, fine):
    """One radial wheel and two diamond-leaded lancet fields."""
    if tile == 'rose':
        x, y = 2*x-1, 2*y-1
        radius = hypot(x,y)
        th = atan2(x,y)
        wedge = th*12/pi
        az = abs((wedge+1)%2-1)
        petal = radius-.53+.1*cos(az*pi)
        arc = hypot(az*.22, petal*1.14)
        rim = min(abs(radius-k) for k in (.19, .27, .73, .78, .92))
        seed = int((wedge+1)//2)
        if radius<.19 or rim<.029:
            hue = 'gold'
        elif radius>.78:
            hue = 'ice' if int(az*3)%2 else 'red'
        elif arc<.12:
            hue = 'gold' if seed%2 else 'ice'
        elif arc<.16:
            hue = 'red'
        else:
            hue = 'red' if seed%3 or az<.68 else 'ice'
        lead = min(rim, abs(arc-.13), min(az,1-az)*radius*.26)
        line = min(1, max(.035, (lead-.004)/.009))
    else:
        u = (x*5+y*9)%1
        v = (x*5-y*9)%1
        line = max(.027, min(1, (min(u,v,1-u,1-v)-.024)*39))
        # Small mismatched panes and a winding stem in each field of glass.
        col = floor(x*5+y*9)+floor(x*5-y*9)
        row = floor(x*5+y*9)-floor(x*5-y*9)
        root = sin(col*12.09+row*34.7)
        hue = 'gold' if tile == 'amber' else 'red'
        if root<-.87:
            hue = 'red' if tile == 'amber' else 'carmine'
        if abs(x-.5)>.378:
            hue = 'ice' if tile == 'red' else 'red'
        stem = abs(abs(x-.5)-(.098+.057*sin(y*5*pi)))
        if stem<.025 and tile == 'red':
            hue = 'gold'
        if tile == 'moon':
            hue = 'ice' if abs(x-.5)<.377 else 'gold'
            if root<-.76:
                hue = 'night'
        line *= .85+.15*root
    base = {'red': (218, 66, 34), 'ice': (54, 118, 148), 'gold': (251, 157, 59),
            'carmine': (146, 40, 41), 'night': (52, 72, 131)}[hue]
    light = min(1.11, max(.42, .83+.38*grain+.16*fine))
    return (tuple(k*light*line for k in base), .26*(1-line)+.095*fine, 84, 12, 149*line)


def ornament():
    n = SIZE//4
    rng = Random(798)
    labels = {xy: name for name, xy in TILES.items()}
    for i, (a, b, c, d) in enumerate(noise(rng, SIZE)):
        xx, yy = i%SIZE, i//SIZE
        tag = labels.get((xx//n, yy//n), 'rose')
        x, y = (xx%n+.5)/n, (yy%n+.5)/n
        fine = rng.uniform(-1, 1)
        grain = .48*b+.56*c+.28*d
        if tag in ('rose','red','amber'):
            if tag == 'rose':
                x, y = (xx+.5)/(2*n), (yy+.5)/(2*n)
            yield glass(x, y, tag, grain, d)
        elif tag == 'ember' and y>=.5:
            yield glass(x, 2*y-1, 'moon', grain, d)
        elif tag == 'ember':
            luma = max(.1, min(1, .77+grain*.66+.14*fine))
            yield (255, 91+111*luma, 24+76*luma), .12*d, 69, 3, 255*luma
        elif tag == 'slate':
            v = y*12+.048*d
            u = (x*7 + .5*(floor(v)%2)+.016*b)%1
            hem = (v-.21*(2*u-1)**2)%1
            edge = min(hem, 1-hem, u, 1-u)
            face = max(0, min(1, edge*14))
            tile = 7*sin(91*floor(v)+.83*floor(x*7))
            val = 26+face*32+tile+grain*14+fine*4
            yield (val-7, val, val+8), .81*face+hem*.51+.1*d, 109+23*c, 18, 0
        else:
            colour, rough, metal = PIGMENT[tag]
            rgb = bytes.fromhex(colour)
            rim = min(x,y,1-x,1-y)
            shadow = max(0, 1-14*rim)
            stain = max(0, .61*a+.38*b+.48*d-.32)
            tooth = (a*9+b*15+c*12+d*13+fine*9-31*shadow-54*stain)
            if tag == 'moss':
                tooth -= max(0,b+sin(x*66)*.18+grain)*31
            if metal>100:
                green = max(0, 1.34*grain+.4*a-.48)
                tooth *= .68
            else:
                green = max(0, grain+a-.69)*.64
            hue = tuple(k+tooth+p*green for k,p in zip(rgb,(-51, 8, 12)))
            h = (.39*b+.34*c+.21*d+.091*fine-.56*shadow)*(.36 if metal>100 else 1)
            yield hue, h, rough+d*19-stain*73+green*38, metal, 0


if __name__ == '__main__':
    art.MODELS = Path(__file__).parent
    maps('ashlar', ashlar())
    maps('tracery', ornament())
