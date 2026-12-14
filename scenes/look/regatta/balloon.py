"""Pattern, cut and sew the five aerostats for the alpine regatta."""
import base64
import json
from math import cos, exp, hypot, pi, sin, tau
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "semi-realistic"))
import forms
import paint
from forms import Mesh, RGB, cross, mix, mul, norm, sub
sys.path.pop(0)

SEED = 51403
SIZE = 512
GORES = 16
WIDTH = SIZE // GORES
WAIST = 196

# Core cloth, adjacent gore, shadow panel, braid, enamel.
COLOURS = {
    "vermilion": ("e93223", "ff6930", "ae1724", "ffc244", "342344"),
    "goldenrod": ("ffae12", "ffcf3c", "dd5b12", "ffdf72", "603042"),
    "petrol blue": ("00658b", "0598af", "103256", "ffc34c", "122343"),
    "mint green": ("179c7c", "62d5aa", "006459", "f9c047", "143e49"),
    "indigo": ("493595", "7560c8", "24205a", "ffa744", "232043"),
}


def vertex(mesh, point, normal, uv):
    index = len(mesh.positions)
    mesh.positions.append(point)
    mesh.normals.append(normal)
    mesh.uv.append(mul(uv, 1/SIZE))
    return index


def loft(mesh, rings, charts, gaps, top, bottom=None):
    """Sew loops in section order. Leave measured eyelets for the suspension."""
    n = len(rings[0])
    rows = []
    holes = []
    for k, (ring, (left, right, y)) in enumerate(zip(rings, charts)):
        above = rings[k-1] if k else [top]*n
        below = rings[k+1] if k+1 < len(rings) else [bottom]*n
        row = []
        for j in range(n+1):
            i = j % n
            along = sub(ring[(i+1) % n], ring[i-1])
            down = sub(below[i] or ring[i], above[i])
            normal = norm(cross(down, along))
            row.append(vertex(mesh, ring[i], normal, (left+(right-left)*j/n, y)))
        rows.append(row)
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        for j in range(n):
            if (k, j) in gaps:
                holes.append([mesh.positions[i] for i in (a[j], b[j], b[j+1], a[j+1])])
            else:
                mesh.indices.extend((a[j], b[j], b[j+1], a[j], b[j+1], a[j+1]))
    for k, pole, sign in ((0, top, 1), (-1, bottom, -1)):
        if pole is None:
            continue
        left, right, y = charts[k]
        for j in range(n):
            p = vertex(mesh, pole, (0, sign, 0), (left+(right-left)*(j+.5)/n, y-3*sign))
            a, b = rows[k][j:j+2]
            mesh.indices.extend((a, b, p) if sign > 0 else (b, a, p))
    return holes


def canopy(mesh):
    """A quarter ellipse meets a cubic skirt with a common tangent."""
    slices = 10
    n = GORES*slices
    equator, mouth = .57, -.85
    cap = [(sin(t*pi/40), equator+.89*cos(t*pi/40)) for t in range(21)]
    skirt = [(1-1.31*t*t+.47*t**3, equator+(mouth-equator)*t)
             for t in (j/22 for j in range(23))]
    rings, charts = [], []

    def loop(r, y, v, depth):
        points = []
        for j in range(n):
            theta = tau*j/n
            # Keep each load tape taut while the fabric bellies between tapes.
            tuck = (1-abs(cos(pi*j/slices)))**.95
            radius = r - depth*tuck*r**1.5
            points.append((radius*sin(theta), y, radius*cos(theta)))
        rings.append(points)
        charts.append((0, SIZE, v))

    # Arc length gives roughly constant stitch spacing from valve to skirt.
    for profile, start, end in ((cap, 5, WAIST), (skirt, WAIST, 416)):
        distance = [0.]
        for a, b in zip(profile, profile[1:]):
            distance.append(distance[-1]+hypot(*sub(a, b)))
        for (r, y), d in zip(profile[1:], distance[1:]):
            loop(r, y, start+(end-start)*d/distance[-1], .045)
    loop(.159, -.885, 425, 0)
    loop(.145, -.885, 431, 0)
    loop(.145, -.865, 436, 0)
    gaps = {(len(rings)-3, j*slices+5) for j in range(GORES) if j % 4 in (1, 2)}
    return loft(mesh, rings, charts, gaps, (0, 1.46, 0))


