"""Saltwake survey, in metres. North looks along -Z. Every deck has one plane.

This file controls both the physical footing and the visual construction.
The wall runs are cut at every opening. Landing edges carry the exact same
elevation as the end of the stairs, including the two layers above the yard.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
import json
from pathlib import Path


@dataclass(frozen=True)
class Deck:
    name: str
    x0: float
    z0: float
    x1: float
    z1: float
    y0: float     # northwest
    y1: float | None = None  # southeast, optional on flat surfaces
    axis: str = "z"

    def height(self, x, z):
        if self.y1 is None:
            return self.y0
        t = ((x-self.x0)/(self.x1-self.x0) if self.axis == "x"
             else (z-self.z0)/(self.z1-self.z0))
        return self.y0 + (self.y1 - self.y0)*t

    def floor(self):
        return [self.x0,self.z0,self.x1,self.z1,
                self.height(self.x0,self.z1),self.height(self.x1,self.z1),
                self.height(self.x0,self.z0),self.height(self.x1,self.z0)]


DECKS = [
    Deck("wreck", -4.75,94,4.75,110,2),
    Deck("plank", -2.4,88,2.4,94,0,2),
    Deck("beach", -14,64,14,88,0),
    Deck("relic_steps", -20,66,-14,72,1,0,"x"),
    Deck("reliquary", -34,60,-20,78,1),
    Deck("salt_steps", -4,52,4,64,4,0),
    Deck("yard", -13,26,10,52,4),
    Deck("smithy", -23,34,-13,42,4),
    Deck("forge_steps", -37,34,-23,42,9,4,"x"),
    Deck("forge", -45,24,-37,52,9),
    Deck("narthex", -5,12,5,26,4),
    Deck("arcade", 5,15,32,23,4),
    Deck("cistern", 32,10,58,29,4),
    Deck("cloister_steps", 42,-6,50,10,10,4),
    Deck("cloister", 33,-32,59,-6,10),
    Deck("ward_steps", -4,-2,4,12,10,4),
    Deck("leap", -10,-14,4,-2,10),
    Deck("landing", 11,-16,31,6,10),
    Deck("east_wall", 26,6,34,54,10),
    Deck("shortcut_steps", 10,34,26,40,4,10,"x"),
    Deck("watch_steps", 4,46,26,54,20,10,"x"),
    Deck("lookout", -7,46,4,58,20),
    Deck("procession", -5,28,1,46,21,20),
    Deck("duel", -11,10,7,28,21),
    Deck("heart_bridge", -5,-19,1,10,23,21),
    Deck("chapel", -10,-39,10,-19,23),
    Deck("arena", -13,-65,13,-39,23),
    # Append the new western terraces so the earlier deck numbers are stable.
    Deck("forge_hammer", -61,24,-50,52,11.1),
    Deck("forge_north", -50,24,-45,30,11.1,9,"x"),
    Deck("forge_centre", -50,35,-45,41,11.1,9,"x"),
    Deck("forge_south", -50,46,-45,52,11.1,9,"x"),
]
BY_NAME = {d.name:d for d in DECKS}
PLACES = {
    "wreck":[0,2,104],
    "rest":[-8,4,46],
    "relic":[-30,1,69],
    "forge":[-56,11.1,38],
    "cloister":[46,10,-26],
    "ring_w":[3.2,14.2,-8],
    "ring_e":[11.8,14.2,-8],
    "land_w":[2,10,-8],
    "land_e":[14,10,-8],
    "shortcut":[27,10,37],
    "lookout":[0,20,54],
    "high":[-7,23,-32],
    "ora":[0,23,-55],
    "quench":[-4,23,-62],
    "break":[4,23,-62],
}

FOUNDRY_BANKS=("forge_hammer","forge_north","forge_centre","forge_south")
POOL=(46,10,-15.2,3.45)
BAYS=[
    (51.08,-7.81),(53.95,-14.53),(53.95,-22.93),(51.92,-27.17),
    (40.08,-27.17),(38.05,-22.93),(38.05,-14.53),(40.92,-7.81),
]
FEATURES={
    "pool":POOL,
    "pourers":[(-47.5,9,z) for z in (32.5,43.5)],
    "furnaces":[(-60.99,11.1,z) for z in (33,43)],
    "cloisterBays":[(x,10,z) for x,z in BAYS],
}


GATES = {
    "ward": {"wall":[-4,11.8,4,12.2,4,9], "parts":[[10030,0,6,0]]},
    "shortcut": {"wall":[9.8,34,10.2,40,4,9], "parts":[[10031,0,6,0]]},
    "arena": {"wall":[-4,-39.2,4,-38.8,23,29], "parts":[[10032,0,7,0]]},
}
MOTION = {
    "fire_seal":[[10060,0,6,0]],
    "rain_seal":[[10061,0,6,0]],
    "flood":[[10041,0,0.5,0],[10051,0,4.58,0],[10052,0,4.58,0],[10053,0,.5,0]],
    "break":[[10042,0,8,0],[10054,0,.81,0]],
    "quench":[],
    "surge":[[10055,31.2,15.2,-23.4],[10058,31.2,11.58,-23.4],[10059,31.2,18.16,-23.4]],
    "blue_handle":[[10056,0,0,0]],
    "gold_handle":[[10057,0,0,0]],
    "relic":[[10043,0,-12,0]],
    "forge":[[10044,0,1.15,0]],
    "cloister":[[10045,0,1.15,0]]
}

# Boundary treatments by room and wall. A low stone cap denotes a view.
# The path remains continuous, including where a bridge passes above it.
SIDES = {
    "wreck":"ship", "plank":"rope", "beach":"surf",
    "relic_steps":"crypt", "reliquary":"crypt", "salt_steps":"stair",
    "yard":"keep", "smithy":"keep", "forge_steps":"stair", "forge":"iron",
    "narthex":"keep", "arcade":"vault", "cistern":"vault",
    "cloister_steps":"stair", "cloister":"pool", "ward_steps":"stair",
    "leap":"rail", "landing":"rail", "east_wall":"rail",
    "shortcut_steps":"stair", "watch_steps":"stair", "lookout":"rail",
    "procession":"rail", "duel":"rail", "heart_bridge":"rail",
    "chapel":"chapel", "arena":"heart",
}
H = {"ship":1,"rope":.6,"surf":.55,"crypt":7,"stair":.92,"keep":9,
     "iron":13,"vault":5,"pool":9.5,"rail":1.08,"view":.36,"chapel":11,"heart":19}
W = {"ship":.25,"rope":.14,"surf":.45,"crypt":1.0,"stair":.57,"keep":1.35,
     "iron":1.34,"vault":.84,"pool":1,"rail":.54,"view":.55,"chapel":1.12,"heart":2}


@dataclass(frozen=True)
class Wall:
    deck: Deck
    side: str
    at: float
    lo: float
    hi: float
    kind: str

    @property
    def horizontal(self):
        return self.side in "ns"

    @property
    def outward(self):
        return 1 if self.side in "se" else -1

    def xz(self,t,inset=0):
        c = self.at - self.outward*inset
        return (t,c) if self.horizontal else (c,t)

    def p(self,t,inset=0,dy=0):
        x,z=self.xz(t,inset)
        return (x,self.deck.height(x,z)+dy,z)

    def bounds(self):
        a,b = self.xz(self.lo)
        c,d = self.xz(self.hi,-W[self.kind])
        h1,h2 = self.deck.height(a,b),self.deck.height(c,d)
        return [min(a,c),min(b,d),max(a,c),max(b,d),
                min(h1,h2)-.7,max(h1,h2)+H[self.kind]]

    def parts(self):
        # Gaps make the hook arches and corresponding landing ledges.
        if self.deck.name=="lookout" and self.side=="s":
            yield Wall(self.deck,self.side,self.at,self.lo,-3.85,self.kind)
            yield Wall(self.deck,self.side,self.at,-3.85,2.1,"view")
            yield Wall(self.deck,self.side,self.at,2.1,self.hi,self.kind)
        elif (self.deck.name,self.side) in (("leap","e"),("landing","w")):
            yield Wall(self.deck,self.side,self.at,self.lo,-11,self.kind)
            yield Wall(self.deck,self.side,self.at,-5,self.hi,self.kind)
        else:
            yield self


def edges(d):
    yield "n", d.z0,d.x0,d.x1
    yield "s", d.z1,d.x0,d.x1
    yield "e", d.x1,d.z0,d.z1
    yield "w", d.x0,d.z0,d.z1


def boundaries():
    # Keep one exterior wall around the whole foundry. The two trench
    # enclosures inside the hall have their own inclined rails and blockers.
    shell=[(Deck("forge",-61,24,-37,52,9) if d.name=="forge" else d)
           for d in DECKS if d.name not in FOUNDRY_BANKS]
    for d in shell:
        for side,at,start,end in edges(d):
            opposite={"n":"s","s":"n","e":"w","w":"e"}[side]
            spans=[(start,end)]
            for neighbor in shell:
                if d == neighbor:
                    continue
                for s,c,a,b in edges(neighbor):
                    if s != opposite or c != at or a >= end or b <= start:
                        continue
                    mid=(max(start,a)+min(end,b))*.5
                    xz = (mid,at) if side in "ns" else (at,mid)
                    if abs(d.height(*xz)-neighbor.height(*xz)) > .01:
                        continue
                    spans=[pair for lo,hi in spans
                           for pair in ((lo,min(hi,a)),(max(lo,b),hi))
                           if pair[0]<pair[1]]
            kind=SIDES[d.name]
            for a,b in spans:
                yield from Wall(d,side,at,a,b,kind).parts()


WALLS = list(boundaries())
# The tops of the following solids must stay above the gallery camera and
# below the path above. They never enter the walkable portions of either.
OVERHEAD = [
    [-34,60,-14,78,7.65,8.35],        # vaulted reliquary
    [5,15,32,23,8.7,9.3],             # undercroft
    [32,10,58,29,8.7,9.3],
    [26,6,34,54,9.3,9.95],            # east wall above the undercroft
    [-7,46,4,58,18.55,19.92],         # lookout
    [-5,28,1,46,18.6,19.94],
    [-11,10,7,28,19.75,20.95],
    [-5,-19,1,10,19.75,20.95],
    [-13,-65,13,-39,41,43],
    [-10,-39,10,-19,33,35],
]
# Pillars give the blade, chain and eye a common blocking surface.
PILLARS = [
    *((x,y,z,.86,22-y) for x,y in ((-57.5,11.1),(-40.5,9)) for z in (28,48)),
    *((x,4,z,.7,4.7) for x in (37,54) for z in (13,26)),
    *((x,10,z,.51,10.8) for x,z in BAYS),
    *((x,23,z,.86,11) for x in (-8,8) for z in (-22,-36)),
    *((x,23,z,1.48,19) for x in (-11,11) for z in (-63,-41)),
    *((x,10,z,.62,5.75) for x in (3.2,11.8) for z in (-11.55,-4.45)),
]
HARD = [
    [-5.91,51.68,-4,52.96,4,13], [4,51.68,5.91,52.96,4,13],
    [-4,51.56,4,53.47,8.34,13.24],
    [4.21,62.43,6.13,64.12,0,2.59], [-6.13,62.43,-4.21,64.12,0,2.59],
    [57.47,16.98,58,22.03,4,8.7],
    [40.82,10,42,10.73,4,8.7], [50,10,51.18,10.73,4,8.7],
    [33,-7.21,42,-6,10,18], [50,-7.21,59,-6,10,18],
    [33,-32,59,-31.46,10,22],
    [4.42,14.01,5.68,15,4,12], [4.42,23,5.68,23.99,4,12],
    [-61,30.77,-60.16,35.27,9,18], [-61,40.77,-60.16,45.27,9,18],
    [-13.48,33.2,-12.39,34,4,9], [-13.48,42,-12.39,42.84,4,9],
    [-37.99,33.1,-36.92,34,9,14], [-37.99,42,-36.92,42.91,9,14],
    *([x-.481,z-1.727,x+.481,z+1.727,10,15] for x in (33.48,58.52) for z in (-14.5,-23.5)),
    [-23,34,-13,42,8.36,9.01],
    [-14.45,65.16,-13.21,66,0,7.2], [-14.45,72,-13.21,72.84,0,7.2],
    [-20.72,65.21,-19.67,66,1,7.2], [-20.72,72,-19.67,72.79,1,7.2],
    [-5.79,-19.61,-5,-18.14,23,29], [1,-19.61,1.79,-18.14,23,29],
    [-34,60,-33.68,78,1,7.2], [-34,60,-20,60.29,1,7.2], [-34,77.71,-20,78,1,7.2],
    [-9.43,-65,9.43,-63.58,23,41],
    [-9.52,-40.04,-4,-39,23,31], [4,-40.04,9.52,-39,23,31],
    *([x-.406,z-1.646,x+.406,z+1.646,23,29] for x in (-12.59,12.59) for z in (-47,-57)),
    [-4.75,108.81,-2.61,110,1.9,3.8],
    [-4.75,94,-4.31,110,1.95,2.88],
    [4.31,94,4.75,110,1.95,2.88],
    [-4.17,94,-3.59,94.82,1.95,3.27],
    [3.59,94,4.17,94.82,1.95,3.27],
    [9.07,32.76,10.98,34,4,11.02],
    [9.07,40,10.98,41.24,4,11.02],
    [-5,11.03,-4,12.97,4,11.02],
    [4,11.03,5,12.97,4,11.02],
    [-5,-40.17,-4,-37.83,23,30.05],
    [4,-40.17,5,-37.83,23,30.05],
    [-10,-39.5,-4,-38.5,22,34], [4,-39.5,10,-38.5,22,34],
    [-4,-39.5,4,-38.5,29.3,34],
    [-4,11.5,4,12.5,9.4,15],
    [9.5,34,10.5,40,9.4,15],
    [2.77,-11.2,3.63,-4.8,14.0,16.9],
    [11.37,-11.2,12.23,-4.8,14.0,16.9],
]
FURNITURE = {
    "rest": (.89,.82,2.91), "high": (.89,.82,2.91),
    "relic": (.7,.88,2.96), "forge": (1.3,1.75,5.8),
    "cloister": (1.75,1.3,5.8), "shortcut": (.57,.74,1.61),
    "quench": (.76,.76,2.79), "break": (.76,.76,2.79),
}


WALK_POSTS=((25.56,1),(34.43,-1))
WALK_BAYS=(8.1,22.72,31.43,44.88)
WALK_WINCH=(25.73,10,33.571)


def district_walls():
    # The rail stops at the waist. Survey the lamps and hoist above it
    # without narrowing the walk or the mouth of the shortcut stairs.
    east=BY_NAME["east_wall"]
    for x,_ in WALK_POSTS:
        for z in WALK_BAYS:
            yield [x-.43,z-.46,x+.43,z+.46,east.y0+H["rail"],east.y0+4.43]
    x,y,z=WALK_WINCH
    yield [x-.31,z-.63,east.x0,BY_NAME["shortcut_steps"].z0,y+H["rail"],y+3.47]
    # Follow the stair height to avoid an invisible high barrier at the lip.
    for cx,y,cz in FEATURES["pourers"]:
        for i in range(5):
            x=-50+i
            yield [x,cz-2.5,x+1,cz+2.5,8.35,12.12-i*.42]
        yield [cx-1.42,cz-1.33,cx+1.42,cz+1.33,9,20.86]
    # The low pool lip and tall fountain block different sightlines.
    x,y,z,r=POOL
    for i in range(12):
        h=r*(i+1)/12
        w=sqrt(max(0,r*r-(h-r/24)**2))
        yield [x-w,z-h,x+w,z+h,9.96,10.72]
    yield [x-1.09,z-1.09,x+1.09,z+1.09,10.52,12.51]
    # Solid corner chapels retreat from the outer ambulatory.
    rad=5.8
    for sx in (-1,1):
        for sz in (-1,1):
            for i in range(7):
                t=(i+1)*rad/7
                d=rad-sqrt(rad*rad-(t-rad/14)**2)
                x=46+sx*13
                z=-19+sz*13
                a,b=x-sx*d,z-sz*(rad-t+rad/7)
                yield [min(a,x),min(b,z),max(a,x),max(b,z),9.9,19.5]


BRIDGES=("procession","heart_bridge")
DAIS_PIERS=(14.407,23.593)
TURRET_RADIUS=1.321


def dais_edge(s):
    return -2+s*9.39


def turret(s,t):
    return dais_edge(s)+s*.527,19+t*9.921


def bridge_posts(d,s):
    return -2+s*3.336,[d.z0+.41+(d.z1-d.z0-.82)*i/4 for i in range(5)]


def bridge_stone():
    # The rail ends at waist height. Its lantern posts, piers and four
    # corner towers continue high enough to hide a fighter from the lens.
    for s in (-1,1):
        x=dais_edge(s)
        for z in DAIS_PIERS:
            yield [x-.53,z-.53,x+.53,z+.53,21,26]
        for t in (-1,1):
            u,z=turret(s,t)
            r=TURRET_RADIUS
            yield [u-r,z-r,u+r,z+r,18.16,24.01]
        for name in BRIDGES:
            d=BY_NAME[name]
            x,zz=bridge_posts(d,s)
            for i,z in enumerate(zz):
                y=d.height(x,z)
                # The cap hangs 7 cm over the rail. Use the flush shaft
                # for movement so a coat cannot catch on every joint.
                yield [x-.336,z-.41,x+.336,z+.41,y+.23,y+1.95]
                if i%2==1:
                    yield [x-.22,z-.22,x+.22,z+.22,y+1.95,y+2.86]


def blockers():
    for wall in WALLS:
        yield wall.bounds()
    yield from OVERHEAD
    yield from HARD
    yield from bridge_stone()
    yield from district_walls()
    for x,y,z,r,h in PILLARS:
        yield [x-r,z-r,x+r,z+r,y,y+h]
    for name,(w,d,h) in FURNITURE.items():
        x,y,z=PLACES[name]
        yield [x-w,z-d,x+w,z+d,y,y+h]


def route():
    return {
        "floors":[d.floor() for d in DECKS],
        "walls":list(blockers()),
        "gates":GATES,
        "motion":MOTION,
        "places":PLACES,
        "features":FEATURES,
        "names":[d.name for d in DECKS],
    }


def save(path):
    Path(path).write_text(json.dumps(route(),indent=2)+"\n")


if __name__ == "__main__":
    import sys
    save(sys.argv[1])
