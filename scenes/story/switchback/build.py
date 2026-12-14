"""Rebuild Switchback from the surveyed routes. Python standard library only."""
from argparse import ArgumentParser
from math import cos, exp, sin, tau
from pathlib import Path
from random import Random
from struct import pack
import wave

from course import ROUTES, RADIUS, WIDTH, SPEED, SIDE
from paint import art, build as paint, DEPTH, SEED, WHITE, SCARLET, NAVY, GOLD


class Bridge:
    def __init__(self, path, stage, route):
        self.route = route
        self.stage = stage
        self.parts = 100
        boom, reach, aim = 4.9, 9.5, .47-.1*(stage-1)
        self.lines = [
            "# Switchback. Rebuild with build.py after editing course.py.",
            "world.gravity 0 -9.81 0",
            "world.contacts fresh",
            "",
            "# Red post capsule and travelling camera",
            "1.body dynamic", f"1.shape ball {RADIUS}", f"1.position 0 {RADIUS} 0",
            "1.model models/courier.gltf", "1.roughness 0.28",
            "2.view 56", f"2.position 0 {route.eye} {boom}", f"2.target 0 {aim:.2f} {boom-reach}",
            f"value.boom {boom}", f"value.reach {reach}", f"value.aim {aim:.2f}",
            f"value.gaps {len(route.gaps)}",
            f"value.stage {stage}", f"value.speed {SPEED}", f"value.side {SIDE}",
            "value.stamped 0", "value.delivered 0", "value.mail 0", "value.bells 0",
            "value.rung12 0", "value.rung13 0",
        ]
        for k in SOUNDS:
            self.lines.append(f"sound.{k} sounds/{k}.wav")
        self.track()
        self.lodge()
        self.valley()
        self.lines.append("world.complete")
        keys = [line.split()[0] for line in self.lines if line and not line.lstrip().startswith("#")]
        assert len(keys) == len(set(keys))
        (path/(route.name+".world")).write_text("\n".join(self.lines)+"\n")

    def box(self, at, size, colour=None, model=None, rotation=None, number=None):
        if number is None:
            number = self.parts
            self.parts += 1
        self.lines.extend(["", f"{number}.body static", f"{number}.position {art.numbers(at)}",
                           f"{number}.shape box {art.numbers(size)}"])
        if model:
            self.lines.append(f"{number}.model models/{model}.gltf")
        if colour:
            self.lines.append(f"{number}.colour {art.numbers(art.mul(art.rgb(colour), 1/255))}")
        if rotation:
            self.lines.append(f"{number}.rotation {art.numbers(rotation)}")

    def gate(self, d, ink):
        for side in (-1, 1):
            x = self.route.x(d) + side * (WIDTH/2 - .09)
            self.box((x, 1.15, -d), (.12, 2.35, .12), NAVY)
            self.box((x, .36, -d), (.24, .72, .24), ink)
            self.box((x, 2.41, -d), (.18, .18, .18), GOLD)
            self.box((x+side*.66, 1.84, -d), (1.32, .91, .1), ink)
            for sign in (-1, 1):
                self.box((x+side*.57, 1.84+sign*.15, -d+.07), (.6, .13, .065), WHITE,
                         rotation=(0, 0, sin(sign*side*.31), cos(.31)))

    def track(self):
        r = self.route
        self.lines.append("\n# Contact plates 10 stamp, 11 delivery, 12 and 13 optional bells")
        tile = 14
        for d in range(-4, r.goal+7, 2):
            if d in r.gaps:
                continue
            x = r.x(d)
            skin = "snow"
            if d in dict(r.bells):
                for lane in (-1, 0, 1):
                    bell = (d, lane) in r.bells
                    number = 12+r.bells.index((d, lane)) if bell else tile
                    self.box((x+lane*WIDTH/3, -DEPTH/2, -d), (WIDTH/3, DEPTH, 2),
                             model="bell" if bell else "lane", number=number)
                    if not bell:
                        tile += 1
            else:
                number = tile
                if d == r.post:
                    skin, number = "stamp", 10
                    self.gate(d, "0e61e2")
                elif d == r.goal:
                    skin, number = "finish", 11
                    self.gate(d, "059a66")
                else:
                    tile += 1
                    if d+2 in r.gaps:
                        skin = "launch"
                        self.lines.append(f"value.ramp{r.gaps.index(d+2)} {number}")
                self.box((x, -DEPTH/2, -d), (WIDTH, DEPTH, 2), model=skin, number=number)
            # A longitudinal steel beam ties the slabs to the timber trestles.
            if d-2 not in r.gaps and d > -4:
                dx = x - r.x(d-2)
                span = (dx*dx + 4)**.5
                direction = art.align((0, 0, 1), (-dx, 0, 2))
                self.box((x-dx/2, -.82, 1-d), (.72, .62, span+.2), "b44c29", rotation=direction)
            if d % 6 == 2 or d-2 in r.gaps or d+2 in r.gaps:
                self.box((x, -7, -d), (.76, 13, .76), "366a7c")
                self.box((x, -.76, -d), (WIDTH, .46, .74), NAVY)
                for side in (-1, 1):
                    self.box((x+side*.95, -2.13, -d), (.32, 3.25, .48), "bf602c",
                             rotation=(0, 0, -side*sin(.33), cos(.33)))
        assert tile < 100

    def lodge(self):
        r = self.route
        x, z = r.x(r.goal), -r.goal-7.9
        timber = ("be572f", "17404e", "b62329")[self.stage-1]
        self.lines.append("\n# Mail house on the far pier")
        self.box((x, -6.68, z), (8, 13.42, 5), NAVY)
        self.box((x, 1.6, z), (7.4, 3.2, 4), timber)
        self.box((x, 3.6, z), (4.15, 1.21, 4), WHITE)
        self.box((x, 4.45, z), (2, 1.05, 4), timber)
        for side in (-1, 1):
            for h, shade in ((3.87, NAVY), (4.11, SCARLET), (4.32, WHITE)):
                self.box((x+side*2.08, h, z), (4.78, .24, 5.2), shade,
                         rotation=(0, 0, -side*sin(.252), cos(.252)))
        for dx in (-2.85, -1.65, 1.65, 2.85):
            self.box((x+dx, 1.68, z+2), (.93, 1.68, .14), NAVY)
            for h in (1.39, 2.08):
                self.box((x+dx, h, z+2.09), (.76, .58, .08), GOLD)
            self.box((x+dx, .84, z+2.14), (1.09, .12, .26), WHITE)
        self.box((x, 1.14, z+2), (1.63, 2.34, .27), NAVY)
        self.box((x, 1.36, z+2.18), (1.27, .16, .2), GOLD)
        self.box((x, 3.55, z+2.14), (1.7, 1.28, .12), SCARLET)
        for a, b in ((.26, .88), (.88, .26)):
            self.box((x, 3.55, z+2.26+a*.02), (a, b, .08), WHITE)
        self.box((x+1.32, 5.25, z-.78), (.56, 2.25, .57), timber)
        self.box((x+1.32, 6.42, z-.78), (.82, .18, .84), NAVY)

    def balloon(self, x, y, z):
        self.box((x, y, z), (1.9, 2.4, 1.9), model="aerostat")
        self.box((x, y-1.95, z), (.6, .4, .52), "a94c2b")
        for side in (-1, 1):
            self.box((x+side*.24, y-1.56, z), (.052, .57, .052), NAVY)

    def valley(self):
        self.lines.append("\n# Lake, two distant ridges and the nearby shore")
        r = self.route
        rng = Random(SEED+self.stage)
        water = ("3ca9b9", "1785a1", "91d5e0")[self.stage-1]
        self.box((0, -13.1, -30), (240, 1, 220), water)
        for k in (0, 1):
            for j in (-1, 0, 1):
                self.box((96*j, -self.stage, -116+20*k), (95, 31, 12), model="ridge"+str(k))
        for side in (-1, 1):
            step = (6, 12, 9)[self.stage-1]
            for d in range(0, r.goal+24, step):
                x = side*rng.uniform(11, 14)
                y = rng.uniform(-5.3, -2) if self.stage != 2 else rng.uniform(-10, -5)
                z = -d + rng.uniform(-1, 1)
                self.box((x, y, z), (6.7, 1, 6.7), model="butte" if self.stage == 1 else "berg")
                for dx, dz in ((-.7, 1.2), (1.1, 0), (-1, -1.4)):
                    kind = rng.choice(("pine", "pine", "larch")) if self.stage == 1 else "ice"
                    if self.stage == 2 and dx < 0:
                        continue
                    self.box((x+dx, y, z+dz), (.36, 8, .36), model=kind, rotation=art.turn(d*.5+dx))
            for d in range(0, r.goal+20, 6):
                x = side*(19+rng.uniform(-1, 3))
                y = rng.uniform(-4, 1.5) if self.stage == 1 else rng.uniform(-2, 4)
                self.box((x, y, -d), (6.7, 1, 6.7), model="berg")
        if self.stage == 2:
            for d in (14, 33, 54):
                for x in (-11, 11):
                    self.box((x, -3.2, -d), (.57, 19.8, .58), NAVY)
                    self.box((x, 6.65, -d), (1.96, .21, 1.1), SCARLET)
                self.box((0, 6.53, -d), (42, .082, .082), NAVY)
                for x in (-7.8, 7.8):
                    self.box((x, 5.61, -d), (.095, 1.82, .095), NAVY)
                    self.box((x, 3.87, -d), (2.15, 1.75, 1.35), SCARLET)
                    self.box((x, 4.12, -d), (2.18, .9, 1.39), NAVY)
                    self.box((x, 3.61, -d), (2.2, .11, 1.4), GOLD)
                    for dx in (-.96, -.34, .34, .96):
                        self.box((x+dx, 4.12, -d), (.096, .9, 1.41), WHITE)
        elif self.stage == 3:
            for x, y, z in ((-6, 4, -16), (12, 7, -29), (6, 5, -42), (-9, 4.5, -57), (11, 6, -70)):
                self.balloon(x, y, z)


