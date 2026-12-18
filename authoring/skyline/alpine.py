"""An annular glaciated valley. Adjacent sectors sample identical boundary points."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
from math import cos, exp, radians, sin, tau
from random import Random

from ..architecture.materials import png
from ..architecture.space import seed_for, sub
from . import quays
from .layers import Sheet

COLUMNS = 64
RADII = tuple(26+3*i for i in range(25))


class Glacier(Sheet):
    """Dedicate continuous pixels to the wet rock and retain space for trim."""
    width, height, trim, pad = 4032, 1024, 256, 6

    def __init__(self, sky, centre):
        super().__init__(sky)
        self.centre = centre
        self.grid = [[None]*(9*COLUMNS) for _ in RADII]

    def coordinates(self, material, depth, normal, texture):
        if material == "terrain":
            return texture
        uv = super().coordinates(material,depth,normal,texture)
        return [(u*self.tile*self.columns/self.width,v) for u,v in uv]

    def texel(self, vertex, layer, col, row):
        if col < 9*COLUMNS:
            self.grid[row][col] = sub(layer.frame.point(vertex),self.centre)
        span = self.height-self.trim-2*self.pad
        return (col/(9*COLUMNS), (self.trim+self.pad+row*span/(len(RADII)-1))/self.height)

    def write(self, folder):
        if len(self.chips) > self.columns*self.trim//self.tile:
            raise ValueError("Too many pigments in the alpine trim")
        raster = bytearray(self.columns*self.tile*self.trim*3)
        for chip,index in self.chips.items():
            self._raster(chip,index,raster,None,None)
        size = self.width*self.height*3
        image = bytearray(size)
        stride = self.tile*self.columns*3
        for i in range(self.trim):
            start = i*self.width*3
            image[start:start+stride] = raster[i*stride:(i+1)*stride]
        params = dict(columns=9*COLUMNS, rows=len(RADII),width=self.width,
                      height=self.height-self.trim,pad=self.pad,grid=self.grid,
                      seed=self.sky["seed"],sun=self.sky["sun"],fog=self.sky["fog"])
        process = subprocess.run(["node", str(Path(__file__).with_name("scree.cjs"))],
                                 input=json.dumps(params).encode(),stdout=subprocess.PIPE,check=True)
        image[self.trim*self.width*3:] = process.stdout
        base,normal,finish = self.names()
        (folder/base).write_bytes(png(self.width,self.height,image))
        (folder/normal).write_bytes(png(16,16,bytes((128,128,255))*256))
        (folder/finish).write_bytes(png(16,16,bytes((255,204,0))*256))


def _strata(x, z, phases):
    """Fold a set of world-space faults. Each octave runs across the previous one."""
    out, frequency, amplitude = 0., .162, 5.13
    for phase in phases:
        a, b = cos(phase), sin(phase)
        u = frequency*(x*a+z*b)
        v = frequency*(z*a-x*b)
        out += amplitude*(.601-abs(sin(u+phase+.473*sin(.723*v))))
        frequency *= 1.94
        amplitude *= .468
    return out


def _elevation(a, r, phases):
    x, z = r*sin(a), -r*cos(a)
    # A low northern saddle keeps the sunrise visible over the main lens.
    fault = _strata(x,z,phases)
    flank = .512-.261*cos(a*3-.551)+.171*cos(a*5+1.499)
    saddle = max(0.,cos(a-.073))**4
    outer = 1.-exp(-((r-34.)/19.)**2)
    foot = -12.1+(r-26.)*.24+fault*(.49+outer)
    shelf = (7.936+6.334*flank)*exp(-((r-45.-6.22*sin(4*a))/8.728)**2)
    head = (12.917+14.711*flank)*(1.-.548*saddle)
    spur = head*exp(-((r-73.+8.117*sin(6*a-.264))/11.74)**2)
    peak = sum(h*exp((cos(a-radians(d))-1.)*39.) for d,h in
               ((-73,23.54),(78,21.417),(158,34.793),(-154,22.991)))
    range_height = (16.88+8.147*flank)*(1.-.774*saddle)+peak
    crest = range_height*exp(-((r-92.+4.33*cos(5*a-.662))/10.07)**2)
    return foot+max(shelf,spur,crest)+.143*min(spur,crest)


def point(sector, i, radius, phases):
    """Skew each contour across the sightlines to avoid projecting radial slivers."""
    angle = (i-COLUMNS*.5)*40/COLUMNS
    a = radians((angle+sector*40) % 360)
    shear = .017*sin(radius*.281+3*a)+.019*cos(radius*.163-7*a)
    shear += .00236*sin(173*a+radius*.828)
    r = radius+.351*sin(83*a+radius*.786)
    y = _elevation(a+shear,r,phases)
    theta = radians(angle)+shear
    return (r*sin(theta),y,68.-r*cos(theta))


def _fir(p, rng):
    h = rng.uniform(1.311,3.911)
    w = rng.uniform(.204,.289)*h
    # Shed branches pull down under old snow. The staggered points keep the
    # canopy asymmetric from both the front and the side.
    levels = ((.073,-1.63/h),(.153,.177),(1.,.112),(.341,.47),(.863,.361),
              (.237,.632),(.64,.54),(.151,.811),(.387,.726))
    previous = []
    for row,(radius,y) in enumerate(levels):
        crown = []
        for j in range(5):
            angle = tau*(j+.071*(row%2))/5
            size = w*radius*rng.uniform(.71,1.22)
            drop = rng.uniform(-.041,.034) if radius > .35 else 0
            crown.append((size*sin(angle),h*(y+drop),size*cos(angle)))
        if previous:
            for j in range(5):
                p.face("fir",(previous[j-1],previous[j],crown[j]))
                p.face("fir",(previous[j-1],crown[j],crown[j-1]))
        previous = crown
    for j in range(5):
        p.face("fir",(previous[j-1],previous[j],(.057,h,-.064)))


def ridge(layer, sector, seed):
    phases = [Random(seed_for(seed,i)).uniform(0,tau) for i in range(6)]
    trees = Random(seed_for(seed, f"pines{sector}"))
    last = []
    for j,radius in enumerate(RADII):
        row = []
        depth = 1 if radius < 45 else 2 if radius < 64 else 3 if radius < 84 else 4
        rock = replace(layer,depth=depth)
        for i in range(COLUMNS+1):
            p = point(sector,i,radius,phases)
            row.append((p,layer.sheet.texel(p,layer,i+COLUMNS*sector,j)))
            if radius in (41,47,50) and i%3 == 2 and p[1] > .2 and trees.random() < .348:
                grove = rock.place(p,label="tree_line")
                for _ in range(trees.randint(1,3)):
                    fir = grove.place((trees.uniform(-.476,.476),0,trees.uniform(-.356,.356)),
                                      trees.uniform(-22.,22.))
                    _fir(fir,trees)
            if not last or not i:
                continue
            left,right,low,high = last[i-1],last[i],row[i-1],row[i]
            pair = ((left,right,low),(low,right,high)) if (radius+i)%2 else ((left,right,high),(left,high,low))
            for corners in pair:
                points,uv = zip(*corners)
                rock.face("terrain",points,uv)
        last = row
    if sector in (7,3):
        beacon = replace(layer,depth=2).place((7.347,13.07,8.312),label="signal")
        beacon.profile("crag",[(8.22,-23.21),(5.317,-7.281),(4.846,0)],7)
        beacon.profile("limestone",[(5.24,-.456),(5.071,.151),(0.,.174)],10)
        for i in range(-2,3):
            rib = beacon.place(yaw=32*i)
            rib.beam("slate",(0,-16.,7.033),(0,-.294,4.613),.737)
            rib.block("limestone",(0,-1.233,4.631),(.936,1.923,.893))
            rib.pane("glass",0,-1.426,5.121,.247,.731,.171)
        road = replace(layer,depth=2).place((-1.75,0,-.331),-45,"pass") if sector == 3 else (
            replace(layer,depth=2).place((-3.83,0,8.144),0,"pass"))
        quays.arcade(road,trees,3,8.48 if sector == 3 else 7.813,13.07)
        quays.tower(beacon,trees,10.481,2.214,"copper",ornate=True)
        for side in (-1,1):
            quays.tower(beacon.place((side*3.411,0.,.277)),trees,6.11,1.093,"spire")
