"""Lightweight angular details. Physical finishes nearby, baked aerial perspective beyond."""
from dataclasses import dataclass, replace
import json
from math import cos, floor, pi, sin, tau
from pathlib import Path
from random import Random

from ..architecture.materials import Material, png
from ..architecture.mesh import Batch
from ..architecture.space import (
    Frame, X, Z, ZERO, add, cross, dot, length, mul, seed_for, sub, unit,
)

# Tiles are only allocated when used. Each entry gives pigment, roughness,
# metal fraction and the transmission of a lamp behind the painted glass.
PIGMENTS = {
    "slate":    ((46, 61, 70), .43, .22, 0),
    "shadow":   ((33, 32, 32), .81, 0, 0),
    "frame":    ((91, 77, 65), .64, .04, 0),
    "brick":    ((126, 91, 72), .68, 0, 0),
    "limestone":((160, 164, 159), .61, 0, 0),
    "iron":     ((75, 79, 82), .41, .67, 0),
    "ridge":    ((109, 136, 129), .31, .49, 0),
    "gilding":  ((204, 148, 77), .28, .81, .02),
    "candle":   ((252, 152, 74), .64, 0, .86),
    "glass":    ((218, 112, 63), .48, .09, .54),
    "frost":    ((125, 165, 184), .27, .32, .15),
    "ashes":    ((138, 72, 51), .39, .03, .31),
    "tracery":  ((183, 142, 83), .41, .62, .68),
    "crag":     ((91, 98, 109), .78, 0, 0),
    "fir":      ((56, 73, 78), .69, 0, 0),
}


def _byte(x):
    return min(255, max(0, round(x)))


