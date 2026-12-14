"""Write a skinned character with three glTF motor performances."""
from pathlib import Path
import argparse
import base64
import json
import math
import shutil
import struct

HERE = Path(__file__).resolve().parent
PORTER = HERE.parent / "porter"
DEFAULT = [(85,245,"wave"),(265,408,"point"),(434,755,"sit")]


def gestures(point=-1.60, dip=.62):
    # Head, upper arm and forearm. The elbow supplies most of the wave.
    wave = [(0, 0, 0, -.23), (12, -.04, -.23, -.42), (25, -.15, -1.30, -.92)]
    for i in range(25):
        flick = math.sin(i*math.pi/4)
        wave.append((41+3*i, -.16+.05*math.cos(i*math.pi/12), -2.20-.08*flick, -1.02-dip*flick))
    wave.extend([(129, -.06, -1.50, -1.13), (147, .04, -.19, -.44), (159, 0, 0, -.23)])
    point_at = [(0, 0, 0, -.23), (10, .1, -.18, -.4), (23, .04, -1.03, -.29),
                (36, -.04, point, -.025), (104, -.04, point, -.025),
                (116, -.03, -1.14, -.45), (136, 0, -.12, -.36), (142, 0, 0, -.23)]
    return {"wave": ([1,11,12], wave), "point": ([1,11,12], point_at),
            "sit": sit()}


def sit():
    # Storyboard in side elevation. Convert desired inclinations to
    # rotations relative to each parent at export, using flat boots.
    # Tick, torso, thigh, shin, shoulder, elbow, nod.
    poses = [
        # Match the bent-knee sprinter's idle posture and keep the
        # heels down as the weight shifts towards the toes.
        (0, .021, -.377, .326, 0, -.23, 0),
        (16, .068, -.409, .339, -.22, -.27, .16),
        (38, .29, -.71, .439, -.79, -.35, .18),
        (60, .50, -1.07, .472, -1.41, -.32, -.12),
        (80, .54, -1.33, .38, -1.47, -.27, -.19),
        (104, .31, -1.46, .18, -1.10, -.45, -.09),
        (127, .24, -1.49, .05, -.74, -.79, .01),
        # Settle over the boots with the forearms ahead of the knees.
        (153, .248, -1.49, .00, -.645, -.825, .04),
        (198, .248, -1.49, .00, -.645, -.825, -.17),
        # Ease back to the original seated hip angle. Keep the weight
        # forward over the boots by reaching both mittens out a little.
        (254, .170, -1.49, .00, -.997, -.53, -.08),
        (320, .170, -1.49, .00, -.997, -.53, -.08)]
    keys = [(t, head, *([thigh-pitch, shin-thigh, -shin, arm, elbow]*2))
            for t, pitch, thigh, shin, arm, elbow, head in poses]
    return [1,*range(3,13)], keys


def animate(out, clips):
    model = json.loads((PORTER / "mara.gltf").read_text())
    buffer, = model["buffers"]
    prefix, data = buffer["uri"].split(",", 1)
    raw = bytearray(base64.b64decode(data))
    views, acc = model["bufferViews"], model["accessors"]

    def add(values, kind):
        size = len(values)
        span = struct.pack(f"<{size}f", *values)
        assert not len(raw)%4
        views.append(dict(buffer=0, byteOffset=len(raw), byteLength=len(span)))
        raw.extend(span)
        entry = dict(bufferView=len(views)-1, componentType=5126, type=kind, count=size)
        if kind == "SCALAR":
            actual = struct.unpack(f"<{size}f", span)
            entry.update(min=[min(actual)], max=[max(actual)])
        else:
            assert not size%4
            entry["count"] //= 4
        acc.append(entry)
        return len(acc)-1

    model["animations"] = []
    for name, (nodes, keys) in clips.items():
        times, *tracks = zip(*keys, strict=True)
        clock = add([t/60 for t in times], "SCALAR")
        samplers, channels = [], []
        for i, (node, track) in enumerate(zip(nodes, tracks, strict=True)):
            xyzw = [x for a in track for x in (math.sin(a/2), 0, 0, math.cos(a/2))]
            samplers.append(dict(input=clock, output=add(xyzw, "VEC4"), interpolation="LINEAR"))
            channels.append(dict(sampler=i, target=dict(node=node, path="rotation")))
        model["animations"].append(dict(name=name, channels=channels, samplers=samplers))
    buffer.update(byteLength=len(raw), uri=prefix+","+base64.b64encode(raw).decode())
    (out/"mara.gltf").write_text(json.dumps(model, separators=(",",":"))+"\n")
    for p in PORTER.glob("mara*.png"):
        shutil.copyfile(p, out/p.name)
    base = (PORTER/"mara.recipe").read_text()
    recipe = base.replace("sunrise badge", "sunrise badge, waving, pointing and sitting on the platform")
    (out/"mara.recipe").write_text(recipe)


