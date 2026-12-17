"""Paint the brass, cloisonné and captive light of Vesper's blue lamps.

Run with the same Python path as the other Keep material bakers. The game
build reads the three checked-in PNGs. One atlas serves all four metalwork models.
"""
from math import atan2, cos, exp, hypot, sin, tau
from pathlib import Path
from random import Random

from workshop import art
from keep_surface import clouds, maps


# Tiles are measured in quarters of the sheet. The narrow strips have padding
# for minification. Adjacent clock sectors share their first and last column.
TILES = {
    'fire': (0,0,2,2), 'feather': (2,0,1,2), 'voices': (3,0,1,1),
    'chimes': (3,1,1,.5), 'candle': (3.5,1.5,.25,.25), 'ember': (3.75,1.5,.25,.25),
    'ruby': (3,1.5,.5,.5), 'black': (3.5,1.75,.25,.25), 'wax': (3.75,1.75,.25,.25),
    'dial': (0,2,2,1), 'chapel': (2,2,1,1), 'stone': (3,2,1,1),
    'gold': (0,3,1,1), 'bronze': (1,3,1,1), 'steel': (2,3,1,1),
    'silver': (3,3,1,1),
}
# Base colour, roughness and fraction of bare metal.
FINISH = {
    'gold': ((228,171,87),88,206), 'bronze': ((167,96,55),105,183),
    'steel': ((52,63,76),91,175), 'silver': ((167,159,144),99,192),
    'black': ((25,24,29),151,25), 'stone': ((84,88,103),144,8),
    'wax': ((221,201,156),153,3), 'ruby': ((151,24,14),48,34),
}
SIZE = 640
EDGE = .036


def smooth(t):
    x = max(0.,min(1.,t))
    return x*x*(3-2*x)


def blend(a,b,t):
    return tuple(i+(j-i)*t for i,j in zip(a,b))


def fire(u,v,bend,grain):
    """Cold glass. Streaks follow a curling flame around the full circumference."""
    a = tau*u
    y = 1-v
    drift = .2*sin(9*y+1.5*cos(a))+.328*sin(5*y-1.6)+.08*bend
    s = a+drift+.11*sin(5*a+4*y)
    lane = .55*sin(6*s-2*y)+.29*sin(11*s+7*y)+.16*sin(24*s-2*y)
    plume = .53+.24*lane+.19*cos(3*s-4*y)+.11*bend+.03*grain
    contour = exp(-24*(lane-.44)**2)
    light = smooth(plume+.18-.49*y+.12*contour)
    seam = smooth(1-abs(sin(9*s+7*y))*4.3)
    core = smooth(1.37*light-.59+.18*lane+.28*seam)
    base = blend((22,49,135),(32,165,237),light)
    rgb = blend(base,(192,247,255),core**2)
    return rgb,.14*plume+.15*contour+.044*grain,52-24*light,14,119+92*light+26*core


def voices(u,v,cloud,grain):
    """Ten petals of red glass are held by lead and a fine brass wire."""
    x,y = 2*u-1,2*v-1
    r = hypot(x,y)
    sector = (atan2(x,y)/tau+.5)*10
    a = sector-round(sector)
    petal = hypot((r-.536)/.259,a/.406)
    bars = min(abs(r-.227),abs(r-.796),abs(r-.917),abs(petal-1)*.178)
    rim = smooth(45*(bars-.019))
    if r<.183:
        hue = (254,195,99)
    elif .8<r<.92 or petal<.581:
        hue = (255,139,56)
    else:
        hue = (228,62,38) if round(sector)%2 else (168,25,26)
    light = .81+.22*cloud+.15*grain
    color = blend((39,28,21),tuple(c*light for c in hue),rim)
    return color,.31*(1-rim)+.057*grain,64+49*(1-rim),86*(1-rim),154*rim


def ornament(tile,u,v,scar):
    """A brass wire separates the midnight enamel cells and catches the light."""
    x,y = 2*u-1,2*v-1
    if tile == 'dial':
        # Repeated divisions, a foliate hour mark and an uneven double fillet.
        half = abs((4*u+.5)%1-.5)
        tooth = max(half-.034,y+.34)
        rim = abs(abs(y)-.785)-.053
        cut = abs(abs(y)-.566)-.019
        wing = abs(abs(y)-.27*sin(tau*u)**2)-.044
        jewel = abs(2*x)+abs(y)-.376
        center = abs(jewel)-.08
        wire = min(tooth,rim,cut,wing,center)
        field = 'ruby' if jewel<0 else 'steel'
    elif tile == 'chapel':
        # A fine pair of trefoils either side of the pointed chapel door.
        a = abs(x)
        crown = .64*(a/.72)**1.39-.77
        inner = .55*(a/.49)**1.36-.539
        arc = abs(min(y-crown,.72-a))-.049
        bead = abs(min(y-inner,.49-a))-.027
        tear = abs(hypot(a-.2,y+.086)-.151)-.022
        seed = abs(hypot(x,y+.287)-.116)-.018
        stalk = abs(x)-.02 if y>-.184 else 1.
        wire = min(arc,bead,tear,seed,stalk,abs(abs(y)-.935)-.036)
        field = 'steel' if y>crown and a<.724 else 'black'
    else:
        # Convex rib, split vanes and a ruby eye in each bent feather.
        a = abs(x)
        shaft = a-.049
        rim = abs(a-.809)-.063
        vein = abs((v*8+.67*a+.1*a*a+.5)%1-.5)-.067
        eye = hypot(x*1.35,(y+.47)*1.71)
        wire = min(shaft,rim,vein) if eye>.54 else abs(eye-.401)-.096
        field = 'ruby' if eye<.355 else 'bronze'
    edge = smooth(.5-10*wire)
    tint = smooth(.59-11*wire-1.05*scar)
    return field,edge,tint


