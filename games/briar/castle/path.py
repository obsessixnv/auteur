"""Traversal and contact volumes. Bounds are the visible inner faces, in metres."""

from dataclasses import dataclass, field
from math import atan, cos, degrees, radians, sin

from . import figures, joinery, site


def row(*values):
    return " ".join(f"{n:.9g}" for n in values)


@dataclass
class Terrain:
    floors: list = field(default_factory=list)
    crests: list = field(default_factory=list)
    obstacles: list = field(default_factory=list)
    rows: list = field(default_factory=lambda: ["value.unseen 0\n"])

    # Each part has one parent, even when it is carried by a moving hinge.
    assemblies: list = field(default_factory=list)
    parents: dict = field(default_factory=dict)
    receivers: set = field(default_factory=lambda: {"walk", "guard"})
    lights: list = field(default_factory=list)
    plants: list = field(default_factory=list)
    named: dict = field(default_factory=dict)

    def geometry(self, name, items, *, at=(0,0,0), parent=None, receives=False):
        if not items:
            return
        start = 60000+len(self.assemblies)*512
        self.assemblies.append(dict(name=name, id=start, material="bed", at=at, items=items))
        if parent:
            self.parents[start] = parent
        if receives:
            self.receivers.add(name)

    def mark(self, name, at, **data):
        if name in self.named:
            raise ValueError(f"{name} already placed")
        self.named[name] = dict(at=at, **data)

    def controls(self):
        return dict(floors=self.floors, crests=self.crests, obstacles=self.obstacles, named=self.named)

    def hook(self, at, label=None, **data):
        """A socket for movable decoration, with no collision or hit target."""
        who = 50000 + len(self.rows)
        self.rows.append(f"{who}.body static\n{who}.position {row(*at)}\n"
                         f"{who}.shape ball .01\n{who}.collision off\n{who}.opacity unseen\n")
        if label:
            self.mark(label,at,body=who,**data)
        return who

    def light(self, at, rgb, power, reach, label=None):
        who = 8100+len(self.lights)
        if who >= 8800:
            raise ValueError("Exceeded the court lamps")
        self.lights.append(f"{who}.body static\n{who}.position {row(*at)}\n"
                           f"{who}.shape ball .01\n{who}.collision off\n{who}.opacity unseen\n"
                           f"{who}.light {row(*rgb)} {power} {reach}\n")
        if label:
            self.mark(label,at,body=who)
        return who

    def box(self, at, size, material="stone", yaw=0, camera_only=False, *, pitch=0):
        if min(size) <= 0:
            raise ValueError(f"Bad solid at {at}")
        who = 50000 + len(self.rows)
        q = radians(yaw)/2
        pitch = radians(pitch)
        if pitch and yaw:
            raise ValueError("A box can pitch or yaw")
        spin = (f"{sin(pitch/2):.9g} 0 0 {cos(pitch/2):.9g}" if pitch else
                f"0 {sin(q):.9g} 0 {cos(q):.9g}")
        self.rows.append(f"{who}.body static\n{who}.position {row(*at)}\n"
                         f"{who}.shape box {row(*size)}\n{who}.rotation {spin}\n"
                         f"{who}.opacity unseen\n")
        if not camera_only:
            self.obstacles.append(dict(body=who, material=material, x=at[0], z=at[2],
                                       rx=size[0]/2 if not yaw else max(size[0], size[2]),
                                       rz=(size[2]*abs(cos(pitch))+size[1]*abs(sin(pitch)))/2
                                       if not yaw else max(size[0], size[2])))
        return who

    def wall(self, west, east, north, south, bottom, top, material="stone"):
        return self.box(((west+east)/2, (bottom+top)/2, (north+south)/2),
                        (east-west, top-bottom, south-north), material)

    def floor(self, west, east, north, south, level):
        self.floors.append(dict(w=west, e=east, n=north, s=south, y=level))
        # Under the actual paving. Camera probe rays can strike from below,
        # while in combat only the soles and body root ride these planes.
        self.box(((west+east)/2, level-.117, (north+south)/2),
                 (east-west, .17, south-north), camera_only=True)


