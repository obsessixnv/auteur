"""Broken limestone below the south face of the Long Walk."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import cross, sub, unit
from .massif import BARE, bedding, noise, stone


def tooth(yard, at, width, reach, phase, depth, lean, seed):
    """A facet of glacial rock, narrow at the tip and split down its face.

    The long joints run into the neighbouring bed. Finer offsets track the
    nearly horizontal bedding, so the two scales of fracture cross.
    """
    rng = Random(seed)
    x,y,z = at
    n = 13 if yard.draft else 21
    outline = []
    for i in range(n):
        a = phase - tau*(i+rng.uniform(-.31,.27))/n
        scale = rng.uniform(.72,1.34)
        u,v = width*cos(a)*scale, reach*sin(a)*scale
        fall = rng.uniform(.24,1.148)+.13*sin(3*a)
        outline.append((u+.37*v, v-.31*u, fall))
    # Distance below the leading corner, spread and horizontal setback.
    profile = ((25.6,2.38,1.),(19.8,2.635,.94),(15.1,2.18,.79),
               (11.8,1.69,.67),(9.7,1.82,.58),(7.81,1.474,.442),
               (6.134,1.576,.317),(4.78,1.359,.223),(3.277,1.087,.151),
               (2.53,1.127,.106),(1.72,.977,.054),(1.04,.94,.037),
               (.57,.738,.011),(.204,.451,0),(.07,.236,0))
    rows = []
    for j,(d,s,offset) in enumerate(profile):
        if yard.draft and j in (1,3,5,7,9,10):
            continue
        row = []
        for u,v,cut in outline:
            bed = noise((x+u-z-v)/1.726, (y-d+.58*v)/1.101, 662)
            crack = noise((u-.61*v)/.38, (v-.79*d)/.731, seed)
            kink = min(1,d*.903)
            ledge = .37*(1-kink)*max(0,sin(seed*8.33+phase))
            slant = sin(seed*6.86)*.51*min(1.81,d)
            spread = s + .32*kink*bed + .109*crack + ledge
            dx = x + u*spread + lean[0]*offset + .281*kink*crack + slant*width
            dz = z + v*spread + lean[1]*offset - .194*kink*bed - slant*reach*.741
            dy = y - d - depth*kink*cut - .163*bed*kink - ledge*cut
            row.append((dx,dy,dz))
        rows.append(row)
    stone(yard,rows,'springing rock',wrap=True)
    for i,p in enumerate(rows[-1]):
        q = rows[-1][(i+1)%n]
        nrm = unit(cross(sub(q,p),sub(at,p)))
        face = (p,q,at)
        yard.face(BARE,[sub(v,yard.origin) for v in face],
                  (nrm,)*3,bedding(face,nrm,BARE.span),'springing rock')


def abutment(yard):
    """A fan of broken fins carrying the pier and tapering into the gorge."""
    yard.begin((25,-12,-12))
    for j,(at,wide,long,angle,depth,lean) in enumerate([
        ((22.874,1.533,-13.737),1.71,1.602,.731,1.913,(2.86,1.71)),
        ((23.243,.967,-12.729),1.173,1.127,-.143,1.479,(1.331,1.062)),
        ((23.891,.812,-11.863),.671,.814,.352,1.143,(1.76,1.37)),
        ((24.523,.393,-11.847),.498,.519,.514,.817,(1.71,1.251)),
        ((23.128,-.226,-11.226),1.016,.711,-.769,1.188,(2.26,1.09)),
        ((23.292,-1.272,-10.217),.671,.506,-.927,.742,(2.31,.86)),
        ((24.476,-1.562,-10.813),.541,.543,.527,.682,(1.97,1.35)),
        ((25.041,-.568,-12.317),.582,.561,.428,1.242,(2.61,.71)),
        ((25.353,-.417,-11.889),.291,.352,.767,.967,(1.277,.83)),
        ((25.743,-1.57,-11.06),.397,.361,-.401,.717,(.801,.71)),
        ((24.512,.672,-10.963),.269,.229,-.517,1.551,(-1.741,-.893)),
        ((27.35,-4.717,-11.57),.692,.871,.094,1.12,(1.52,1.23)),
        ((24.964,-.361,-10.914),.166,.177,-.717,.864,(-.587,-.811)),
        ((25.076,-.587,-10.806),.15,.146,-.547,.814,(1.417,.711)),
        ((26.311,-2.634,-11.24),.374,.293,-.811,.916,(.92,.47)),
        ((27.012,-3.117,-11.583),.141,.163,-.519,.717,(-.315,-.41)),
        ((24.636,.303,-10.883),.097,.126,.974,.819,(-1.341,-.76)),
        ((26.095,-1.851,-10.865),.103,.14,-.34,.234,(.247,-.22)),
    ]):
        tooth(yard,at,wide,long,angle,depth,lean,5318+j)
