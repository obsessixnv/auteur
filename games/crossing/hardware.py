"""The fixed cable, small wheel carriage and passing trestles."""
from cabin import Cabin, save


def trolley():
    p=Cabin()
    p.box("rail",(0,.06,0),(1.86,.28,.54),.065)
    p.box("brass",(0,.075,.265),(1.72,.168,.053),.02)
    p.box("black",(0,.075,.293),(1.62,.128,.024))
    p.box("rail",(0,.246,.263),(.938,.303,.172),.046)
    for i in (-1,0,1):
        p.disc("brass",(i*.27,.26,.346),.116,.044,"z",16)
        p.disc("black",(i*.27,.26,.368),.095,.015,"z",16)
    p.disc("rail",(0,-.045,.33),.17,.23,"z")
    p.disc("brass",(0,-.045,.456),.092,.062,"z")
    p.disc("black",(0,-.045,.488),.044,.018,"z")
    for side in (-1,1):
        p.box("rail",(.925*side,.307,-.084),(.094,.369,.181),.015)
        for x in (.45,.76):
            p.disc("black",(x*side,.363,0),.167,.25,"z")
            p.disc("rail",(x*side,.363,.16),.14,.097,"z")
            p.disc("brass",(x*side,.363,.221),.072,.048,"z")
        p.box("red",(.608*side,.226,.21),(.65,.132,.146),.025)
    return p


def trestle():
    p=Cabin()
    for side in (-1,1):
        p.rod("rail",(side*.39,3.54,0),(side*1.14,-7,0),.135,8)
        p.rod("rail",(side*.53,1.63,0),(side*1.43,3.38,0),.092,8)
        p.box("gold",(side*1.4,3.43,0),(.28,.225,.6),.027)
        p.disc("red",(side*1.4,3.63,0),.105,.205)
    for i in range(6):
        x=.39+.115*i
        y=3.45-1.6*i
        p.box("rail",(0,y,0),(x*2,.136,.17))
        for side in (-1,1):
            p.rod("rail",(side*x,y,0),(-side*(x+.11),y-1.6,0),.055,7)
    p.box("rail",(0,3.44,0),(3.44,.27,.39),.057)
    p.box("ivory",(0,3.57,0),(3.54,.085,.42),.023)
    return p


def build(dest,station):
    for name,p in [("trolley",trolley()),("trestle",trestle())]:
        n=save(dest,p,name)
        (dest/f"{name}.recipe").write_text(f"provider fixture\nprompt Sonnenpass {name}\n"
                                           f"seed 735\nscale 1\ntriangles {n}\ncost 0\n")
    lines=["2.body static","2.shape box 24 .085 .115","2.position 0 2.68 -.06",
           "2.colour .08 .12 .19","3.body static","3.shape box 24 .04 .055",
           "3.position 0 2.85 -.094","3.colour .09 .13 .21"]
    for i in range(2):
        k=20+i
        lines.extend([f"{k}.body static",f"{k}.shape box .2 .2 .2",
                      f"{k}.position {33+72*i} 0 -4",f"{k}.model cabin/trestle.gltf"])
    for k,name,x in [(22,"depot",0),(23,"stop",station)]:
        lines.extend([f"{k}.body static",f"{k}.shape box .2 .2 .2",
                      f"{k}.position {x} 0 -2.5",f"{k}.model cabin/{name}.gltf"])
    for i in range(3):
        k=30+i
        lines.extend([f"{k}.body static",f"{k}.shape ball .085",
                      f"{k}.position {(i-1)*.27} 2.71 .37",f"{k}.colour 1 .87 .32"])
    for i in range(4):
        k=40+i
        lines.extend([f"{k}.body static",f"{k}.shape box .21 .14 .125",
                      f"{k}.position {i*6-9} 2.68 -.06",f"{k}.colour .83 .49 .15"])
    # Narrow flecks of ice catch the sun behind the riders in a squall.
    for i in range(12):
        k=50+i
        lines.extend([f"{k}.body static",f"{k}.shape box {.23+.115*(i%4)} .034 .04",
                      f"{k}.position {i} 20 -1.65",f"{k}.colour .98 .97 .84"])
    return "\n".join(lines)+"\n"
