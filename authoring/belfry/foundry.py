"""A continuous casting map following the actual inside and outside of the mould."""
from math import cos, dist, sin, sqrt, tau
from random import Random

from ..architecture.materials import _byte, _clamp, _noise, png
from ..architecture.space import seed_for
from .dimensions import BORE, SECTION, contact


def station(lengths, distance):
    for i, size in enumerate(lengths):
        if distance <= size:
            r, y = SECTION[i]
            dr, dy = SECTION[i+1]
            return i, r+(dr-r)*distance/size, y+(dy-y)*distance/size
        distance -= size
    return len(lengths)-1, *SECTION[-1]


def burnish(folder, seed, resolution):
    """Write tangent normals, albedo and packed ORM from one protected relief field."""
    n = resolution
    lengths = [dist(a,b) for a,b in zip(SECTION, SECTION[1:])]
    span = sum(lengths)
    # Match the lathe's per-feature phase and continuous one-turn chart.
    phase = Random(seed_for(seed, "shell/mould"))
    u0, v0 = phase.random(), phase.random()
    rng = Random(seed_for(seed, "foundry"))
    fog = _noise(n, rng, 7, 5)
    run = _noise(n, rng, 79, 8)
    oxide = _noise(n, rng, 32, 38)
    grit = _noise(n, rng, 162)
    flake = _noise(n, rng, 418)
    cast = _noise(n, rng, 93, 141)
    hammer = _noise(n, rng, 213, 171)
    a = [tau*((x+.5)/n-u0) for x in range(n)]
    lozenge = [abs(cos(u*18)) for u in a]
    wave = [sin(u*14)+.315*sin(42*u) for u in a]
    pipes = [abs(sin(u*44)) for u in a]
    swing = [cos(u)**2 for u in a]
    polish = [cos(u*2) for u in a]
    _, (_, contact_y) = contact()
    rgb, finish, h = bytearray(), bytearray(), bytearray()
    scale = []
    for row in range(n):
        k, radius, y = station(lengths, ((v0-(row+.5)/n)%1)*span)
        scale.append(max(.45, radius*tau))
        inner = k < len(BORE)-1
        lip = _clamp((-1.42-y)*10)
        rim = _clamp((-1.565-y)*38)
        shoulder = _clamp(1-abs(y+.721)*15)
        brush = sin(410*y)+.55*cos(762*y)
        shade = 1.-.39*_clamp((y+1.53)*1.8) if inner else 1.
        for x in range(n):
            i = row*n+x
            a1, b, c, d, e = fog[i], run[i], oxide[i], grit[i], flake[i]
            speck = rng.random()-.5
            # A die-cut diamond frieze, scalloped chase and short vertical
            # chasing on the crown. Each cut also traps patina.
            incision = gleam = 0.
            if inner:
                # The two nearly opposed clapper contacts gradually scour
                # an oval into the aged bronze along the actual impact line.
                gleam = _clamp(1.38 - 61*swing[x] - ((y-contact_y)*14)**2)
                mark = _clamp(1.2-abs(y+1.512+.009*wave[x])*248)
                incision = .46*mark
            elif -.685 < y < -.567:
                incision = _clamp(1.4-abs(abs(y+.624)-.032*lozenge[x])*312)
                gleam = .81*_clamp(1.-abs(abs(y+.624)-.039*lozenge[x])*350)
            elif -1.237 < y < -1.128:
                incision = _clamp(1.26-abs(y+1.181+.027*wave[x])*218)
                gleam = .72*_clamp(1.-abs(y+1.169+.027*wave[x])*243)
            elif -1.36 < y < -1.252 or -.55 < y < -.473:
                incision = .54*_clamp(1.-pipes[x]*5)*_clamp(1.-abs(y+(.514 if y>-.63 else 1.31))*23)
            pit = _clamp((d*.58+e*.72+.25*speck-.73)*4.)
            bruise = _clamp((.36-abs(hammer[i]+.16*cast[i]))*2.7)*lip
            rubbed = _clamp(gleam+.64*rim+.17*lip+.12*polish[x])
            stain = .48*a1+.31*b+.37*c+.22*d+.13*e
            green = _clamp((stain-.18+.32*shoulder+.31*incision+.13*pit)*2.29)*(1-rubbed)
            crust = _clamp((stain-.36+.1*d)*1.55)
            lumen = shade*(.97+.16*a1+.075*c+.082*d+.103*e+.185*speck+.025*brush-
                           .26*pit-.46*incision-.11*bruise+.13*rubbed)
            r = 171+44*rubbed
            g = 105+53*rubbed
            bl = 68+29*rubbed
            rgb.extend((_byte(lumen*(r+green*(47+43*crust-r))),
                        _byte(lumen*(g+green*(102+54*crust-g))),
                        _byte(lumen*(bl+green*(89+54*crust-bl)))))
            height = (.63+.052*c+.046*d+.031*e+.043*speck+.012*brush+.042*cast[i]+
                      .105*green-.23*pit-.39*incision-.188*bruise)
            h.append(_byte(255*height))
            rough = .359+.07*d+.083*e+.162*green+.147*incision+.131*pit-.13*rubbed
            metal = .963-.84*green-.162*incision-.259*pit
            finish.extend((0, _byte(255*rough), _byte(255*metal)))
    normal = bytearray()
    delta = n*.0046/(2*255)
    for y in range(n):
        start = y*n
        prev, following = ((y-1)%n)*n, ((y+1)%n)*n
        for x in range(n):
            i = start+x
            l,r,t,b = h[start+(x-1)%n], h[start+(x+1)%n], h[prev+x], h[following+x]
            dx, dy = delta*(l-r)/scale[y], delta*(b-t)/span
            unit = 127.5/sqrt(1+dx*dx+dy*dy)
            normal.extend((_byte(127.5+unit*dx),_byte(127.5+unit*dy),_byte(127.5+unit)))
            finish[3*i] = _byte(255/(1+delta*.22*max(0,l+r+t+b-4*h[i])))
    maps = {}
    for key, raster in (("normal",normal),("base",rgb),("finish",finish)):
        maps[key] = f"{key}.png"
        (folder/maps[key]).write_bytes(png(n,n,raster))
    return dict(slot=3, kind="maps", resolution=n, span=span, maps=maps)
