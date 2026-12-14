"""Rebuild the express case and the hinged station clock with the depot's glTF tools."""
from math import cos, sin, pi
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scenes/last-post/art"))
import express
from express import forms, paint
from post_ink import Press, GOLD, SEA, AQUA, RED, INK, MILK


def face():
    p=Press(320,448)
    # Ivory face, brass bezel and railway minute marks. The two sides
    # share the same printed sheet, with the back UVs mirrored in X.
    center=(160,163)
    def disk(radius, color):
        p.stroke(center,center,2*radius,color)
    def ray(t, radius):
        return center[0]+radius*sin(t),center[1]-radius*cos(t)
    for r,c in [(146,INK),(140,GOLD),(128,INK),(122,MILK)]:
        disk(r,c)
    for i in range(60):
        hour = i%5==0
        t = i*pi/30
        p.stroke(ray(t,88 if hour else 105),ray(t,114),10 if hour else 4,INK)
    for t,r in [(-pi/3,63),(pi/3,95)]:
        p.stroke(center,ray(t,r),16,INK)
    p.stroke(ray(.9*pi,-23),ray(.9*pi,104),6,RED)
    disk(12,RED)
    disk(5,GOLD)
    p.path([(30,302),(90,337),(230,337),(290,302)],9,GOLD)
    p.text("NORD",160,373,35,MILK,7,space=11)
    p.stroke((27,409),(293,409),11,GOLD)
    for x in (43,277):
        p.stroke((x,369),(x,369),16,AQUA)
    return p


def build(dest, size, dial, weight):
    forms.MODELS=paint.MODELS=dest
    express.design("express",size,dest,str(weight))
    p=face()
    paint.picture("clock",p.w,p.h,([p.colour(x,y,SEA) for x in range(p.w)] for y in range(p.h)))
    for suffix,color in [("finish",(255,136,54)),("relief",(128,128,255))]:
        paint.picture("clock-"+suffix,p.w,p.h,([color]*p.w for _ in range(p.h)))

    # Rounded arch with a flared foot. Join concentric sections down the Z
    # axis, keeping the complete silhouette inside the physical box.
    x,y,z=(d/2 for d in dial)
    arc=[(x*cos(i*pi/24),y-x+x*sin(i*pi/24)) for i in range(25)]
    outline=arc+[(-x*.91,-y*.64),(-x,-y*.74),(-x,-y),(x,-y),(x,-y*.74),(x*.91,-y*.64)]
    mesh=forms.Mesh()
    def ring(scale, depth):
        return [(u*scale,v*scale,z*depth) for u,v in outline]
    def edges(loop):
        return zip(loop,loop[1:]+loop[:1])
    for sign in (-1,1):
        for a,b in edges(ring(.95,sign)):
            tri=[(0,0,z*sign),a,b][::sign]
            mesh.face(tri,[(.5+.49*u*sign/x,.5-.49*v/y) for u,v,_ in tri])
    sections=[ring(.95,-1),ring(1,-.82),ring(1,.82),ring(.95,1)]
    for i,(front,back) in enumerate(zip(sections,sections[1:])):
        u,v=(.05,.05) if i==1 else (.3,.91)
        for (a,b),(c,d) in zip(edges(front),edges(back)):
            mesh.face([a,b,d,c],[(u,v),(u+.01,v),(u+.01,v+.01),(u,v+.01)])
    for extent,axis in zip(dial,zip(*mesh.positions)):
        assert abs(extent-(max(axis)-min(axis)))<1e-8
    mesh.save("clock","clock")
    (dest/"clock.recipe").write_text("provider fixture\nprompt NORD railway clock with brass bezel and green enamel arch\n"
                                    f"seed {express.SEED}\nscale 1\ntriangles {len(mesh.indices)//3}\ncost 0\n")
