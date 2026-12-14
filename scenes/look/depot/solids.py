"""Centred metre-scale parts for a depot prop. Y is up, Z faces the visitor."""
from dataclasses import dataclass
from math import cos, sin, tau, pi, hypot
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "semi-realistic"))
from forms import add, sub, mul, cross, norm, product, rotate, turn_x, turn_y, turn_z, vec

FINISH = ("wood", "red", "blue", "gold", "cream", "black")
AXES = ((1,0,0), (0,1,0), (0,0,1))


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def normal(t):
    a,b,c = t
    return norm(cross(sub(b,a), sub(c,a)))


def bounds(vertices):
    coords = list(zip(*vertices))
    return tuple(map(min,coords)), tuple(map(max,coords))


@dataclass
class Part:
    finish: str
    triangles: list
    smooth: bool
    limits: tuple
    kind: str


def sweep(rings, closed=False):
    """Connect parallel loops and poles. Wind both caps outward."""
    for a,b in zip(rings,rings[1:] + (rings[:1] if closed else [])):
        for j in range(max(len(a),len(b))):
            if len(a)==1:
                yield a[0], b[j], b[j-1]
            elif len(b)==1:
                yield a[j-1], a[j], b[0]
            else:
                yield a[j-1], a[j], b[j], b[j-1]