def build(out, cues=DEFAULT, x=0., z=0., top=.455, back=-.43, wall=None,
          seat=True, film=False, clips=None, height=.985):
    out.mkdir(exist_ok=True, parents=True)
    animate(out, clips or gestures())
    world = (PORTER/"game.world").read_text().split("90.view")[0]
    world = world.replace("# A free 70 kg walker. Only body 1 is fixed to the world.",
                          "# A free 70 kg walker with no links to the scenery.")
    world += "world.impacts rotating\n"
    # Signal remembers only motor requests. Keep them in the world so
    # stepping, seeking and rebuilding a snapshot take the same path.
    world += "value.seated 0\n"
    for j in (41, 51, 53, 54, 61, 63, 64):
        world += f"value.seat_{j}_angle 0\n"
    for j in (50, 52, 60, 62):
        for axis in "xyzw":
            world += f"value.seat_{j}_{axis} 0\n"
    fixed = (PORTER/"game.director").read_text().strip()+" world.impacts"
    for i in range(11):
        for axis, offset in (("x",x),("z",z)):
            k = f"value.p1_{axis}{i} "
            world = world.replace(k+"0\n", k+f"{offset:.6f}\n")
    world += f"12.position {x:.6f} {height:.6f} {z:.6f}\n"
    if seat:
        world += f"2.body static\n2.shape box 1.5 .08 .36\n2.position {x:.6f} {top-.04:.6f} {z+back:.6f}\n"
        fixed += " 2"
        if not film:
            world += "2.colour .55 .28 .16\n"
    if wall is not None:
        world += f"3.body static\n3.shape box .38 1.4 .10\n3.position {x+.33:.6f} 1.30 {z+wall+.05:.6f}\n"
        fixed += " 3"
    cameras = [(1.46,1.52,3.04, 0,1.02,0), (-.89,1.42,3.20, .03,1.02,0),
               (2.61,1.38,1.76, .05,1.,.04), (3.3,1.2,.85, 0,.96,-.08),
               (2.6,.88,2., 0,.76,-.22)]
    for i, (a,b,c,d,e,f) in enumerate(cameras if film else cameras[:1], 90):
        world += f"{i}.view 39\n{i}.position {x+a} {b} {z+c}\n{i}.target {x+d} {e} {z+f}\n"
    if film:
        from stage import dress
        world = world.replace("1.colour 0.45 0.705 0.7\n","")
        world += dress(out, (x,top,z+back), (x,height,z))+"\n"
    (out/"game.world").write_text(world+"world.complete\n")
    (out/"game.director").write_text(fixed+"\n")
    (out/"play.log").write_text("")
    shots = "move 0 257 90 91\ncut 257 92\nmove 420 738 93 94\n" if film else "cut 0 90\n"
    action = "".join(f"clip {a} {b} 1 10 {name}\n" for a,b,name in cues)
    (out/"show.timeline").write_text("timeline 1\n"+shots+action+"timeline.complete\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path, default=HERE)
    cli.add_argument("--film",action="store_true")
    args = cli.parse_args()
    if args.film and args.out.resolve()==HERE:
        cli.error("Supply a separate output directory for the film")
    build(args.out, film=args.film)
