"""Print a timber and enamel surface for the obstacle courses in target.

The course files with and without paint must replay identically. Each
obstacle has a model with its eight actual corners. The sprint uses a
flat painted sheet on the training ground. No new bodies.
"""
import argparse
import math
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/"look/semi-realistic"))
import forms
import paint


INK = (33,55,70)
ICE = (247,230,188)
MELON = (215,83,44)
SEA = (45,119,124)
SUN = (252,178,63)
PAINT = {"gap": [SEA,MELON], "ascent": [SEA,MELON,SUN,SEA],
         "traverse": [SEA,SUN,MELON,SUN,SEA]}


def panel(hue, length):
    """Metre spacing on the deck. Separate band for the exposed edge."""
    def sample(u,v):
        x=u*4
        noise=paint.N(u,v,65,57)
        age=paint.N(u,v,9,10)
        salt=paint.N(u,v,51,121)
        knot=paint.N(u,v,4,11)
        chip=abs(noise)>.82 and salt>.26
        pigment=hue
        shine=207
        height=0.
        gain=1.
        if v < .765:
            z=(v-.012)/.741
            edge=min(z,1-z)*length
            p=z*round(length/.165)
            f=(p%1)
            grain=math.sin(33*p+.5*math.sin(17*x+2*knot)+2*age)
            gain=.97+.06*salt+.12*age+.023*grain+.055*math.sin(31*int(p))
            if min(f,1-f)<.038:
                height=-.48
                gain*=.55 if f<.5 else .77
            if (abs(x-2.)<.012 and ((z*length)%.43)<.18) or abs(abs(x-2.)-.70)<.017:
                pigment=ICE
                shine=148
            # A trail arrow down the centre of each lane.
            distance=abs(x-2.)
            stripe=((z*length+.5)%1)+distance*.71
            if distance<.17 and (.68<stripe<.72 or .77<stripe<.81):
                pigment=ICE
                shine=155
            if edge<.128:
                height=.19
                if edge<.013 or edge>.102:
                    pigment=INK
                else:
                    pigment=SUN if hue!=SUN else MELON
                    if (x+.85*edge)%.230<.10:
                        pigment=ICE
                    shine=142
            elif abs(edge-.157)<.009:
                pigment=ICE
            if .156<edge<.235 and x%.5<.009:
                pigment=INK
            if min(abs(f-.5),1)<.063 and abs((x%1)-.5)<.013:
                pigment=INK
                height=-.55
        else:
            h=(v-.777)/.21
            gain=.73+.2*h+.071*noise
            if .17<h<.80:
                pigment=INK
                if .29<h<.70:
                    if (x-.126*h)%.44<.2:
                        pigment=hue
                    else:
                        pigment=paint.mix(hue,INK,.26)
                    height=.25
            elif .1<h<.14 or .82<h<.89:
                pigment=ICE
                height=.43
            elif h<.06 or h>.96:
                pigment=INK
        if chip:
            pigment=paint.mix(pigment,ICE,.48)
            height-=.22
        gain+=.04*noise
        return (tuple(gain*x for x in pigment),height+.06*salt,shine+14*noise)
    return sample


def finish(corner,size,hue,seed):
    label="board"+str(corner)
    length=size[2]
    paint.material(label,512,512,panel(hue,length),.42)
    mesh=forms.Mesh()
    for axis in range(3):
        i,j=(axis+1)%3,(axis+2)%3
        for sign in (-1,1):
            points=[]
            coords=[]
            for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                p=[0.,0.,0.]
                p[axis]=sign*size[axis]/2
                p[i]=a*size[i]/2
                p[j]=sign*b*size[j]/2
                points.append(p)
                x,y,z=p
                if axis==1:
                    coords.append((x/4+.5,.012+.741*(z/length+.5)))
                else:
                    coords.append(((z if axis==0 else x)/4+.5,.777+.21*(y/size[1]+.5)))
            mesh.face(points,coords)
    mesh.save(label,label)
    recipe=(f"provider fixture\nprompt Piste {corner}, timber course with enamel marks in "
            f"{forms.vec(hue)}, {forms.vec(size)} m\nseed {seed}\nscale 1\ntriangles 12\ncost 0\n")
    (forms.MODELS/f"{label}.recipe").write_text(recipe)
    return f"{corner}.model models/{label}.gltf"


def course(name,track=None):
    folder=ROOT/name
    out=ROOT.parents[2]/"target"/"piste"/name
    models=out/"models"
    models.mkdir(exist_ok=True,parents=True)
    seed={"gap":51891,"ascent":51892,"traverse":51893,"sprint":51894}[name]
    forms.MODELS=paint.MODELS=models
    paint.SEED=seed
    paint.N=paint.Noise(1)
    src=(folder/"game.world").read_text()
    values=dict((f[0],f[1:]) for line in src.splitlines() if (f:=line.split()))
    for i,hue in enumerate([SEA] if track else PAINT[name],1):
        kind,*side=values[f"{i}.shape"]
        assert kind=="box"
        size=list(map(float,side))
        model=track(i,size,seed) if track else finish(i,size,hue,seed)
        colour=" ".join([f"{i}.colour",*values[f"{i}.colour"]])
        src=src.replace(colour,f"{i}.colour 1 1 1\n"+model)
    (out/"game.world").write_text(src)
    for path in ["game.director","play.keys","play.log"]:
        shutil.copyfile(folder/path,out/path)
    print(out.relative_to(ROOT.parents[2]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course",choices=PAINT)
    course(parser.parse_args().course)