def gondola(mesh):
    """One turned section runs from the burner down to the floor, then up
    the inside of a wicker basket, over its leather rim and down the outside.
    """
    rings, charts = [], []
    n = 48

    def loop(y, r, v, material, depth=None):
        def coord(x):
            if depth is None:
                return x
            return (1 if x >= 0 else -1)*abs(x)**.48
        rings.append([(r*coord(sin(tau*j/n)), y, (depth or r)*coord(cos(tau*j/n)))
                      for j in range(n)])
        charts.append((*material, v))

    metal = (360, 410)
    cane = (4, 346)
    for y, r, v in [
        (-.985, .020, 453), (-1.040, .028, 458), (-1.044, .051, 461),
        (-1.058, .051, 465), (-1.062, .041, 468), (-1.104, .037, 475),
        (-1.110, .049, 477), (-1.124, .049, 481), (-1.128, .021, 486),
        (-1.383, .021, 502),
    ]:
        loop(y, r, v, metal)
    # The hidden join between the foot of the burner and the inner floor
    # crosses the atlas. The lip and outer walls have continuous UVs.
    loop(-1.396, .126, 508, cane, .093)
    loop(-1.277, .146, 507, cane, .111)
    loop(-1.250, .144, 504, cane, .109)
    loop(-1.237, .152, 501, cane, .117)
    ledge = len(rings)-1
    loop(-1.237, .171, 498, cane, .136)
    loop(-1.247, .181, 495, cane, .146)
    loop(-1.270, .181, 491, cane, .146)
    loop(-1.277, .170, 489, cane, .135)
    loop(-1.431, .148, 462, cane, .113)
    loop(-1.437, .153, 460, cane, .118)
    loop(-1.453, .153, 457, cane, .118)
    loop(-1.460, .144, 454, cane, .109)
    gaps = {(ledge, j) for j in range(n) if j % 12 in (4, 7)}
    return loft(mesh, rings, charts, gaps, (0, -.942, 0), (0, -1.46, 0))


def suspension(mesh, collar, basket):
    """Each webbing strap shares four welded edges at both ends."""
    for upper, lower in zip(collar, basket, strict=True):
        a, b, c, d = lower
        pairs = list(zip(upper, [b, a, d, c]))
        last = upper
        v = 451
        for t, scale, end in [(.05, 1.2, 457), (.09, .82, 463),
                              (.66, .82, 478), (.70, 1.28, 483),
                              (.93, 1.30, 495), (1., 1., 504)]:
            row = [mix(x, y, t) if t < 1 else y for x, y in pairs]
            if scale != 1:
                centre = mul(tuple(map(sum, zip(*row))), .25)
                row = [mix(centre, p, scale) for p in row]
            uv = [(427, v), (461, v), (461, end), (427, end)]
            for j in range(4):
                mesh.face([last[j-1], last[j], row[j], row[j-1]], [mul(p, 1/SIZE) for p in uv])
            last, v = row, end


def export(mesh, models):
    mesh.save("regatta-0", "regatta")
    root = json.loads((models/"regatta-0.gltf").read_text())
    payload = root["buffers"][0]
    content = base64.b64decode(payload["uri"].split(",")[1])
    payload["uri"] = "regatta.bin"
    (models/payload["uri"]).write_bytes(content)
    for i, colour in enumerate(COLOURS):
        name = f"regatta-{i}"
        root["images"][0]["uri"] = name+".png"
        (models/(name+".gltf")).write_text(json.dumps(root, indent=2)+"\n")
        (models/(name+".recipe")).write_text(
            f"provider fixture\nprompt Alpine sun balloon in {colour}, woven gondola\n"
            f"seed {SEED}\nscale 1\ntriangles {len(mesh.indices)//3}\ncost 0\n")


def build(models: Path) -> None:
    """Write five textured glTFs sharing one mesh and both data maps."""
    models.mkdir(exist_ok=True, parents=True)
    old = forms.MODELS, paint.MODELS
    try:
        forms.MODELS = paint.MODELS = models
        mesh = Mesh()
        suspension(mesh, canopy(mesh), gondola(mesh))
        export(mesh, models)
        textile()
    finally:
        forms.MODELS, paint.MODELS = old


