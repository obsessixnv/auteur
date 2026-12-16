"""Native spans and protective floats for the winch cable."""
import math

HITCH = {2: (0,.186,-2.53), 3: (0,.022,-2.31)}
# Keep the truck, wheels and cab mounts at their existing IDs.
SECTIONS = [*range(20,30), *range(40,60)]
LINE = dict(sections=len(SECTIONS),first=60,radius=.069,park=-40)


def build(lines,vec):
    from workshop import Part

    # Foam chafe rollers with a reflective belt. Their centres support the
    # line on the concrete and sit partly submerged beyond the waterline.
    bands=("pad","hull","orange","stripe","lamp","stripe","orange","hull","pad")
    def ring(index):
        angle=math.pi*(index/len(bands)-.5)
        return LINE["radius"]*math.sin(angle),max(.002,LINE["radius"]*math.cos(angle))

    roller=Part()
    for i,material in enumerate(bands):
        low,r0=ring(i)
        high,r1=ring(i+1)
        roller.pipe((0,low,0),(0,high,0),r0,material,12,tip=r1)
    roller.export("roller","Buoyant deck roller with an orange shell and a reflective belt")
    rope=Part()
    rope.pipe((0,0,.001),(0,0,-1.001),.032,"rope",10)
    rope.pipe((0,0,-.052),(0,0,-.20),.034,"orange",10)
    for z in (-.05,-.2):
        rope.pipe((0,0,z),(0,0,z-.033),.035,"stripe",10)
    rope.export("towline","Braided rescue line with high visibility witness bands")
    # Noncolliding guides let the deployed line follow the ramp. The outer
    # spans attach directly to the moving sockets after each physics step.
    guides=[]
    for i in range(1,len(SECTIONS)):
        ident=LINE["first"]+i-1
        radius=.032 if i%2 else LINE["radius"]
        lines += [f"{ident}.body static",f"{ident}.collision off",f"{ident}.shape ball {radius}",
                  f"{ident}.position 0 {LINE['park']} 0"]
        if i%2:
            lines.append(f"{ident}.colour .66 .38 .08")
        else:
            lines += [f"{ident}.model models/roller.gltf",f"{ident}.emission 1 .61 .22 mask"]
        guides.append((ident,(0,0,0)))
    points=[(2,HITCH[2]),*guides,(3,HITCH[3])]
    for part,(start,a),(end,b) in zip(SECTIONS,points[:-1],points[1:],strict=True):
        lines += [f"{part}.mount {start}",f"{part}.position "+vec(a),
                  f"{part}.span {end} "+vec(b),f"{part}.model models/towline.gltf",
                  f"{part}.show hooked"]
