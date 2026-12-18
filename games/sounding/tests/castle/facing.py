"""A full-size sample of the chapel wall and left half of the portal."""
import sys
from pathlib import Path
from castle import pigments,facing,sky
from castle.finishes import MATERIALS
from castle.gothic import lancet,band,pier
from castle.chapels import anchor
from castle.rigging import lantern
from castle.stonework import Yard
from look import capture,VIEWS


def build(dest,images):
    pigments.prepare(dest,keys=["pave","ashlar","cut","bronze","iron"])
    sky.prepare(dest,draft=True)
    facing.prepare(dest)
    g=Yard(dest,{**MATERIALS,**facing.MATERIALS},batch=True)
    g.world.extend(sky.LIGHTING)
    with g.section("test"):
        g.box("pave",(0,-.165,1),(24,.33,19))
        g.box("wall",(0,3.8,-.4),(16,7.6,.8))
        for sign in (-1,1):
            h=sign>0
            m="shell" if h else "stone"
            metal="patina" if h else "bronze"
            with g.frame((sign*2.013,0,.043)):
                lancet(g,(0,.211,.061),1.216,5.64,fill="votive" if h else "black",
                       trim=m,frame=.29,depth=.319,order=2)
                with g.frame((0,3.43,.07)):
                    band(g,metal,1.29,2.31,.089,.242,.337,steps=9,backs=False)
                pier(g,(sign*1.83,0,.241),4.76,.324,m=m,order=2)
                anchor(g,(0,.471,.26),1.84,m=metal)
                lantern(g,(sign*1.81,2.681,.64),light=9180,bracket=.58)
    g.package()
    Path(dest,"castle.world").write_text("\n".join(g.world)+"\n")
    VIEWS["facing"]=((.07,2.9,6.11),(0,2.76,.31))
    VIEWS["plate"]=((1.36,1.38,1.73),(2.38,1.46,0))
    capture(dest,images,["facing","plate"],"768x432")


if __name__=="__main__":
    build(sys.argv[1],sys.argv[2])
