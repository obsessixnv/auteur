"""Light from the western glass. Crops follow the painted panes in the atlas."""

from math import cos, radians, sin
from struct import unpack

from . import shards, wax
from .path import row


def light(dest, spot):
    gain,scatter = 16.2,.063
    texture = "ilex/lament_base.png"
    with (dest/texture).open("rb") as f:
        f.seek(16)
        width,height = unpack(">II",f.read(8))
    # Local -Z points down the beam. The mounted panes face east, so
    # positive local X on a pane points north.
    output = [f"world.projections {texture}"]
    for i in range(3):
        m = 8890+i
        s = i-1
        a,b,w,h = shards.panel(i)["box"]
        rect = [round(a*width),round(b*height),round(w*width),round(h*height)]
        yaw = radians(-81)/2
        pitch = radians(-26)/2
        rotation = [cos(yaw)*sin(pitch),sin(yaw)*cos(pitch),
                    -sin(yaw)*sin(pitch),cos(yaw)*cos(pitch)]
        scale,offset = wax.pane(s,0)
        eye = (wax.WEST+1.842,wax.Y+1.028+1.745*scale,wax.Z-offset-.281)
        output.extend([f"{m}.body static",f"{m}.shape ball .01",f"{m}.collision off",
                       f"{m}.opacity unseen",f"{m}.position {row(*eye)}",
                       f"{m}.rotation {row(*rotation)}",
                       f"{m}.projector {row(1.28*scale,3.55*scale,17.26,gain,scatter,*rect)}"])
    text = "\n".join(output)+"\n"
    x,y,z = wax.X,wax.Y,wax.Z
    for i in (-1,0,1):
        v = z+i*wax.BAY
        text += spot(8051+i,(wax.WEST+1.279,y+5.272,v),(wax.WEST+11.24,y-.174,v-1.865),
                     wax.BLUE,153400,16.87,26,10,.281)
    for i,m in enumerate(wax.PLACEMENTS):
        a,b,c = m["at"]
        text += spot(8054+i,(a-.687,b+.874,c+.688),(a+.155,b+1.865,c-.157),
                     (1,.703,.369),8737,3.241,59,12,.21)
        text += spot(8057+i,(a+.957,b+3.89,c-.283),(a-.057,b+1.261,c+.338),
                     (.684,.853,1),42546,4.14,41,15,.239)
    for j in (-1,1):
        for i in (-1,1):
            a,b = x+i*(wax.BAY/2-.748),z+j*(wax.BAY/2-.687)
            text += spot(8070+i+j*2,(a,y+.793,b),(a+.705*i,y+.337,b+.599*j),
                         (1,.62,.289),11910,6.42,83,27,.317)
    return text
