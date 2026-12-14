"""Rebuild dispatch.world and the wheel and cues used by the porters."""
from math import exp, hypot, pi, sin, tau
from random import Random
from pathlib import Path
import struct
import sys
import wave

HERE = Path(__file__).resolve().parent
SET = HERE.parent
sys.path.insert(0, str(SET))
import workshop as bench
from coats import maps

# Keep the crossing's own geometry and textures read-only.
bench.MODELS = bench.paint.MODELS = bench.forms.MODELS = HERE / "props"
bench.MODELS.mkdir(exist_ok=True)
RADIUS = .78


def emmental():
    # Air bubbles in a cut section of the cheese, with a red wax rind.
    holes = [(-.22, -.26, .081), (-.065, -.3, .035), (.079, -.238, .074),
             (.278, -.205, .043), (-.31, -.056, .038), (-.112, -.079, .091),
             (.188, -.03, .061), (.334, .01, .042), (.04, .109, .049),
             (-.258, .146, .077), (-.113, .231, .033), (.216, .214, .102),
             (.019, .349, .042)]

    def cut(u, v):
        x, y = u-.5, v-.5
        r = hypot(x, y)
        rind = r > .401
        grain = bench.N(u, v, 90, 90)*.14 + bench.N(u, v, 6, 6)*.22
        if rind:
            base = (252, 145, 44) if .422 < r < .433 else (190, 37, 12)
            return bench.mul(base, 1+grain), grain*.1, 91+24*grain, 0
        dent = max(0, max(1-hypot((x-a)*.96, y-b)/s for a,b,s in holes))
        color = bench.mix((255, 207, 53), (132, 59, 2), min(1, dent*3)**.5)
        return bench.mul(color, 1+grain), grain*.06-.96*dent, 152+dent*50, 0

    maps("emmental", 192, 192, cut, 3.2)
    profile = [(0, -.31), (.70, -.31), (.76, -.29), (RADIUS, -.23),
               (.779, .23), (.76, .29), (.70, .31), (0, .31)]
    bench.turned("emmental", "emmental", profile, 48, True)


def wav(name, rate, pcm):
    with wave.open(str(bench.MODELS / (name+".wav")), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "NONE"))
        out.writeframes(pcm)


def breeze():
    # Wind between two ridges. A pair of short whistled calls replies.
    rate = 16000
    rng = Random(bench.SEED)
    air, gust = 0., 0.
    pcm = bytearray()
    for i in range(6*rate):
        t = i/rate
        air = air*.954 + .046*rng.uniform(-1., 1.)
        gust = gust*.989 + .011*air
        s = (.64*gust + .16*air)*(.75-.22*sin(tau*t/3))
        for start, pitch in [(1.15, 1830), (1.36, 2095), (4.38, 1630), (4.57, 1780)]:
            u = t-start
            if 0 < u < .118:
                s += .023*sin(tau*u*(pitch + 3140*u))*sin(pi*u/.118)**2
        fade = min(1., t*5, (6-t)*5)
        pcm.extend(struct.pack("<h", round(31000*s*fade)))
    wav("breeze", rate, pcm)


def sound(name, duration, notes):
    # Each note is (start, frequency, level, decay). The inharmonic
    # partials distinguish the bell from the dry tick of the latch.
    rate = 24000
    pcm = bytearray()
    for i in range(round(duration*rate)):
        t = i/rate
        sample = 0.
        for start, freq, level, decay in notes:
            s = t-start
            if s >= 0:
                sample += level * sin(s*tau*freq) * exp(-decay*s) * min(1, 640*s)
        pcm.extend(struct.pack("<h", round(31000*sample*min(1, 100*(duration-t)))))
    wav(name, rate, pcm)


def carriage_parts():
    source, values = {}, {}
    for line in (SET / "show.world").read_text().splitlines():
        if line.startswith("value."):
            key, text = line.split()
            values[key] = text
        elif line and line[0].isdigit():
            key, text = line.split(" ", 1)
            owner, field = key.split(".")
            source.setdefault(int(owner), {})[field] = text
    return source, values


