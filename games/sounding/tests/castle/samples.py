"""A small, neutral assembly for calibrating local light response."""
import sys
from pathlib import Path
from castle.stonework import Yard,pi
from castle.finishes import MATERIALS
from castle import pigments,sky
from look import capture

def make(dest):
    pigments.prepare(dest,draft=True,keys=["pave","ashlar","cut","iron","bronze","oak","sea"])
    sky.prepare(dest,draft=True)
    g=Yard(dest,MATERIALS)
    with g.section("samples"):
        g.box("pave",(0,-.12,0),(12,.24,16))
        g.box("wall",(-4,1.75,-1.5),(5,3.5,.9))
        g.box("wall",(4,1.75,-1.5),(5,3.5,.9))
        g.box("wall",(-6.3,1.45,0),(.69,2.9,11))
        for x in (-1.71,1.71):
            g.box("stone",(x,.2,-.75),(.88,.4,.88))
            g.lathe("stone",(x,.4,-.75),[(0,.49),(.06,.49),(.12,.42),(.18,.42),(.26,.31),(2.65,.31),(2.75,.4),(2.8,.4),(2.83,.48),(2.9,.48)],sides=12)
            g.ring("iron",(x,1.9,-.35),.21,.06,.085)
        g.ring("stone",(0,3.14,-1.22),1.69,.55,.88,start=0,end=pi)
        g.ring("bronze",(0,3.53,-1.13),1.12,.14,.24,start=-.33*pi,end=pi*1.33)
        g.box("oak",(2.87,.5,.5),(.92,1.12,1.4))
        g.box("iron",(2.91,1.11,.48),(1.15,.16,1.7))
        g.pole("bronze",(2.88,1.12,.5),(2.85,1.62,.49),.17)
        g.lamp((2.4,1.53,.1),(1,.57,.2),6400,5.1,emission=(19,12,4),bulb=.11)
    with g.section("sample_horizon"):
        g.box("sea",(0,-.81,-35),(98,1,80))
        g.box("wall",(-4,16,-59),(8,32,8))
    Path(dest,"castle.world").write_text("\n".join(g.world+sky.LIGHTING)+"\n")
    print(g.counts)
    capture(dest,sys.argv[2],["sample","sample2","sample3"])

if __name__=="__main__":
    make(sys.argv[1])
