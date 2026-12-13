"""Rebuild First Lift using python3 -B scenes/body/post/build.py."""
from math import cos, hypot, atan2
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'helm'))
sys.path.insert(0, str(HERE.parents[1] / 'look'))
from field import controls, pilot
from stylised import build as art
from music import record
from valley import landscape

MODELS = HERE / 'models'
MODELS.mkdir(exist_ok=True)
art.MODELS = MODELS
NAVY, TEAL, CREAM, GOLD, RED = '102c41', '1d5865', 'fff3c9', 'ffbd46', 'e93224'


def cue(verb):
    for line in (HERE/'intro.timeline').read_text().splitlines():
        if line.startswith(verb+' '):
            return tuple(map(float, line.split()[4:]))
    raise ValueError(f'No {verb} in First Lift')


def centre(name):
    bounds = json.loads((MODELS/f'{name}.gltf').read_text())['accessors'][0]
    return art.lerp(bounds['min'], bounds['max'], .5)


class Set:
    """One fitted collider per model. Positions are in metres."""
    def __init__(self):
        self.lines = []
        self.next = 100

    def body(self, at, shape, angle):
        i = self.next
        self.next += 1
        self.lines += [f'{i}.body static', f'{i}.shape {shape}', f'{i}.position {art.numbers(at)}']
        if angle:
            self.lines.append(f'{i}.rotation {art.numbers(art.turn(angle))}')
        return i

    def model(self, name, origin=(0, 0, 0), angle=0):
        at = art.add(origin, art.yaw(angle, centre(name)))
        i = self.body(at, 'fit', angle)
        self.lines.append(f'{i}.model models/{name}.gltf')

    def box(self, at, size, ink, angle=0):
        i = self.body(at, 'box '+art.numbers(size), angle)
        self.lines.append(f'{i}.colour {art.numbers(art.mul(art.rgb(ink), 1/255))}')


def deck():
    # The paint and seams are in the deck itself. A boot can cross
    # every line without climbing an extra piece of geometry.
    mx, mz = cue('walk_to')
    planks = ['397885', '356c79', '427e87', '44777a', '3b747d', '48818b']
    def colour(x, z):
        if abs(z) > 2.92 or abs(x) > 2.92:
            return NAVY
        if z > 2.64:
            return GOLD if int((x+3+z)*6) % 2 else NAVY
        d = hypot(x-mx, z-mz)
        if .486 < d < .52 or .55 < d < .565:
            return GOLD
        if .395 < d < .466 and int(atan2(z-mz, x-mx)*8) % 4:
            return CREAM
        if d < .078 + .026*cos(8*atan2(z-mz, x-mx)):
            return GOLD if d < .035 else CREAM
        if .58 < d and -.91 < z < mz and abs(x-mx*z/mz) < .024 and z % .26 < .145:
            return CREAM
        if 1.99 < abs(x) < 2.03 or 2.08 < abs(x) < 2.095:
            return GOLD
        board = int((z+3)*4)
        along = (z+3)*4 % 1
        if along < .041 or abs(x - board%5 + 2.25) < .005:
            return '153745'
        if along < .072:
            return '61959e'
        if min(abs(abs(x)-2.36), abs(abs(x)-1.17)) < .018 and abs(along-.52) < .08:
            return NAVY
        return planks[board % len(planks)]

    n = 768
    def row(j):
        z = 6*(j+.5)/n-3
        return b''.join(bytes.fromhex(colour(6*(i+.5)/n-3, z)) for i in range(n))
    art.png('deck', n, n, (row(j) for j in range(n)))
    mesh = art.Mesh('deck')
    top = [(-3,.09,-3), (-3,.09,3), (3,.09,3), (3,.09,-3)]
    bottom = [(x,-y,z) for x,y,z in top]
    mesh.face(top, uv=[(0,0),(0,1),(1,1),(1,0)])
    ink = [(0,0),(.01,0),(.01,.01),(0,.01)]
    mesh.face(bottom[::-1], uv=ink)
    for i in range(4):
        mesh.face([top[i-1], bottom[i-1], bottom[i], top[i]], uv=ink)
    mesh.export('deck', 'Teal timber staging with painted edelweiss and gold waiting line')