class Sheet:
    """One bounded atlas shared by all batches. Keep padding around the UV edges."""
    columns = 16
    tile = 64
    pad = 5

    def __init__(self, sky):
        self.sky, self.chips = sky, {}

    def coordinates(self, material, depth, normal, texture):
        # The near level is shaded by engine PBR. At distance, discretise the
        # key and combine it with artist-controlled fog before texture upload.
        lobe = 0 if not depth else round(max(0., dot(self.sky["sun"], normal))*3)
        if material in ("glass", "ashes", "frost", "candle", "tracery"):
            lobe = 0
        key = (material, depth, lobe)
        index = self.chips.setdefault(key, len(self.chips))
        if index >= self.columns**2:
            raise ValueError("Too many pigments in this skyline")
        size = self.tile*self.columns
        offset = (index % self.columns * self.tile + self.pad,
                  index // self.columns * self.tile + self.pad)
        edge = self.tile - 2*self.pad
        return [((offset[0]+u*edge)/size, (offset[1]+v*edge)/size) for u, v in texture]

    def _raster(self, chip, index, diffuse, normal, finish):
        material, depth, light = chip
        rgb, rough, metal, transmission = PIGMENTS[material]
        fog = self.sky["fog"]
        rng = Random(seed_for(self.sky["seed"], chip))
        edge = self.tile - 2*self.pad
        stride = self.tile*self.columns
        start = index % self.columns * self.tile + index // self.columns * self.tile * stride
        # Normal detail is attenuated in the distance. Mipmaps preserve
        # broad stains, including the shape of the pointed panes.
        for j in range(self.tile):
            v = min(1., max(0., (j+.5-self.pad)/edge))
            for i in range(self.tile):
                u = min(1., max(0., (i+.5-self.pad)/edge))
                noise = rng.random()-.5
                streak = (sin(49*u+2.3*v)+sin(21*u-7*v)+sin(11*u+22*v))*.23
                shade = .948+.142*noise+.104*streak
                h = 1.
                nx, ny = noise*18, (rng.random()-.5)*16
                if material in ("candle", "ashes", "glass", "frost"):
                    # Annealed glass behind lead cames. Keep the centre
                    # lighter so a flame reads down to a single screen pixel.
                    a, b = 2*u-1, 2*v-1
                    shade = (1.14-.34*a*a-.23*b*b+.06*streak+.052*noise)
                    joint = min(abs(a), .5-abs((v*5.2) % 1-.5)*1., 1-abs(a))
                    if joint < .055:
                        shade *= .29
                        h = .07
                    elif min((u+2*v) % .233, (u-2*v) % .233) < .024:
                        shade *= .74
                elif material == "tracery":
                    x, y = 2*u-1, 2*v-1
                    radius = (x*x+y*y)**.5
                    # Concentric pierced rings, eight tangent cusps and a boss.
                    dist = min(abs((x-cos(n*pi/4)*.54)**2+(y-sin(n*pi/4)*.54)**2-.059)
                               for n in range(8))
                    metalwork = (dist < .017 or radius < .195 or abs(radius-.82) < .05
                                 or abs(radius-.945) < .038 or abs(radius-.264) < .029)
                    if not metalwork:
                        shade *= .175
                        h = .06
                elif material in ("brick", "limestone", "slate"):
                    row = floor(v*12)
                    if ((u*5+row*.5) % 1 < .044 or (v*12) % 1 < .088):
                        shade *= .73
                        ny += 19
                if material == "crag":
                    frost = sin(28*v-37*u+sin(28*u)*.8+streak)
                    shade *= 1.02+.16*frost+.21*streak
                if depth and material in ("brick","limestone","frame"):
                    # Broad strips survive lower mip levels on long facades.
                    if v < .054 or .712 < v < .755 or min(u,1-u) < .068:
                        shade *= .46
                    elif .068 < v < .083 or .116 < u < .132 or .865 < u < .887:
                        shade *= 1.36
                    shade *= 1.-.33*v
                if depth:
                    # Grades are explicit artistic layers, independent of how
                    # far within the shell the player has walked.
                    haze = (.57, .734, .82, .913)[depth-1]
                    value = .373+light*.181
                    if self.sky["alpine"]:
                        haze = (.28, .394, .535, .71)[depth-1]
                        value = .354+light*.253
                        if material == "fir":
                            haze *= .54
                            value *= .712
                    if transmission > .04:
                        value = .937
                        haze *= .842
                    pigment = [c*shade*value*(1-haze)+f*haze for c, f in zip(rgb, fog)]
                else:
                    pigment = [c*shade for c in rgb]
                p = (start+j*stride+i)*3
                diffuse[p:p+3] = bytes(map(_byte, pigment))
                if depth:
                    continue
                normal[p:p+3] = bytes((_byte(128+nx), _byte(128+ny), 254))
                finish[p:p+3] = bytes((_byte(255*transmission*h),
                                       _byte(255*rough+21*noise), _byte(255*metal)))

    @staticmethod
    def names():
        return ["enamel.png", "normal.png", "finish.png"]

    def write(self, folder):
        size = self.tile*self.columns
        rasters = (bytearray(size*size*3), bytearray((128,128,255))*(size*size),
                   bytearray((0,197,0))*(size*size))
        for chip, index in self.chips.items():
            self._raster(chip, index, *rasters)
        for name, pixels in zip(self.names(), rasters):
            (folder/name).write_bytes(png(size, size, pixels))


RECT = ((0, 1), (1, 1), (1, 0), (0, 0))
TRI = ((0, 1), (1, 1), (.5, 0))


@dataclass(frozen=True)
class Layer:
    """Draw in a rigid metre frame. Local +Z points out of a facade."""
    sheet: Sheet
    mesh: Batch
    frame: Frame = Frame()
    origin: tuple = ZERO
    depth: int = 0
    label: str = "structure"

    def place(self, at=ZERO, yaw=0, label=None):
        return replace(self, frame=self.frame.local(at, (0, yaw, 0)), label=label or self.label)

    def face(self, material, corners, uv=None):
        if uv is None:
            uv = TRI if len(corners) == 3 else RECT
        points = [sub(self.frame.point(p), self.origin) for p in corners]
        n = unit(cross(sub(points[1], points[0]), sub(points[2], points[0])))
        tex = self.sheet.coordinates(material, self.depth, n, uv)
        self.mesh.append(points, [n]*len(points), tex, self.label)

    def pane(self, material, x, y, z, width, height, point=0.):
        """One planar panel, with optional pointed head measured within its height."""
        r = width*.5
        uv = ((0,1),(1,1),(1,point/height),(0,point/height))
        self.face(material, [(x-r,y,z),(x+r,y,z),(x+r,y+height-point,z),(x-r,y+height-point,z)], uv)
        if point:
            self.face(material, [(x-r,y+height-point,z),(x+r,y+height-point,z),(x,y+height,z)],
                      (uv[3], uv[2], (.5,0)))

    def block(self, material, centre, size, bottom=True, top=True):
        a,b,c = (s*.5 for s in size)
        ring = ((-a,c),(a,c),(a,-c),(-a,-c))
        low = [add(centre, (x,-b,z)) for x,z in ring]
        high = [add(centre, (x,b,z)) for x,z in ring]
        for j in range(4):
            self.face(material, [low[j-1],low[j],high[j],high[j-1]])
        if top:
            self.face(material, high)
        if bottom:
            self.face(material, low[::-1])

    def beam(self, material, start, end, width, thickness=None, capped=False):
        axis = sub(end, start)
        y = unit(axis)
        x = unit(cross(y, Z if abs(dot(y,Z)) < .93 else X))
        z = cross(x, y)
        pose = Frame(self.frame.point(mul(add(start, end), .5)), self.frame.turn(x),
                     self.frame.turn(y), self.frame.turn(z))
        replace(self, frame=pose).block(material, ZERO, (width, length(axis), thickness or width),
                                        bottom=capped, top=capped)

    def profile(self, material, stations, sides, phase=0.):
        """Open-ended lathe of (radius, height) pairs. Zero at the last ring closes a tip."""
        ring = [(sin(tau*i/sides+phase), cos(tau*i/sides+phase)) for i in range(sides)]
        previous = None
        for radius, y in stations:
            row = [(x*radius,y,z*radius) for x,z in ring]
            if previous:
                for i in range(sides):
                    corners = [previous[i-1],previous[i],row[i]]
                    if radius:
                        corners.append(row[i-1])
                    self.face(material, corners)
            previous = row

    def write(self, folder):
        record = self.mesh.write(folder, self.sheet.sky["seed"], Material(0, 1.), self.sheet.names())
        # Here R is the lamp mask, so it must not also attenuate indirect light.
        file = folder/Path(record["model"]).name
        doc = json.loads(file.read_text())
        doc["materials"][0].pop("occlusionTexture")
        doc["asset"]["generator"] = "Auteur skyline"
        file.write_text(json.dumps(doc, separators=(",", ":"))+"\n", encoding="utf-8")
        return dict(record, at=self.origin, lit=self.depth == 0)
