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
    return text + reflected(spot)


def reflected(spot):
    """Cold light from the panes and the two pools under the chapter house."""
    from authoring import architecture
    from . import cellar, procession
    x,y,z = wax.X,wax.Y,wax.Z
    c,v = cellar.X, cellar.Z
    moon = (.617,.783,1)
    # Opposite returns pick out the sword and crest on either side of the
    # centre line. Keep the three memorial niches independently readable.
    text = spot(8060,(wax.WEST+2.434,y+6.516,z+.891),(wax.EAST+.733,y+1.93,z-1.071),
                moon,188650,24,44,18,.601)
    text += spot(8061,(x+6.553,y+5.413,z+.329),(x-.581,y+1.739,z+.043),
                 (1,.752,.504),65981,13.43,41,20,.476)
    text += spot(8062,(x-1.943,y+2.678,z+4.951),(x+1.732,y+2.12,z-7.241),
                 moon,75147,18.447,51,13,.715)
    text += spot(8063,(c-.572,y+3.478,procession.HEAD-.987),(c,1.187,procession.PORCH-.489),
                 (.656,.852,1),127017,18.41,23,11,.393)
    # At the foot of the stairs, firelight from one side meets the
    # silver spill from the flooded channel in the middle bay.
    text += spot(8064,(c+1.32,5.964,cellar.N+1.212),(c-1.773,.449,v),
                 moon,118436,16.399,51,24,.559)
    text += spot(8065,(c-4.022,4.145,v+3.789),(c+1.66,1.254,v-4.36),
                 (1,.66,.387),79119,15.74,46,16,.446)
    text += spot(8066,(c-3.372,5.174,v-1.018),(cellar.CUP,1.348,v+1.346),
                 (.583,.767,1),81663,13.346,47,19,.518)
    text += spot(8068,(cellar.E-.414,3.126,procession.Z-.911),(c,1.428,procession.Z+.13),
                 (.627,.818,1),74138,17.26,32,14,.339)
    text += architecture.mist_volumes([
        dict(id=8085,at=(wax.WEST+3.57,y+2.436,z),size=(9.38,8.29,11.45),
             colour=(.52,.766,1),density=.09,radiance=.444),
        dict(id=8086,at=(x+1.472,y+.216,z-4.414),size=(17.42,3.05,9.918),
             colour=(.607,.792,1),density=.047,radiance=.232),
        dict(id=8087,at=(c,.724,v+.718),size=(19.616,3.527,11.891),
             colour=(.43,.636,.81),density=.097,radiance=.268),
        dict(id=8088,at=(c+3.914,1.841,procession.Z),size=(11.167,5.649,7.782),
             colour=(.719,.527,.394),density=.056,radiance=.271),
    ])
    return text
