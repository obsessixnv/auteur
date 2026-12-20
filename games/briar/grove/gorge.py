"""Broken limestone below the south face of the Long Walk."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import cross, sub, unit
from .massif import BARE, bedding, noise, stone


def spall(yard, at, u, v, rng):
    """Lip of an inclined fracture. The base straddles the rock face."""
    x,y,z = at
    wide = rng.uniform(.071,.177)
    deep = wide*rng.uniform(.51,.91)
    lift = wide*rng.uniform(.71,2.77)
    if y <= -3 and y+lift+.72*wide > -3.1:
        return
    angle = rng.uniform(-.51,.21)
    dx,dz = cos(angle),sin(angle)
    rows = []
    for r,h in ((1.24,-1.37),(.87,.41),(.56,.84)):
        row = []
        for i,j in [(1,.42),(.76,-.81),(-.66,-1),(-1,.11),(-.23,.94)]:
            a,b = wide*r*i,deep*r*j
            row.append((x+dx*a-dz*b + h*u*wide,
                        y+h*lift+.364*(a-b)+rng.uniform(-.13,.14)*lift,
                        z+dz*a+dx*b + h*v*deep))
        rows.append(row)
    stone(yard,rows,'splinter',wrap=True)
    for row,h in ((rows[-1],1.),(rows[0][::-1],-1.6)):
        tip = (x+u*wide*h,y+lift*h,z+v*deep*h)
        for i,p in enumerate(row):
            q = row[(i+1)%5]
            n = unit(cross(sub(q,p),sub(tip,p)))
            face = (p,q,tip)
            yard.face(BARE,[sub(t,yard.origin) for t in face],
                      (n,)*3,bedding(face,n,BARE.span),'splinter')


def tooth(yard, at, width, reach, phase, depth, lean, seed):
    """A facet of glacial rock, narrow at the tip and split down its face.

    The long joints run into the neighbouring bed. Finer offsets track the
    nearly horizontal bedding, so the two scales of fracture cross.
    """
    rng = Random(seed)
    x,y,z = at
    n = 14 if yard.draft else 21
    outline = []
    for i in range(n):
        a = phase - tau*(i+rng.uniform(-.31,.27))/n
        scale = rng.uniform(.811,1.24)
        u,v = width*cos(a)*scale, reach*sin(a)*scale
        fall = rng.uniform(.24,1.148)+.13*sin(3*a)
        outline.append((u+.37*v, v-.31*u, fall))
    # Distance below the leading corner, spread and horizontal setback.
    profile = ((25.6,2.38,1.),(19.8,2.635,.94),(15.1,2.18,.79),
               (11.8,1.69,.67),(9.7,1.82,.58),(7.81,1.474,.442),
               (6.134,1.576,.317),(4.78,1.359,.223),(3.277,1.087,.151),
               (2.53,1.127,.106),(1.72,.977,.054),(1.04,.94,.037),
               (.679,.882,.021),(.454,.812,.009),(.25,.958,0),
               (.094,.817,0),(.039,.636,0))
    rake = .37*sin(seed*.737)+.104
    front = .21*cos(seed*8.371)-.14
    rows = []
    for j,(d,s,offset) in enumerate(profile):
        if yard.draft and j in (1,3,5,7,9,10):
            continue
        kink = min(1,d*.903)
        ledge = .37*(1-kink)*max(0,sin(seed*8.33+phase))
        slant = sin(seed*6.86)*.51*min(1.81,d)
        row = []
        for u,v,cut in outline:
            bed = noise((x+u-z-v)/1.726, (y-d+.58*v)/1.101, 662)
            crack = noise((u-.61*v)/.38, (v-.79*d)/.731, seed)
            spread = s + .32*kink*bed + .134*crack + ledge
            dx = x + u*spread + lean[0]*offset + .281*kink*crack + slant*width
            dz = z + v*spread + lean[1]*offset - .194*kink*bed - slant*reach*.741
            crest = max(0,.248*depth*cut+rake*u+front*v+.094*crack)
            dy = y - d - depth*kink*cut - .163*bed*kink - ledge*cut - (1-kink)*crest
            row.append((dx,dy,dz))
        rows.append(row)
    stone(yard,rows,'springing rock',wrap=True,lip=True)
    for i,p in enumerate(rows[-1]):
        q = rows[-1][(i+1)%n]
        nrm = unit(cross(sub(q,p),sub(at,p)))
        face = (p,q,at)
        yard.face(BARE,[sub(v,yard.origin) for v in face],
                  (nrm,)*3,bedding(face,nrm,BARE.span),'springing rock')
    if seed%5 != 2:
        for _ in range(2 if yard.draft else 4):
            point = rng.choice(rng.choice(rows[-5:-1]))
            spall(yard,point,-.62+sin(seed*.27)*.42,.51,rng)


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
        ((24.512,.671,-10.963),.341,.309,-.517,1.015,(-1.741,-.893)),
        ((27.35,-4.717,-11.57),.692,.871,.094,1.12,(1.52,1.23)),
        ((24.964,-.631,-10.914),.263,.306,-.717,.864,(-.587,-.811)),
        ((25.076,-.57,-10.806),.247,.316,-.547,.831,(1.417,.711)),
        ((26.311,-2.951,-11.24),.474,.416,-.811,.916,(.92,.47)),
        ((27.012,-3.117,-11.583),.141,.163,-.519,.717,(-.315,-.41)),
        ((24.636,.303,-10.883),.097,.126,.974,.819,(-1.341,-.76)),
        ((26.095,-1.624,-10.865),.207,.193,-.34,.234,(.247,-.22)),
        ((25.617,-.862,-11.247),.281,.273,-.204,.442,(-.51,.71)),
        ((25.394,-1.021,-10.749),.181,.323,.431,.597,(.034,.3)),
        ((26.949,-3.524,-11.503),.294,.211,.305,.779,(-.74,-.2)),
        ((27.211,-4.062,-11.398),.428,.317,-.673,.894,(-.91,.54)),
        ((24.723,.429,-11.083),.199,.204,.697,.614,(.342,.74)),
        ((24.232,.177,-10.819),.17,.239,-.727,.534,(1.94,.97)),
        ((25.023,.278,-11.01),.132,.119,.783,.473,(-1.138,-.943)),
        ((25.184,-.117,-10.617),.103,.174,-.237,.547,(-.913,-1.34)),
        ((25.074,-.039,-10.769),.156,.116,-.413,.761,(-.789,-.863)),
    ]):
        tooth(yard,at,wide,long,angle,depth,lean,5318+j)
    # A tongue of limestone pushes across the gorge beneath the other
    # bridge. The middle of its face still carries a band of winter ice.
    yard.begin((37,-12,-23))
    for j,(at,wide,long,angle,depth,lean) in enumerate([
        ((32.653,-4.414,-15.796),1.472,.814,-.732,1.651,(2.11,-.72)),
        ((33.421,-4.021,-15.169),1.091,1.32,-.51,1.22,(.89,-1.92)),
        ((33.91,-3.486,-14.079),1.433,.811,.114,1.319,(-.61,-2.46)),
        ((34.431,-3.227,-13.21),1.196,.971,-.621,1.115,(-.92,-1.18)),
        ((32.114,-5.241,-15.46),.619,.44,.429,.923,(1.982,-1.32)),
        ((32.196,-4.658,-15.651),.493,.49,-.912,.717,(1.48,-1.06)),
        ((31.546,-5.33,-15.331),.393,.578,.122,.641,(2.244,-.97)),
        ((31.17,-5.717,-15.696),.497,.493,.241,.979,(1.721,-1.49)),
        ((33.861,-3.716,-14.891),.356,.431,-.31,.261,(.23,-.54)),
        ((46.01,-4.688,-36.937),1.286,1.179,.431,2.117,(.97,-2.32)),
        ((47.912,-4.149,-36.044),1.112,1.351,-.431,1.779,(.21,-.85)),
        ((48.723,-3.712,-36.318),.94,.796,.132,.962,(1.13,-1.64)),
        ((49.817,-4.353,-35.739),1.371,1.87,.691,1.761,(1.142,-1.72)),
        ((51.338,-3.471,-35.681),1.673,2.311,.312,1.577,(1.241,-1.34)),
        ((31.76,-3.817,-14.214),.796,.577,-.237,1.638,(1.745,-1.974)),
        ((31.96,-3.276,-14.413),.312,.272,.713,1.259,(1.13,-1.682)),
        ((31.274,-3.794,-14.812),.212,.347,-.236,.811,(.742,-1.21)),
        ((32.332,-3.426,-14.877),.352,.428,-.832,.917,(1.167,-1.18)),
        ((30.611,-4.817,-14.871),.263,.187,.412,.764,(1.132,-1.413)),
    ]):
        tooth(yard,at,wide,long,angle,depth,lean,6477+j)