def stitch(x, y):
    """Sample a repeating strip four gores wide. The eight points alternate
    long and short lancets, with the yarn interlaced at their common hub.
    """
    base, light, shade, gold, dark, ivory = range(6)
    panel = int((x+WIDTH/2)//WIDTH)
    plain = (base, light, shade, light)[panel%4]
    dx = abs((x+WIDTH/2)%WIDTH-WIDTH/2)
    if y < 44:
        return dark if y < 26 else (gold if y < 32 else ivory)
    if y < 113:
        # The valve sends long and short ivory points down alternate gores.
        tip = 54 + (1-dx/16)*(50 if panel%2 else 28)
        if y < tip:
            return ivory
        if y < tip+6:
            return gold
        if abs(dx-12) < .68:
            return ivory
        if dx*3+abs(y-100) < 9 and not panel%2:
            return gold
        return plain
    if y < 129:
        if y < 115 or y > 126:
            return gold
        if abs(y-121)+dx*.52 < 4:
            return ivory
        return shade
    if y < 258:
        # Correct for the different warp and weft texel pitches at the waist.
        a = abs((x+64)%128-64)
        b = abs(y-WAIST)*.63
        u, v = max(a, b), min(a, b)
        ray = min(u+2.18*v, .81*(u+v+2.4*(u-v)))
        if ray < 37:
            radius = .4*v+u
            if radius < 5:
                return gold
            if radius < 9:
                return shade
            if radius < 11:
                return gold
            return ivory if ray < 33 else gold
        if abs(a-26)+1.4*abs(b-13) < 4:
            return gold
        if abs(a-13)+.72*abs(b-26) < 3.2:
            return ivory
        if abs(a-44)+b < 3:
            return ivory
        # A lozenge between suns carries four smaller compass points.
        a = 64-a
        if a*.96+b*.68 < 15:
            r = min(a+2.6*b, 2.6*a+.75*b)
            if r < 8:
                return gold
            return shade if a+b*.71 < 11 else ivory
        if a+abs(b-28) < 4.5:
            return gold
        return plain
    if y < 316:
        # Countermarching ivory and gold chevrons, including a dark selvedge.
        band = y-275-(dx-8)*1.3
        if abs(band-12) < 5:
            return ivory
        if abs(band-.5) < 3:
            return gold
        if abs(band-24) < 2:
            return gold
        if abs(band-12) < 9:
            return shade
        return plain
    if y < 392:
        if abs(dx-12) < .75:
            return gold
        if dx*3+abs(y-338) < 14:
            return ivory
        if y > 348+dx*2 and panel%2:
            return ivory
        if y > 355+dx*2:
            return shade
        return plain
    if y < 408:
        return gold if abs(y-400) > 4 else ivory
    return dark


def trimmings(x, y):
    """Return colour, relief, roughness and metalness of basket and fittings."""
    if x < 354:
        if 462 <= y < 489:
            # A horizontal reed passes alternately over and under each upright.
            t = (x*.15 + (y//3 % 2)*.5)%1
            arc = sin(t*pi)
            edge = (y%3 == 2)
            depth = .2*arc-.18*edge
            colour = mix((137, 65, 27), (255, 193, 95), .8*arc-.22*edge)
            if (x+10)%43 < 4:
                return (122, 59, 33), .26, 160, 0
            return colour, depth, 193, 0
        if y in (459, 493, 499):
            return (222, 141, 68), .18, 163, 0
        return (115, 49, 26), .09*cos(.2*x), 147, 0
    if x < 420:
        if y < 460:
            return (255, 157+6*(460-y), 42), .02, 202, 0
        if y < 470 or 476 <= y < 485:
            return (235, 149, 52), .13, 78, 196
        return (46, 37, 45), .03*sin(x), 102, 153
    if y < 458 or 480 < y < 492:
        return (219, 148, 58), .1, 92, 178
    return (77, 42, 34), .02*sin(x+y), 174, 0


def textile():
    """Share the stitch relief and finish across all five dyes."""
    rng = Random(SEED)
    palettes = [[RGB(s) for s in shades]+[(255, 240, 198)] for shades in COLOURS.values()]
    colours = [[] for _ in palettes]
    heights, finish = [], []
    for y in range(SIZE):
        relief, surface = [], []
        rows = [[] for _ in palettes]
        # All four quarters carry the same embroidery, but different creases.
        if y < 444:
            repeat = [tuple(stitch(x+i, y+j) for i in (.25, .75) for j in (.25, .75))
                      for x in range(4*WIDTH)]
        for x in range(SIZE):
            grain = rng.uniform(-1, 1)
            if y < 444:
                a, b, c, d = repeat[x%(4*WIDTH)]
                dyed = [p[a] for p in palettes] if a == b == c == d else [
                    tuple((i+j+k+l)*.25 for i, j, k, l in zip(p[a], p[b], p[c], p[d]))
                    for p in palettes]
                distance = abs((x+.5)%WIDTH-WIDTH/2)
                tape = exp(-distance*distance*.32)
                thread = distance == 1.5 and y%5 < 3
                seam = y%42 == 19
                crease = sin(.6*x+.13*y+.5*sin(.21*y)) * exp(-distance*.18)
                woven = .075 if a in (3, 5) else 0
                height = woven-.21*tape+.065*thread-.065*seam+.04*crease
                level = 1-.27*tape+.075*thread-.075*seam+.064*crease
                rough, metal = (151 if woven else 180), 0
            else:
                rgb, height, rough, metal = trimmings(x, y)
                dyed = [rgb]*len(palettes)
                level = 1
            level += .022*grain
            for row, (r, g, b) in zip(rows, dyed):
                row.append((r*level, g*level, b*level))
            relief.append(height+.023*grain)
            surface.append((0, rough+7*grain, metal))
        for image, row in zip(colours, rows):
            image.append(row)
        heights.append(relief)
        finish.append(surface)

    def normal(x, y):
        dx = heights[y][x-1]-heights[y][(x+1)%SIZE]
        dy = heights[(y+1)%SIZE][x]-heights[y-1][x]
        scale = 127/hypot(dx, dy, 1)
        return (128+scale*dx, 128+scale*dy, 128+scale)
    paint.picture("regatta-relief", SIZE, SIZE,
                  ([normal(x, y) for x in range(SIZE)] for y in range(SIZE)))
    paint.picture("regatta-finish", SIZE, SIZE, finish)
    for i, image in enumerate(colours):
        paint.picture(f"regatta-{i}", SIZE, SIZE, image)
