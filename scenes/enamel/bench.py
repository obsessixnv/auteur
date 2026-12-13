"""A three-dimensional display stand and a paper mountain range for the flask."""
from itertools import count
from math import cos, sin, pi
from pathlib import Path
import random

HERE=Path(__file__).parent
IDS=count(100)
lines=["# Enamel at the trailhead. Metres. Rebuild the scenery with bench.py.",
       "world.gravity 0 -9.81 0", "world.substeps 12"]


def numbers(values):
    return " ".join(f"{n:.8g}" for n in values)


def body(colour, position, size, angle=0, rough=.78, number=None):
    n=number or next(IDS)
    shape=f"ball {size}" if isinstance(size,float) else "box "+numbers(size)
    lines.extend(["", f"{n}.body static", f"{n}.shape {shape}", f"{n}.position {numbers(position)}",
                  f"{n}.colour "+numbers(b/255 for b in bytes.fromhex(colour)),f"{n}.roughness {rough}"])
    if angle:
        lines.append(f"{n}.rotation 0 0 "+numbers((sin(angle/2),cos(angle/2))))


# Laminated bench. The brass rail and corner screws are flush with the timber.
body("bc784f",(0,-.038,0),(3.2,.075,1.3),number=1)
for i in range(-4, 5):
    body(["c98751","d29358","cc8954"][i%3],(0,-.001,i*.14),(3.2,.002,.135))
body("19343e",(0,.0205,0),(.38,.041,.27),number=2)
body("e8a84a",(0,.031,0),(.381,.003,.271),rough=.28,number=3)
body("16303e",(0,.0415,0),(.365,.001,.256))
for x in (-1,1):
    for z in (-1,1):
        body("ce8b40",(x*.173,.038,z*.117),.0062,rough=.32)
        body("ebac53",(x*.159,.0419,z*.102),(.032,.0005,.0017),rough=.34)
        body("ebac53",(x*.143,.0419,z*.116),(.0017,.0005,.028),rough=.34)

# The support surface is at 42 mm. A small drop is deliberately left at the start.
lines.extend(["", "10.body dynamic", "10.shape fit", "10.model flask.gltf",
              "10.position 0 0.207 0","10.mass 0.52"])

# Layered paper scenery echoes the print. Each panel sits behind the next.
body("124451",(0,.28,-1.34),(4.8,2.4,.05))
body("fa9135",(.504,.327,-1.06),.17,rough=1)
rng=random.Random(50501)
for i in range(32):
    x=rng.uniform(-1.25,1.25)
    y=rng.uniform(.28,.65)
    if (x-.52)**2+(y-.34)**2<.22**2:
        continue
    r=rng.uniform(.003,.008)
    body("f8db97",(x,y,-1.25),(r,r,.001),pi/4)
    if i%4==0:
        body("f8db97",(x,y,-1.249),(r*.32,r*3.1,.001))
        body("f8db97",(x,y,-1.249),(r*2.7,r*.32,.001))
for i,(x,peak) in enumerate([(-1.13,.37),(-.83,.28),(-.55,.39),(-.22,.25),
                             (.12,.34),(.41,.25),(.71,.34),(1.04,.43)]):
    z=-.87+i*.012
    width=.75
    body("f1e1b5",(x,peak-width*2**-.5,z),(width,width,.004),pi/4)
    body("36808b" if i%2 else "449296",(x,peak-.053-width*2**-.5,z+.004),
         (width,width,.003),pi/4)
for i,x in enumerate([-.84,-.466,-.175,.07,.29,.62,.94,1.29]):
    body("1c5560" if i%2 else "226773",(x,rng.uniform(-.38,-.275),-.75+i*.008),
         (.775,.775,.004),pi/4)
for i in range(37):
    x=i*.061-.98+rng.uniform(-.02,.02)
    height=rng.uniform(.067,.144)
    z=-.64+i*.002
    colour=["112f39","163e46","123a47"][i%3]
    for j in range(3):
        size=height*(.45-.082*j)
        body(colour,(x,height*(.48+j*.21),z),(size,size,.001),pi/4)
    body(colour,(x,height*.185,z),(.009,height*.37,.001))
body("133c45",(0,.018,-.565),(3.8,.042,.001))
lines.extend(["","90.view 32","90.position -0.085 0.289 0.779","90.target 0 0.189 0","world.complete"])
(HERE/"show.world").write_text("\n".join(lines)+"\n")