def cut(points):
    """Ear clipping for simple 2D silhouettes."""
    def turn(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    def inside(a,b,c,p):
        return min(turn(a,b,p),turn(b,c,p),turn(c,a,p)) >= -1e-14
    ring = list(range(len(points)))
    while len(ring)>2:
        for i,k in enumerate(ring):
            ear = (ring[i-2], ring[i-1], k)
            a,b,c = (points[t] for t in ear)
            if turn(a,b,c)>1e-14 and not any(
                inside(a,b,c,points[t]) for t in ring if t not in ear
            ):
                yield ear
                del ring[i-1]
                break
        else:
            raise ValueError(f"self-intersection or degenerate polygon {points}")


class Prop:
    def __init__(self):
        self.parts = []

    def part(self, mat, kind, center, rot, faces, smooth=False):
        if mat not in FINISH:
            raise ValueError(f"unknown finish {mat}")
        x,y,z = rot
        q = product(turn_z(z), product(turn_y(y), turn_x(x)))
        vertices = {}
        triangles = []
        for face in faces:
            for p in face:
                if p not in vertices:
                    vertices[p] = tuple(round(v,9) for v in add(rotate(q,p), center))
            for j in range(2,len(face)):
                t = (vertices[face[0]],vertices[face[j-1]],vertices[face[j]])
                if hypot(*cross(sub(t[1],t[0]),sub(t[2],t[0]))) < 1e-14:
                    raise ValueError(f"degenerate {kind} of {mat} at {center}")
                triangles.append(t)
        self.parts.append(Part(mat, triangles, smooth, bounds(vertices.values()),kind))

    def lathe(self, mat, center, profile, axis="y", n=24, rot=(0,0,0)):
        if len(profile)<2 or n<3 or any(r<=0 for _,r in profile):
            raise ValueError(f"bad lathe {profile}")
        k = "xyz".index(axis)
        x,y,z = AXES[k-2], AXES[k-1], AXES[k]
        around = [add(mul(x,cos(tau*i/n)),mul(y,sin(tau*i/n))) for i in range(n)]
        rings = [[mul(z,profile[0][0])]]
        rings.extend([[add(mul(z,t), mul(v,r)) for v in around] for t,r in profile])
        rings.append([mul(z,profile[-1][0])])
        self.part(mat,"lathe",center,rot,sweep(rings),n>=9)

    def disc(self, mat, center, radius, length, axis="y", n=24, rot=(0,0,0)):
        self.lathe(mat,center,[(-length/2,radius),(length/2,radius)],axis,n,rot)

    def ball(self, mat, center, radii, n=16, rot=(0,0,0)):
        a,b,c = radii
        rings = [[(0,-b,0)]]
        for j in range(1,max(3,n//2)):
            h = pi*(j/max(3,n//2)-.5)
            rings.append([(a*cos(h)*cos(tau*i/n),b*sin(h),-c*cos(h)*sin(tau*i/n))
                          for i in range(n)])
        rings.append([(0,b,0)])
        self.part(mat,"ellipsoid",center,rot,sweep(rings),True)

    def tube(self, mat, points, radius, n=10, loop=False):
        p = list(map(tuple,points))
        segments = [norm(sub(v,u)) for u,v in zip(p,p[1:]+(p[:1] if loop else []))]
        tangents = []
        for i in range(len(p)):
            if not loop and i in (0,len(p)-1):
                tangents.append(segments[0 if i==0 else -1])
            else:
                tangents.append(norm(add(segments[i-1],segments[i])))
        # Parallel transport prevents a tube twisting abruptly at a bend.
        axis = min(AXES,key=lambda v:abs(dot(v,tangents[0])))
        rings = []
        for center,t in zip(p,tangents):
            side = norm(cross(t,axis))
            axis = norm(cross(side,t))
            rings.append([add(center,add(mul(axis, radius*cos(tau*j/n)),
                                         mul(side, radius*sin(tau*j/n)))) for j in range(n)])
        if loop:
            # Choose the least twisted index across the closing seam.
            first,last = rings[0],rings[-1]
            shift = min(range(n),key=lambda j:sum(dot(sub(a,b),sub(a,b))
                         for a,b in zip(first[j:]+first[:j],last)))
            rings.append(first[shift:]+first[:shift])
        else:
            rings = [[p[0]],*rings,[p[-1]]]
        self.part(mat,"tube",(0,0,0),(0,0,0),sweep(rings),n>=8)

    def rod(self, mat, a, b, radius, n=12):
        self.tube(mat,[a,b],radius,n)

    def prism(self, mat, outline, z0,z1):
        outline = list(outline)
        area = sum(x*y1-y*x1 for (x,y),(x1,y1) in zip(outline,outline[1:]+outline[:1]))
        if area<0:
            outline.reverse()
        if z0>=z1:
            raise ValueError("prism back must lie behind front")
        a,b = [[(x,y,z) for x,y in outline] for z in (z0,z1)]
        faces = list(sweep([a,b]))
        for ear in cut(outline):
            faces.append([a[i] for i in reversed(ear)])
            faces.append([b[i] for i in ear])
        self.part(mat,"prism",(0,0,0),(0,0,0),faces)

    def box(self, mat, center, size, bevel=0, rot=(0,0,0)):
        half = mul(size,.5)
        if min(half)<=0 or bevel<0:
            raise ValueError(f"invalid block {size} {bevel}")
        # A bevel cannot be broader than the smallest half extent.
        bevel = min(bevel,.94*min(half))
        core = tuple(d-bevel for d in half)
        faces = []
        def corner(signs,outer):
            return tuple(s*(half[i] if i==outer else core[i]) for i,s in enumerate(signs))
        def add_face(pt, outward):
            if dot(normal(pt[:3]),outward)<0:
                pt.reverse()
            faces.append(pt)
        for k in range(3):
            i,j = (k+1)%3, (k+2)%3
            def offset(x,y,z):
                return add(mul(AXES[i],x),add(mul(AXES[j],y),mul(AXES[k],z)))
            for sign in (-1,1):
                add_face([corner(offset(a,b,sign),k) for a,b in
                          [(-1,-1),(1,-1),(1,1),(-1,1)]],mul(AXES[k],sign))
                if bevel:
                    for side in (-1,1):
                        add_face([corner(offset(sign,side,t),axis)
                                  for axis,t in [(i,-1),(i,1),(j,1),(j,-1)]],
                                 offset(sign,side,0))
        if bevel:
            for k in range(8):
                signs = [1 if k & (1<<j) else -1 for j in range(3)]
                add_face([corner(signs,j) for j in range(3)],signs)
        self.part(mat,"box",center,rot,faces)
