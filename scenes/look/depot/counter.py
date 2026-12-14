"""Light each recovered object at its own physical size."""
import csv
from math import cos, sin, tan, radians
from pathlib import Path
from random import Random

from solids import vec, turn_z


def camera(row,seed,vary=False):
    """Frame the object, including both ends of a lateral camera move."""
    rng = Random(seed)
    w,h,d = (float(row[k]) for k in ("width","height","depth"))
    small = row["slug"] in ("clock","snowshoe","rope")
    tilt = radians(rng.uniform(9,15) if small else rng.uniform(17,26))
    if row["slug"] in ("espresso","turntable","punch","goggles","binoculars"):
        tilt = radians(rng.uniform(28,36))
    yaw = radians(rng.uniform(14,32))
    left = yaw-radians(rng.uniform(15,24))
    right = yaw+radians(rng.uniform(2,8))
    if row["slug"]=="ski":
        yaw, left, right, tilt = map(radians,(10,-4,18,24))
        if vary:
            left,right,tilt = map(radians,(rng.uniform(-7,-3),rng.uniform(15,19),
                                          rng.uniform(22,25)))
    fov = rng.randint(27,34)
    diagonal = max(abs(sin(yaw))*w+cos(yaw)*d,d)
    vertical = h*cos(tilt) + diagonal*sin(tilt)*.75
    horizontal = max(w,w*cos(yaw)+d*sin(yaw))
    extent = max(vertical,horizontal*.57)
    distance = extent/(2*tan(radians(fov/2))*.79) + .21*diagonal
    def eye(a,t,m):
        r = distance*m
        return (r*sin(a)*cos(t),.51*h+r*sin(t),r*cos(a)*cos(t))
    ends = [eye(left,tilt+.046,1.04),eye(right,tilt-.04,1.015)]
    if seed%2:
        ends.reverse()
    return fov,(0,.51*h,0),ends


def stage(root, ticks, empty=False, samples=False):
    with (root/"manifest.tsv").open() as stream:
        props = [row for row in csv.DictReader(stream,delimiter="\t") if row["family"]!="sample"]
    if len(props)!=30 or ticks<=0:
        raise ValueError("the counter needs 30 pieces and a positive time per object")
    out = ["# The lost property counter at Sonnenpass.", "world.gravity 0 -9.81 0"]
    cue = ["timeline 1"]
    shots = ["tick\tseed\tname\tview\tend_view"]
    counter = 0

    def body(local, size=None, colour=None, model=None, rough=.54):
        nonlocal counter
        counter += 1
        key = str(counter)+"."
        out.extend([key+"body static", key+"position "+position(local)])
        if model:
            out.extend([key+"model models/"+model+".gltf",key+"shape fit"])
        else:
            out.extend([key+"shape box "+vec(size),key+"roughness "+str(rough)])
        if colour:
            out.append(key+"colour "+vec([x/255 for x in bytes.fromhex(colour)]))

    for i,rec in enumerate(props):
        name = rec["slug"]
        seed = 55931+i
        ox, oz = 6*(i%6-2.5), 6*(i//6-2)
        def position(p):
            x,y,z = p
            return vec((ox+x,y,oz+z))
        out.append(f"\n# {i+1:02d} {name} · {rec['description']}")
        across = name=="ski"
        if across:
            rec["width"],rec["height"] = rec["height"],rec["width"]
        w,h,d = (float(rec[k]) for k in ("width","height","depth"))
        if not empty:
            body((0,h/2,0),model=name)
            if across:
                out.append(str(counter)+".rotation "+vec(turn_z(radians(-90))))
        # One varnished shelf per bay. Brass fillet and deep blue lower rail.
        body((0,-.02,0),model="sample-wood")
        if across:
            for x in (-.72,.72):
                body((x,-.02,0),model="sample-wood")
                body((x,-.042,0),(.715,.009,.475),"bc8846",rough=.26)
                body((x,-.067,0),(.71,.044,.47),"15303a")
        body((0,-.042,0),(.715,.009,.475),"bc8846",rough=.26)
        body((0,-.067,0),(.71,.044,.47),"15303a")
        body((0,-.123,0),(5.97,.07,5.97),"cdb492")
        span = max(w,h,d)
        back = -.5*d-.54*span
        wall = "335968" if rec["family"]!="switchroom" else "663e31"
        body((0,1.4,back-.045),(5.97,3.8,.075),wall)
        # Enamel wainscot below warm cream panels. Scale the moulding to
        # the size of each display while keeping the shelf dimensions fixed.
        rim = .59*h+.115*span
        body((0,rim+1.6,back),(5.96,3.2,.012),"e2c89d")
        body((0,rim,back+.015*span),(5.96,.057*span,.037*span),"291e1a")
        body((0,rim+.008*span,back+.036*span),(5.96,.014*span,.012*span),"d69745",rough=.24)
        body((0,rim-.08*span,back+.006*span),(5.96,.009*span,.014*span),"b88750")
        for j in range(-4,5):
            x = (j+.5)*.51*span
            if abs(x)<2.95:
                body((x,(rim-.094)/2,back+.016*span),
                     (.024*span,rim+.075,.021*span),"191f27")
                body((x+.005*span,(rim-.094)/2,back+.028*span),
                     (.011*span,rim+.074,.009*span),wall)
        for k in range(ticks if samples else 1):
            frame = i*ticks+k
            number = 8001+2*i if not samples else 10001+frame
            which = seed if not samples else 60401+frame
            fov,aim,ends = camera(rec,which,samples)
            for j,eye in enumerate(ends[:1 if samples else 2]):
                key = str(number+j)+"."
                out.extend([key+"view "+str(fov),key+"position "+position(eye),
                            key+"target "+position(aim)])
            if samples:
                cue.append(f"cut {frame} {number}")
            else:
                cue.append(f"move {frame} {frame+ticks} {number} {number+1}")
            shots.append(f"{frame}\t{which}\t{name}\t{number}\t{number+j}")
    scene = "test" if samples else "show"
    prefix = "test-" if samples else ""
    (root/((prefix+"empty" if empty else scene)+".world")).write_text(
        "\n".join(out+["world.complete",""]))
    (root/(scene+".timeline")).write_text("\n".join(cue+["timeline.complete",""]))
    (root/(prefix+"shots.tsv")).write_text("\n".join(shots)+"\n")
    return ticks*len(props)


if __name__=="__main__":
    from argparse import ArgumentParser
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--ticks",type=int,default=60,help="duration per shot")
    cli.add_argument("--samples",action="store_true",help="use separate seeded views instead of moves")
    args = cli.parse_args()
    for empty in (False,True):
        stage(args.folder,args.ticks,empty,args.samples)
