"""Traversal and contact volumes. Bounds are the visible inner faces, in metres."""

from dataclasses import dataclass, field
from math import cos, radians, sin

from . import joinery, site


def row(*values):
    return " ".join(f"{n:.9g}" for n in values)


@dataclass
class Terrain:
    floors: list = field(default_factory=list)
    crests: list = field(default_factory=list)
    obstacles: list = field(default_factory=list)
    rows: list = field(default_factory=lambda: ["value.unseen 0\n"])

    def box(self, at, size, material="stone", yaw=0, camera_only=False):
        if min(size) <= 0:
            raise ValueError(f"Bad solid at {at}")
        who = 50000 + len(self.rows)
        q = radians(yaw)/2
        self.rows.append(f"{who}.body static\n{who}.position {row(*at)}\n"
                         f"{who}.shape box {row(*size)}\n{who}.rotation 0 {sin(q):.9g} 0 {cos(q):.9g}\n"
                         f"{who}.opacity unseen\n")
        if not camera_only:
            self.obstacles.append(dict(body=who, material=material, x=at[0], z=at[2],
                                       rx=size[0]/2 if not yaw else max(size[0], size[2]),
                                       rz=size[2]/2 if not yaw else max(size[0], size[2])))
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
    t.floor(x, u, -13, k, h)
    t.wall(x-.3, u+.1, site.SOUTH-.141, site.SOUTH+.125, -.18, 3.73)
    t.wall(x-.877, x+.021, .37, b, -.21, 8.29)
    t.wall(x-1.6, joinery.PINTLE_X-.079, b, site.SOUTH, -.2, 6.71)
    t.wall(joinery.PINTLE_X-.076, joinery.PINTLE_X+.201,
           joinery.DOOR_Z-joinery.WIDTH, joinery.DOOR_Z+joinery.WIDTH, 0, joinery.HEIGHT, "wood")
    for i in range(5):
        z = 9.958+i*4.324
        t.wall(x-.71, x+.472, z-.322, z+.323, -.121, 3.827)
    # A low step on the coping remains visible to steel even when the
    # weapon clears the higher parapet above the next group of treads.
    def coping(n, s, y):
        t.wall(u-.341, u+.28, n, s, y-1.24, y+.809)
        t.crests.append(dict(x=u-.35,n=n,s=s,y=y+.836))

    coping(b, site.SOUTH, 0)
    for i in range(0,site.RISERS,4):
        coping(b-(i+4)*site.RUN, b-i*site.RUN, (i+3)*site.STEP)
    coping(-.4, k, h)
    t.wall(u-.548, u+.28, 16.262, 17.337, 0, 3.292)
    # The portal and passage are wide enough for a dodge on either side.
    for sign in (-1, 1):
        a,b = sorted((1.91*sign, u*sign))
        t.wall(a,b,-7.42,1.235,h-.6,h+5.388)
        a,b = sorted((2.72*sign, 3.92*sign))
        t.wall(a,b,1.236,1.577,h-.6,h+5.388)
        a,b = sorted(((u-.31)*sign, u*sign))
        t.wall(a,b,-13,-7.42,h-.3,h+1.182)
    t.wall(x,u,-13.21,-12.84,h-.3,h+1.18)
    return t
