"""Fly a fleet over a painted Alpine lake. Units are miniature metres."""
from argparse import ArgumentParser
from math import cos, sin, tan, radians, atan2, tau, hypot
from pathlib import Path
from random import Random

SEED = 57342
FLEET = 156
SECONDS = 10
STEPS = 20
ANGLE = atan2(4,45)
FOCAL = 540/tan(radians(20))


def vec(row):
    return " ".join(f"{n:.8g}" for n in row)


def slots(count):
    """Choose unobscured envelopes with a deliberate empty space around the sun."""
    rng = Random(SEED)
    foreground = [(-306,34,11.8),(460,127,16.3),(-640,-244,21.8),
                  (180,280,24.3),(-106,-312,25.),(698,-128,26.)]
    sky = []
    volumes = []
    for index in range(count):
        for attempt in range(12000):
            if index<len(foreground):
                x,y,z = foreground[index]
            else:
                z = rng.uniform(31,56) if index<37 else rng.uniform(55,85)
                x,y = rng.uniform(-875,875),rng.uniform(-459,435)
            radius = FOCAL/z
            if (abs(x)+3.62*radius>920 or y+2.7*radius>514 or -y+3.06*radius>515
                    or hypot(x-501,y+389)<90+radius
                    or hypot(x+681,y-152)<96+radius):
                continue
            dy = -y*float(z)/FOCAL
            origin = (x*z/FOCAL,15 + cos(ANGLE)*dy-sin(ANGLE)*z-.56,
                      -cos(ANGLE)*z-sin(ANGLE)*dy)
            # The fitted collider can rotate in yaw. Allow for the greatest
            # possible relative drift during ten seconds as well.
            if any(abs(origin[1]-b)<3.32 and hypot(origin[0]-a,origin[2]-c)<3.26
                   for a,b,c in volumes):
                continue
            # The near envelope moves faster across the frame on the camera
            # rail. Reserve space for its full lateral travel.
            for u,v,r in sky:
                dx = max(0,abs(x-u)-1.22*abs(radius-r))
                dy = max(0,abs(y-v)-.48*abs(radius-r))
                if hypot(dx,.95*dy)<1.07*(radius+r)+5:
                    break
            else:
                sky.append((x,y,radius))
                volumes.append(origin)
                yield origin
                break
        else:
            raise ValueError(f"could not fit balloon {index}")


def route():
    poses = []
    keys = ["timeline 1"]
    width = SECONDS*60//STEPS
    for i in range(STEPS):
        rng = Random(SEED+400+i)
        angle = tau*(i+rng.uniform(-.17,.17))/STEPS
        x,y,z = 1.07*sin(angle),15+.19*sin(2*angle),1.01*cos(angle)
        fov = 40+rng.uniform(-.36,.34)+.69*cos(angle)
        key = 31001+i
        poses.extend([f"{key}.view {fov:.7f}",f"{key}.position {vec((x,y,z))}",
                      f"{key}.target {vec((x,y-4,z-45))}"])
        keys.append(f"move {i*width} {(i+1)*width} {key} {31001+(i+1)%STEPS}")
    return poses,keys+["timeline.complete"]


def stage(folder):
    import alps
    columns = ["world.gravity 0 0 0"]
    rng = Random(SEED+1)
    for i,origin in enumerate(slots(FLEET)):
        # Keep even the slowest buoyant body clear of the angular
        # sleep threshold. Keep real position changes on every tick.
        spin = (-1 if i%2 else 1)*rng.uniform(.181,.273)
        drift = rng.uniform(-.012,.013),rng.uniform(.016,.052),rng.uniform(-.013,.018)
        key = str(1+i)+"."
        columns.extend([key+"body dynamic",key+"shape fit",
                        key+f"model models/regatta-{i%5}.gltf",
                        key+"position "+vec(origin),key+"velocity "+vec(drift),
                        key+f"angular_velocity 0 {spin:.9f} 0"])
    cameras,keys = route()
    mountains = alps.build(folder/"models")
    for name,bodies in (("sky",[]),("fleet",columns[1:])):
        (folder/f"{name}.world").write_text("\n".join(
            [columns[0],*bodies,*mountains,*cameras,"world.complete",""]))
    (folder/"tour.timeline").write_text("\n".join(keys)+"\n")


def build(folder):
    import balloon
    folder.mkdir(parents=True,exist_ok=False)
    models = folder/"models"
    balloon.build(models)
    for n in range(5):
        path = models/f"regatta-{n}.recipe"
        path.write_text(path.read_text()+"lod 6000 88\n")
    stage(folder)

    # Build the same world with its alternative meshes removed at import.
    near = folder/"near"
    near.mkdir()
    for item in models.glob("regatta*"):
        dst = near/item.name
        if item.suffix==".recipe":
            dst.write_text(item.read_text().removesuffix("lod 6000 88\n"))
        else:
            dst.write_bytes(item.read_bytes())
    fleet = (folder/"fleet.world").read_text()
    (folder/"full.world").write_text(fleet.replace("models/regatta-", "near/regatta-"))


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    build(cli.parse_args().out)
