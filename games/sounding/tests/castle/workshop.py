"""Structural and importer smoke test on generated primitives and shared maps."""
from pathlib import Path
import sys
import subprocess
import os
from math import pi
import numpy as np
from PIL import Image
from castle.stonework import Yard, Surface, O

def create(dest,copies=1,size=256):
    dest=Path(dest)
    g=Yard(dest,{"stone":Surface("blue"),"wood":Surface(tint=(.62,.31,.16))})
    rng=np.random.default_rng(42)
    for k,color in zip('anf',[(130,144,157),(128,128,255),(0,176,25)]):
        a=np.full((size,size,3),color,dtype=np.uint8)
        if k!='n':
            a[:,:,1]+=rng.integers(0,40,(size,size),dtype=np.uint8)
        Image.fromarray(a).save(g.folder/("blue_"+k+".png"),compress_level=1)
    for i in range(copies):
        with g.section("trial_"+str(i)):
            with g.frame(((i%8)*6,0,-6*(i//8))):
                g.box("stone",(0,-.25,0),(6,.5,6))
                g.beam("stone",(-2,0,2),(-2.2,3,2),.12)
                g.ring("stone",(0,2,0),1.25,.25,.3,steps=32,start=-pi*.31,end=pi*1.31)
                g.lathe("stone",(-2,0,0),[(0,.55),(.1,.55),(.12,.45),(.3,.34),(2.3,.28),(2.35,.4),(2.41,.4)])
                g.pole("stone",(1.5,0,0),(2,.8,-1),.18)
    with g.section("door",body=10030):
        g.box("wood",(0,0,0),(.9,.6,1.3))
        g.box("stone",(0,.4,0),(.95,.12,1.32))
    dest.joinpath("test.world").write_text("1.view 55\n1.position 0 2 7\n1.target 0 1.5 0\n"+"\n".join(g.world)+"\nworld.complete\n")
    print(g.counts)
    return dest/"test.world"

if __name__=="__main__":
    create(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