def samples(size):
    rng = Random(48926)
    tiles = [[None]*16 for _ in range(16)]
    for tag,(x,y,w,h) in TILES.items():
        for i in range(round(4*x),round(4*(x+w))):
            for j in range(round(4*y),round(4*(y+h))):
                tiles[j][i] = tag
    streams = (clouds(rng,size,k) for k in (7,23,71,179))
    for index,(cloud,bend,grain,fine) in enumerate(zip(*streams)):
        i,j = index%size,index//size
        tag = tiles[16*j//size][16*i//size]
        x,y,w,h = TILES[tag]
        u = ((4*(i+.5)/size-x)/w-EDGE)/(1-2*EDGE)
        v = ((4*(j+.5)/size-y)/h-EDGE)/(1-2*EDGE)
        if tag=='voices':
            yield voices(u,v,bend,grain)
            continue
        if tag=='fire':
            yield fire(u,v,bend,grain)
            continue
        if tag in ('candle','ember'):
            hot = smooth(.84-.41*v+.29*bend+.12*grain)
            base = (254,117,43) if tag=='candle' else (224,61,23)
            yield blend(base,(255,239,157),hot),.04*grain,52,9,147+89*hot
            continue
        if tag=='ruby':
            # Cabochon with a cut edge and a pale highlight high on the glaze.
            a,b = 2*u-1,2*v-1
            r = hypot(a,b)
            body = smooth(1.13-r+.17*grain)
            shine = smooth(1.18-5*hypot(a+.37,b+.41))
            light = smooth(1.18-3*hypot(a-.36,b-.35))
            yield (66+145*body+74*light+156*shine,10+18*body+56*light+204*shine,
                   7+12*body+21*light+194*shine),1.81*body,37+14*grain,32,0
            continue
        dust = rng.uniform(-1,1)
        wear = smooth(2.48*(.72*cloud+.54*bend+.34*grain+.25*fine-.37))
        rise = tint = 0.
        if tag=='chimes':
            # Three panels per quadrant. The first rib sits half a facet in.
            tag,u = 'chapel',((u-.0625)*3)%1.
        if tag in ('dial','chapel','feather'):
            tag,rise,tint = ornament(tag,u,v,wear)
        rgb,rough,metal = FINISH[tag]
        rgb = blend(rgb,FINISH['gold'][0],tint)
        rough += (90-rough)*tint
        metal += (207-metal)*tint
        d = .66*bend+.34*grain+.31*fine+.12*dust
        val = 14*d+6*cloud+4*dust
        relief = .063*d+.023*dust+.32*rise
        if tag=='stone':
            vein = smooth(1-11*abs(sin(19*(u+.74*v)+3*cloud+1.3*bend+.49*grain)))
            val += 11*grain+23*vein+14*cloud-24*wear
            relief += .16*grain+.063*fine-.117*vein
            rough += 33*grain-64*wear
        elif tag=='wax':
            val += 8*cos(64*u+bend)-46*smooth(.28-v+.37*bend)
            relief += .065*sin(31*u+cloud)
        elif tag in ('steel','silver','bronze','gold'):
            p = 137*u+4*bend+1.5*grain
            scratch = smooth(1.3-7*abs(sin(p+31*v)))*smooth(.33+cloud-grain)
            pit = smooth(4*(.58*fine+.51*grain+.46*dust-.68))
            oxide = (66,92,79) if tag in ('gold','bronze') else (119,65,41)
            rgb = blend(rgb,oxide,wear*(.82-.36*tint))
            val += 23*scratch-28*pit+3*sin(p)
            relief -= .121*scratch+.264*pit+.084*wear
            rough += 61*wear+39*pit-41*scratch+13*fine
            metal -= 94*wear+53*pit
        yield tuple(c+val for c in rgb),relief,rough,metal,0


if __name__=='__main__':
    art.MODELS = Path(__file__).parent
    maps('vigil',samples(SIZE),SIZE)
