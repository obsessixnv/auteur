"""Geometry in metres, segment masses in kg, motor limits in N m.

The generator lays out a free, upright figure at rest. It never writes
a pose during play. This is also the starting rig for locomotion.
"""
from pathlib import Path

HERE = Path(__file__).parent
INK = "0.12 0.19 0.29"
TROUSERS = "0.11 0.34 0.47"
JACKET = "0.96 0.32 0.11"
SKIN = "0.98 0.65 0.39"
SLEEVE = "0.99 0.55 0.12"
SHOE = "0.24 0.12 0.19"

def figure(base=0, origin=(0, 0, 0), load=0, stance=0.38):
    lines = []
    def body(i, shape, x, y, z, kg, colour):
        i += base
        p = " ".join(f"{a+b:.7g}" for a,b in zip((x,y,z), origin))
        lines.extend([f"{i}.body dynamic",f"{i}.shape {shape}",
                      f"{i}.position {p}", f"{i}.mass {kg}", f"{i}.colour {colour}"])
    def hinge(i, a, b, point, end, bounds, motor, axis="1 0 0"):
        i += base
        lines.extend([f"{i}.joint revolute {a+base} {b+base}",
                      f"{i}.anchor1 {point}", f"{i}.anchor2 {end}",
                      f"{i}.axis {axis}", f"{i}.limits {bounds}", f"{i}.motor {motor} 0 0"])

    body(10, "box 0.505 0.42 0.237", 0, 1.28, 0, 22, JACKET)
    if load:
        lines.append(f"{base+10}.load {load}")
    body(11, "ball 0.153", 0, 1.65, 0, 5, SKIN)
    body(12, "box 0.405 0.155 0.217", 0, 0.985, 0, 10, INK)
    hinge(40,12,10,"0 0.08 0","0 -0.215 0","-0.42 0.42","78 320 97","0 0 1")
    hinge(41,10,11,"0 0.215 0","0 -0.155 0","-0.45 0.55","15 230 3")
    for n,sign in enumerate((-1,1)):
        i = 20 + 10*n
        h = 50 + 10*n
        x = sign*(stance/2)
        arm = sign*0.327
        body(i, "box 0.127 0.404 0.146",x,0.695,0,7.4,TROUSERS)
        body(i+1, "box 0.106 0.392 0.117",x,0.29,0,3.4,INK)
        body(i+2, "box 0.145 0.09 0.286",x,0.045,0,1.2,SHOE)
        body(i+3, "capsule 0.062 0.19",arm,1.264,0,2.45,SLEEVE)
        body(i+4, "capsule 0.055 0.225",arm,0.934,0,2.05,SKIN)
        hinge(h,12,i,f"{x} -0.085 0","0 0.205 0","-2.28 0.69","140 4400 23")
        hinge(h+1,i,i+1,"0 -0.205 0","0 0.2 0","-0.06 2.45","125 4600 19")
        hinge(h+2,i+1,i+2,"0 -0.2 0","0 0.045 0","-0.89 0.87","95 3000 7")
        hinge(h+3,10,i+3,f"{arm} 0.144 0","0 0.16 0","-2.85 1.3","45 380 5")
        hinge(h+4,i+3,i+4,"0 -0.16 0","0 0.17 0","-2.4 0.08","32 340 5")
    parts = " ".join(str(base+i) for i in [11,12,20,21,22,23,24,30,31,32,33,34])
    lines.append(f"{base+10}.skin hiker {parts}")
    return "\n".join(lines)

def stand():
    return f"""# A 70 kg, 1.803 m figure, initially over both ankles. Only the ground is fixed.
world.gravity 0 -9.81 0
world.substeps 48
1.body static
1.shape box 6 0.12 6
1.position 0 -0.06 0
1.colour 0.29 0.52 0.55
{figure(load=2)}
90.view 34
90.position -1.65 1.54 3.65
90.target 0 0.89 0
world.complete
"""

if __name__ == "__main__":
    (HERE/"brace.world").write_text(stand(),encoding="utf-8")