SOUNDS = {
    "bell": (1175, 1760), "stamp": (523, 784, 1047), "hop": (330, 659),
    "miss": (330, 294, 247, 147), "finish": (523, 659, 784, 1047, 1568, 2093),
}


def sounds(root):
    """Tuned bronze played on the bridge. Decay a little faster for takeoff."""
    root.mkdir(exist_ok=True)
    hz = 16000
    for name, notes in SOUNDS.items():
        spacing = .045 if name == "hop" else .113
        ring = .19 if name == "hop" else .74
        samples = [0.] * int((len(notes)*spacing+ring)*hz)
        for k, note in enumerate(notes):
            for j in range(int(ring*hz)):
                phase = tau*note*j/hz
                gain = min(1., j/48)*exp(-6*j/(ring*hz))
                samples[int(k*spacing*hz)+j] += gain*(sin(phase)+.19*sin(phase*2.08))
        with wave.open(str(root/(name+".wav")), "wb") as out:
            out.setparams((1, 2, hz, 0, "NONE", ""))
            out.writeframes(b"".join(pack("<h", round(s*11000)) for s in samples))


def build(path):
    path.mkdir(exist_ok=True, parents=True)
    paint(path)
    sounds(path/"sounds")
    for stage, route in enumerate(ROUTES, 1):
        Bridge(path, stage, route)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    build(parser.parse_args().out)