def entrance():
    t = Terrain()
    x, u = site.LEFT, site.RIGHT
    h, k, b = site.LANDING, site.HEAD, site.FOOT
    t.floor(x-.78, u, b, site.SOUTH, 0)
    for i in range(site.RISERS):
        near = b-i*site.RUN
        top = (i+1)*site.STEP
        t.floor(x, u, near-site.RUN, near, top)
    t.floor(x, u, site.COURT_FOOT, k, h)
    t.wall(x-.3, u+.1, site.SOUTH-.141, site.SOUTH+.125, -.18, 3.73)
    t.wall(x-.877, x+.021, .37, b, -.21, 8.29)
    # Each leaf has a travelling box on its pintle. Leave the aperture
    # through the old arcade open up to the head of the frame.
    north,south = joinery.DOOR_Z-joinery.WIDTH,joinery.DOOR_Z+joinery.WIDTH
    t.wall(x-1.6,joinery.PINTLE_X-.079,b,north,-.2,6.71)
    t.wall(x-1.6,joinery.PINTLE_X-.079,south,site.SOUTH,-.2,6.71)
    t.wall(x-1.6,joinery.PINTLE_X,north,south,joinery.HEIGHT,6.71)
    for i in range(5):
        z = 9.958+i*4.324
        t.wall(x-.71, x+.472, z-.322, z+.323, -.121, 3.827)
    # Blades strike each level cap at its own height. The camera gets
    # another finger of clearance to see over the edge.
    def coping(n, s, y):
        t.wall(u-.341, u+.28, n, s, y-1.24, y+.809)
        t.crests.append(dict(x=u-.35,n=n,s=s,y=y+.836,rise=0))

    for north, south, height in site.ledges():
        coping(north,south,height-.827)
    # Each half has a projecting cap and a narrower wall below it.
    # Measure depths vertically from the cap line. The toe extends
    # beneath the flat parapet so the sloping faces meet the end wall.
    angle = atan(site.STEP/site.RUN)
    sn, cs = sin(angle), cos(angle)
    height = site.COPING[0][1]
    for top, bottom, inside in ((.013,.253,.352),(.251,1.94,.317)):
        depth = (bottom-top)*cs
        setback = (bottom+top)*.5*cs
        middle = (b+k)*.5
        for north, south in ((k+top*sn*cs,middle+.001), (middle-.001,b+bottom*sn*cs)):
            z = (north+south)*.5
            y = height+(b-z)*site.STEP/site.RUN
            t.box((u, y-setback*cs, z-setback*sn),
                  (2*inside,depth,(south-north)/cs), pitch=degrees(angle))
    t.crests.append(dict(x=u-.35,n=k,s=b,y=height+.009,rise=h))
    coping(-.4, k, h)
    x, y, z = figures.ORRIS
    size = figures.ICON
    t.wall(x-.683*size,x+.677*size,z-.612*size,z+.749*size,0,y+2.403*size)
    a, _, c = figures.reliquary_light()
    t.mark("porch_lamp", joinery.LAMPS[0])
    t.mark("orris", figures.seat(1.13,.402), foot=(a,0,c))
    # The portal and passage are wide enough for a dodge on either side.
    for sign in (-1, 1):
        a,b = sorted((1.91*sign, u*sign))
        t.wall(a,b,-7.42,1.235,h-.6,h+5.388)
        a,b = sorted((2.72*sign, 3.92*sign))
        t.wall(a,b,1.236,1.577,h-.6,h+5.388)
        a,b = sorted(((u-.31)*sign, u*sign))
        t.wall(a,b,site.COURT_FOOT,-7.42,h-.3,h+1.182)
    return t
