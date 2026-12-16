"""Bake the ledger floor of the Reliquary, in six-metre bays."""
from math import atan2, cos, floor, hypot, pi, sin, tau
from pathlib import Path
from random import Random

from workshop import art
from keep_surface import maps, noise


SIDE = 640


def smooth(a):
    t = min(1., max(0., a))
    return t*t*(3-2*t)


def transmission(x, y, blue, grain):
    """Paired lancets, ferramenta and the round light projected obliquely."""
    red = (213,65,41)
    amber = (222,149,67)
    ice = (62,157,225)
    centre = ice if blue else red
    u = abs(x)-1.034
    if y>7.53 and abs(x)<1.36:
        r = hypot(x,y-8.793)
        angle = atan2(x,y-8.793)
        aperture = smooth((1.19-r)*3.3+.36)
        radial = smooth(abs(sin(angle*4))*r*3.1)
        rim = smooth(abs(r-.76)*7.)
        pane = amber if r<.42 or abs(r-.95)<.1 else centre
        return pane, .68*aperture*(.18+.82*radial)*(.34+.66*rim)
    half = .782
    arch = max(0,y-6.449)
    edge = 1.544-hypot(arch,.762+abs(u))
    aperture = smooth((edge+.073)*4.4)*smooth((y-1.42)*2.1)
    if not aperture:
        return centre, 0
    p,q = (u+half)/1.564,(y-1.535)/6.259
    a,b = 5*p+9*q, 5*p-9*q
    seam = min(abs((a+.5)%1-.5),abs((b+.5)%1-.5))
    bar = min(abs(y-t) for t in (3.143,4.76,6.256))
    lead = (.64+.36*smooth(seam*3.6))*(.2+.8*smooth(abs(u)*7.6))*(.31+.69*smooth(bar*5.2))
    tile = sin(12.09*(floor(a)+floor(b))+34.7*(floor(a)-floor(b)))
    if abs(u)>.548:
        pane = amber if blue else ice
    elif tile>.79 or abs(abs(u)-.121-.094*sin(5*pi*q))<.035:
        pane = amber
    else:
        pane = centre
    return pane, aperture*lead*(.86+.16*tile+.074*grain)


def ledger():
    """Limestone ledgers with inlaid corners, bruised edges and worn centres."""
    rng = Random(9118)
    bays = []
    for _ in range(4):
        rows = []
        for j in range(6):
            row = []
            offset = 0
            for units in rng.choice(((2,2,2,2),(1,2,2,2,1),(3,2,1,2),(1,3,2,2),(2,1,3,2))):
                end = offset+units*.75
                tone = rng.uniform(-17,16)
                if units==1:
                    tone-=24
                row.append((offset,end,tone,rng.random()*tau,rng.uniform(-1,1)))
                offset = end
            rows.append(row)
        bays.append(rows)

    for i,(large,cloud,grain,fine) in enumerate(noise(rng,2*SIDE)):
        x,y = i%(2*SIDE),i//(2*SIDE)
        bay = x//SIDE+2*(y//SIDE)
        u,v = (x%SIDE+.5)*6/SIDE, (y%SIDE+.5)*6/SIDE
        for lo,hi,tone,a,slope in bays[bay][int(v)]:
            if u<hi:
                break
        dx,dy = min(u-lo,hi-u), .5-abs(v%1-.5)
        corner = dx+dy
        fleck = rng.uniform(-1,1)
        chip = max(0., .62*grain+.39*fine+.111*fleck-.27)
        edge = min(dx,dy,corner-.037)+.004*grain-.084*chip*chip+.002*fleck
        bevel = smooth((edge-.004)*43)
        occlusion = 1-smooth(edge*22)
        # Mineral bands vary independently between stones. Forked fractures
        # run into an occasional joint, catching water before the polished face.
        local = (u-.5*(lo+hi))*cos(a)+(v%1-.5)*sin(a)
        warp = 3.04*local+.61*large+.139*cloud+.048*grain+.014*fine
        vein = smooth((.195-abs(sin(warp)))*5.1)
        crack = smooth((.029-abs(sin(warp+.934)))*38)*smooth((slope-.52)*7)
        water = smooth(.33+.61*large+.24*cloud+.13*grain)
        ledge = .51*slope+.34*cloud+.22*fine
        cut = metal = 0
        if slope>.3 and hi-lo>1:
            cut = smooth((.014-abs(min(dx,dy,corner-.147)-.087))*108)*smooth(.82+ledge)
            if corner<.21:
                metal = smooth((.042-abs(dx-.091)-abs(dy-.091))*76)*smooth(.82-ledge)
        polish = smooth(.63+ledge-.45*occlusion)
        sediment = 7.6*large+9.1*cloud+7.5*grain+6*fine+6*fleck
        value = (121+tone+sediment-10*water+vein*(8+13*cloud)-crack*43
                 +slope*local*8-occlusion*55-cut*42)
        tint = 1.3+6*large+tone*.26
        base = (value+3+tint+61*metal, value+12*metal, value-4-tint-52*metal)
        height = (1.116*bevel+.179*cloud+.128*grain+.061*fine+.041*fleck
                  +bevel*(.437*slope*local+.053*vein)-crack*.36-cut*.17+.074*metal)
        rough = 199+26*occlusion-28*water-27*polish+18*grain+10*fine-23*metal
        mask = 0
        if bay>=2:
            rise = 1.934*u-.576
            across = v-3+(u-3)*(.246 if bay==2 else -.207)
            pane, strength = transmission(across+.084*grain,rise+.103*grain,bay==3,fine)
            beam = min(.928,strength*(.74+.28*cloud+.31*large+.079*fine))
            if beam>0:
                mask = 135*beam*bevel
                tint = (.46+.0047*value)*beam
                base = tuple(k*(1-.57*beam)+tint*.697*p for k,p in zip(base,pane))
        yield base,height,rough,13+172*metal,mask


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('sanctuary',ledger(),2*SIDE)