def carriage(stage):
    # Reuse the enamel coach and hand-painted glass of the First Lift
    # look study, with a simpler stationary suspension above the stop.
    at, yaw = cue('look_at'), .34
    art.shell(at, yaw)
    art.livery()
    stage.model('car', at, yaw)

    def box(x, y, z, w, h, d, ink):
        stage.box(art.add(at, art.yaw(yaw, (x,y,z))), (w,h,d), ink, yaw)
    box(0, -1.30, 0, 2.62,.14,1.66, NAVY)
    for side in (-1, 1):
        box(0, -1.43, side*.64, 2.81,.12,.14, TEAL)
    box(0, 1.38, 0, 1.91,.12,.86, NAVY)
    box(0, 1.52, 0, 1.43,.16,.55, GOLD)
    for side in (-1, 1):
        box(side*.23, 2.02, 0, .135,.84,.21, NAVY)
        box(side*.23, 2.02, -.115, .052,.73,.02, GOLD)
    box(0, 2.51, 0, 1.7,.14,.53, NAVY)
    # The upper and lower lines terminate at the two headstocks.
    half = 14
    box(0, 2.612, 0, half*2,.064,.064, NAVY)
    box(0, 3.069, 0, half*2,.038,.038, NAVY)
    art.disc('sheave', .17, .11, [(.24,GOLD),(.59,RED),(.79,CREAM),(1,NAVY)])
    for x in (-.60, -.20, .20, .60):
        box(x, 2.798, .095, .11,.436,.08, TEAL)
        stage.model('sheave', art.add(at, art.yaw(yaw, (x,2.814,0))), yaw)

    for side in (-1, 1):
        x = side*(half+.475)
        height = at[1]+2.42+12
        box(x, 2.42-height/2, 0, .34,height,.41, NAVY)
        box(x, 2.48, 0, 1.33,.12,.58, RED)
        box(x, 2.90, 0, .95,.72,.34, TEAL)
        box(x, 3.34, 0, 1.33,.16,.66, GOLD)
        box(x, 3.455, 0, 1.42,.07,.74, CREAM)
        for z in (-.225, .225):
            stage.model('sheave', art.add(at, art.yaw(yaw,(x,2.90,z))), yaw)
        for y in range(-6, 3):
            box(x, y, -.245, .44,.075,.08, RED)


def railing(stage):
    # The deck rests on a shallow sill and four piers down to the valley.
    stage.box((0,-.224,0), (5.96,.088,5.96), GOLD)
    stage.box((0,-.424,0), (5.86,.312,5.86), NAVY)
    for x in (-2.46, 2.46):
        for z in (-2.46, 2.46):
            stage.box((x,-6.29,z), (.48,11.42,.48), TEAL)
    for x in (-2.82,-1.41,0,1.41,2.82):
        stage.box((x,.45,2.84), (.09,.90,.09), TEAL)
        stage.box((x,.928,2.84), (.12,.056,.12), GOLD)
    for y, h, ink in [(.42,.046,NAVY), (.84,.065,RED)]:
        stage.box((0,y,2.76), (5.76,h,.07), ink)
    stage.box((-2.84,.85,-.079), (.078,.085,5.582), RED)
    for z in (-2.82,-1.41,0,1.41):
        stage.box((-2.84,.40375,z), (.09,.8075,.09), TEAL)


def build():
    record()
    deck()
    stage = Set()
    carriage(stage)
    railing(stage)
    landscape(stage)
    art.palette()
    lines = ["# First Lift", "world.gravity 0 -9.81 0", "world.substeps 48", "world.contacts fresh",
             "sound.air air.wav", "sound.bell bell.wav", "1.body static", "1.shape box 6 0.18 6",
             "1.position 0 -0.09 0", "1.model models/deck.gltf", *pilot(1, 0, 0, 0)]
    for name, value in controls().items():
        lines.append(f"value.{name} {value}")
    lines.append("value.neck 0")
    fixed = " ".join(line.split(".")[0] for line in lines if ".body " in line or ".joint " in line)
    (HERE/"game.director").write_text("# A1 walker, free on the platform.\n80.fixed world.gravity world.substeps world.contacts "+fixed+"\n")
    lines += [*stage.lines, (HERE/'shots.txt').read_text().rstrip(), "world.complete"]
    (HERE/"game.world").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    build()