def stage():
    source, values = carriage_parts()
    lines = ["# Last train to the pasture. Rebuild with dispatch/stage.py.",
             "world.gravity 0 -9.81 0"]
    used = set()

    def place(i, model, pos=None, angle=None):
        assert i not in used
        used.add(i)
        part = dict(source[model])
        if part["model"].startswith("models/spur-"):
            # The bounding boxes of these scenery meshes extend into
            # the cart track. Keep their colliders down in the valley.
            width, _, depth = part["shape"].split()[1:]
            part["shape"] = f"box {width} 1 {depth}"
        if pos is not None:
            part["position"] = bench.vec(pos)
        if angle is not None:
            part.pop("rotation", None)
            if angle:
                part["rotation"] = bench.vec(bench.turn_z(angle))
        lines.extend(["", *[f"{i}.{key} {value}" for key, value in part.items()]])

    # Only the near face and roofs of 07 are seen from this platform.
    # Preserve the wheel IDs and the pitch of the original bridge.
    for i, part in source.items():
        if "body" not in part:
            continue
        x, _, z = map(float, part["position"].split())
        if i <= 552:
            if z >= 0 and not part["model"].startswith(("models/brass-round-",
                                                          "models/rail-round-")):
                place(i, i)
        elif i < 1451:
            if abs(x) < 12 and z >= 0 and not part["model"].endswith("-86.gltf"):
                place(i, i)
        elif i <= 1460 or abs(x) < 15:
            place(i, i)

    # Central luggage hoist. The long cables sit behind the moving rack.
    z = 4.8
    for side in (-1, 1):
        place(2000+side, 1333, (side*.48, 5.84, z-1.11), 0)
        place(2003+side, 1333, (side*.48, 1.26, z-1.11), 0)
    place(2011, 553, (0, -.746, z+.824), 0)
    place(2012, 556, (0, -.883, z+.824), 0)
    place(2013, 558, (0, -.994, z+.824), 0)
    for i in range(-4, 5):
        place(2020+i, 1333, (2*i, -3.72, z+.796), 0)
        place(2040+i, 867, (2*i+.6, -1.60, z+.796), -.8)

    # A single surface under the wheel avoids a joint in the middle.
    y = 3.45
    place(2100, 490, (0, y, z), 0)
    for i, s in enumerate((-1, 1)):
        place(2101+i, 4, (s*1.28, y, z+.382), 0)
        place(2103+i, 5, (s*1.28, y+.061, z+.386), 0)
        place(2105+i, 52, (s*2.88, y, z+.425), 0)
    place(2107, 81, (0, y-.16, z+.51), 0)

    # Freight cart. Its floor and two ends catch the rolling wheel.
    place(2200, 1, (0, 0, z), 0)
    place(2201, 173, (0, .075, z+1.106), 0)
    place(2202, 5, (0, .44, z+1.106), 0)
    for i, s in enumerate((-1, 1)):
        place(2203+i, 52, (s*1.24, .58, z), pi/2)
        place(2205+i, 52, (s*1.24, .58, z+1.01), pi/2)
        place(2207+i, 52, (s*1.24, .58, z-1.01), pi/2)
        place(2209+i, 22, (s*1.24, .91, z+1.15), 0)
        place(2211+i, 545, (s*.79, -.396, z+.824), 0)
        place(2213+i, 493, (s*1.24, .93, z), 0)
    place(2215, 9, (0, .855, z-1.10), 0)

    lines.extend(["", "2300.body dynamic", f"2300.shape ball {RADIUS}",
                  f"2300.position 0 {y+RADIUS+.09} {z}",
                  "2300.model dispatch/props/emmental.gltf",
                  "", "value.route 0", "value.call 0", "value.elapsed 0", "value.seated 0",
                  "value.cart_limit 5.25", "value.cart_speed 3.5",
                  "value.rail_grade " + values["value.grade"], "value.rail_stop 4.1",
                  "value.rail_time 525", "value.rolling_radius " + values["value.tyre"],
                  "", "sound.bell dispatch/props/bell.wav",
                  "sound.breeze dispatch/props/breeze.wav",
                  "sound.latch dispatch/props/latch.wav",
                  "sound.chord dispatch/props/chord.wav",
                  "", "9000.view 40", "9000.position 0 2 17",
                  f"9000.target 0 1.65 {z}", "world.complete"])
    (SET / "dispatch.world").write_text("\n".join(lines)+"\n")
    print(f"Set with {len(used)} static parts and a free wheel")


if __name__ == "__main__":
    emmental()
    breeze()
    sound("bell", .86, [(0, 785, .38, 5), (0, 1593, .21, 7), (0, 3271, .14, 14),
                         (.145, 785, .20, 6), (.145, 3271, .06, 18)])
    sound("latch", .30, [(0, 136, .45, 28), (0, 1019, .29, 47),
                          (.09, 245, .39, 27), (.09, 495, .23, 19)])
    sound("chord", 1.15, [(i*.105, f*h, .27/h, 5*h) for i, f in
                          enumerate((392, 494, 587, 784)) for h in (1, 2, 3)])
    stage()
