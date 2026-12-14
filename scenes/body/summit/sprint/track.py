"""Print a textured track on the existing level training ground."""
from pathlib import Path
import math
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import piste
from piste import INK, ICE, MELON, SEA, SUN, forms, paint

# More texels per metre inside the track and at the numbered marks.
# Outside the last line the apron continues to the end of the visible set.
X = [(-48.,0.), (-5.,.125), (5.,.875), (48.,1.)]
Z = [(-48.,0.), (-5.,.125), (15.,.875), (48.,1.)]


def metres(scale,t):
    for (a,start),(b,end) in zip(scale,scale[1:]):
        if t<=end:
            return a+(b-a)*((t-start)/(end-start))
    raise ValueError(t)


def surface(u,v):
    side=metres(X,u)
    x=abs(side)
    z=metres(Z,v)
    fleck=paint.N(u,v,215,193)
    chalk=paint.N(u,v,54,112)
    weather=paint.N(u,v,11,14)
    pigment=(87,145,131)
    height=.035*fleck
    light=.98+.052*weather+.04*chalk+.068*fleck
    shine=211
    if x<4.2:
        lane=math.floor((x+.7)/1.4)
        pigment=[SEA,(58,107,128),(54,93,119),INK][lane]
        if abs(z-round(z))<.021 and x<1.375:
            pigment=paint.mix(pigment,ICE,.32)
        # Paint aligns with the measured marks in the original world.
        if x<3.51 and (abs(z)<.046 or abs(z-10)<.046):
            pigment=ICE
        if .78<x<1.4 and abs(z-round(z))<.023:
            pigment=SUN
        if .79<x<.9 and abs(z*4-round(z*4))<.095:
            pigment=ICE
        if abs(x-.70)<.032 or abs(x-2.1)<.021 or abs(x-3.5)<.027:
            pigment=ICE
        if 2.37<x<3.26 and (z+abs(x-2.81)*.90)%2 <.21:
            pigment=MELON
        # A player sees the labels over the far lane from a low angle.
        # Keep that whole lane light even where perspective changes.
        if -2.04<side<-.77:
            pigment=(210,209,171) if abs(z-round(z))>.025 else (232,171,75)
            if x<.85 and abs(z*4-round(z*4))<.095:
                pigment=INK
        if x>3.64:
            pigment=INK if x<3.74 else (MELON if (z+.68*x)%.76<.38 else SUN)
        if x<.62 and .102<(z+abs(x)*.91)%2<.166:
            pigment=paint.mix(SEA,ICE,.45)
        if pigment in (ICE,SUN,MELON):
            pigment=paint.mix(pigment,SEA,max(0.,fleck-.50))
            height+=.21
            shine=161
    else:
        light+=.04*math.sin(math.floor(z/2)*2.1)
    return tuple(c*light for c in pigment),height,shine+14*chalk


def finish(corner,size,seed):
    # This is paint on an already solid pad. Stay inside its actual extent.
    if min(size[0],size[2]) < 96:
        raise ValueError("the visible track would extend beyond the physical pad")
    sheet=forms.Mesh()
    for x,x1 in zip(X,X[1:]):
        for z,z1 in zip(Z,Z[1:]):
            corners=[(x,z),(x,z1),(x1,z1),(x1,z)]
            sheet.face([(a[0],size[1]/2,b[0]) for a,b in corners],
                       [(a[1],b[1]) for a,b in corners])
    label="board"+str(corner)
    paint.material(label,512,1024,surface,.55)
    sheet.save(label,label)
    (forms.MODELS/f"{label}.recipe").write_text(
        f"provider fixture\nprompt Piste, 96 m training apron with a teal running track, "
        f"cream metre lines and coral chevrons\nseed {seed}\nscale 1\ntriangles 18\ncost 0\n")
    return f"{corner}.model models/{label}.gltf"

if __name__=="__main__":
    piste.course("sprint",track=finish)
