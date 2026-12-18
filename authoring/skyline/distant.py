"""A chart of nine sightlines over a cut, with true metre-scale parallax."""
from dataclasses import dataclass, replace
from math import radians, tan
from random import Random

from ..architecture.mesh import Batch
from ..architecture.space import Frame, label, scalar, seed_for
from .layers import Layer, Sheet
from . import alpine, quays
from .roof import neighbours


@dataclass(frozen=True)
class Reach:
    name: str
    left: float
    right: float
    cut: float
    landmarks: tuple
    low: bool = False
    berth: bool = False

    def __post_init__(self):
        label(self.name)
        scalar(self.left, 1., 24.)
        scalar(self.right, 1., 24.)
        scalar(self.cut, -14., 14.)
        if type(self.low) is not bool or type(self.berth) is not bool or len(self.landmarks) > 8:
            raise ValueError("Use booleans for low and berth. Allow up to eight landmarks")
        for x,kind,*args in self.landmarks:
            scalar(x, -23., 23.)
            if kind in ("copper","spire","tower") and len(args) == 2:
                scalar(args[0],5.,28.)
                scalar(args[1],1.,4.5)
            elif kind not in ("drum","crane","ships") or args:
                raise ValueError(f"Unknown landmark or invalid dimensions for {kind!r}")


# Clockwise from the approach. Heights describe the ground under the two
# banks. Positions of landmarks are local to the 68 m chord facing home.
PORT = (
    Reach("steps", 8., 4., 1., ((-19,"copper",15,3.54),(20.441,"spire",18.416,1.646)), low=True, berth=True),
    Reach("basilica",14.,11.,11., ((-10,"drum"),(21,"spire",17,2.911))),
    Reach("market",10.,18.,-7., ((-19,"tower",16,3.48),(12,"spire",19,2.71),(19,"spire",14,1.24))),
    Reach("drydock",9.,4.,4., ((-14,"crane"),(14,"copper",9,3.19))),
    Reach("tide",2.,3.,1., ((-4,"ships"),(19,"tower",11,2.067)), low=True),
    Reach("arsenal",11.,5.,12., ((-9,"tower",17,3.941),(3,"tower",12,2.711),(19,"crane"))),
    Reach("arcade",17.,13.,-2., ((-19,"spire",18,2.197),(15,"spire",21,2.486),(21,"spire",14,1.284))),
    Reach("cistern",13.,14.,14., ((-11,"drum"),(14,"tower",18,2.716))),
    Reach("gatehouse",7.,15.,-13., ((-22,"spire",12,2.41),(3,"copper",11,4.291),(16,"spire",19,2.82))),
)


def _layer(sheet, identity, index, name, depth, centre):
    yaw = -40*index-sheet.sky["heading"]
    frame = Frame(centre).local(rotate=(0,yaw,0)).local((0,0,-68))
    origin = tuple(round(v) for v in frame.at)
    return Layer(sheet, Batch(identity,name), frame, origin, depth, name)


def _curtain(p, rng, width, grade):
    wall = p.place(label="breakwater")
    wall.block("frame", (0,grade*.5-7.5,-6.815), (width,grade+15.,13.671), False)
    wall.block("limestone", (0,grade-.29,-3.97), (width+.174,.561,8.483), False)
    length = max(2,round(width/3.783))
    for k in range(length):
        x = (k+.5-length*.5)*width/length
        wall.block("brick", (x,grade*.5-7.921,.186), (.834,grade+14.968,.931),False)
        wall.pane("shadow",x+1.336,grade-4.414,.117,.661,2.086,.452)


def _street(p, rng, width, height, count, label):
    step = width/count
    for i in range(count):
        x = (i+.5-count*.5)*step
        house = p.place((x,0,rng.uniform(-1.691,.243)), rng.uniform(-5.491,6.972),f"{label}/house{i}")
        quays.house(house,rng,step*rng.uniform(.813,1.011),rng.uniform(.52,1.187)*height,
                     rng.uniform(2.388,5.067),rng.uniform(4.128,7.36),rng.random()<.39)


def _port(layer, district, seed):
    rng = Random(seed_for(seed, district.name))
    # Compress the mouth of the inlet on the principal approach. High peaks
    # elsewhere turn into a gentle saddle behind the lighter rose.
    flat = district.low
    distant = replace(layer,depth=4).place((0,0,-28.521))
    width = 2*96.521*tan(radians(20))
    for i in range(3):
        at = (i-1)*width/3
        grade = (district.left+district.right)*.5+rng.uniform(-2.226,4.219)
        high = grade+(0. if flat else rng.uniform(2.773,9.039))
        far = distant.place((at,0,0),label=f"{district.name}/far{i}")
        far.block("limestone",(0,(high-16)*.5,-4.8),(width/3+.28,high+16.,9.694),False)
        _street(far.place((0,high,-.081)),rng,width/3,6.01 if flat else 10.96,4,"rear")
        if not flat and rng.random() < .72:
            crown = far.place((rng.uniform(-5,5),high,-6.), label=f"{district.name}/far{i}/stack")
            quays.tower(crown,rng,rng.uniform(13.71,19.82),rng.uniform(1.59,2.91),
                        rng.choice(("spire","copper")))
    # An unbroken connection crosses the open throat of the ravine.
    width = 2*68*tan(radians(20))
    half = 6.797
    cut = district.cut
    road = layer.place((cut,0.,.291),label=f"{district.name}/bridge")
    deck = min(district.left,district.right)+.211
    quays.arcade(road, rng,2,half+.038, deck)
    if not flat:
        upper = max(district.left,district.right)+6.932
        overpass = replace(road,depth=3).place((0,0,-6.931),label=f"{district.name}/high_bridge")
        spans = 3 if district.cut < 0 else 1
        quays.arcade(overpass,rng,spans,(half+.382)*2/spans,upper)
        for side in (-1,1):
            road.beam("iron", (side*half,upper,-6.),(side*half,upper+2.443,-6.),.184)
        quays.cable(road, (-half,upper+1.63,-6.), (half,upper+2.03,-6.),2.381)
    for side in (-1,1):
        reach = width*.5-side*cut-half
        centre = cut+side*(half+reach*.5)
        ground = district.left if side < 0 else district.right
        bank = layer.place((centre,0.,0.))
        _curtain(bank,rng,reach+.192,ground)
        _street(bank.place((0,ground,-.39)),rng,reach,6.414 if flat else 10.318,
                max(1,round(reach/5.136)),f"bank{side}")
        # Lower terraces hug the cliff. Each steps back from the water.
        low = replace(bank,depth=1).place((-side*.792,0.,9.217),rng.uniform(-4.6,4.1))
        if reach > 13. and not flat:
            _curtain(low,rng,reach*.716,ground-6.526)
            _street(low.place((0,ground-6.526,-.326)),rng,reach*.708,6.133,
                    round(reach/6.221),f"low{side}")
    if district.berth:
        # Yards of a vessel moored behind the lower span.
        berths = replace(layer,depth=3).place((.041,-6.293,-22.714),-12.324,"inner_roadstead")
        quays.ships(berths,Random(seed_for(seed,"berths")))
    for i,(x,kind,*args) in enumerate(district.landmarks):
        ground = district.left if x < cut else district.right
        # The towers stand on the rocky shelf behind the quay front.
        beacon = layer.place((x,ground,-7.968),rng.uniform(-13.1,14.7),f"{district.name}/{kind}{i}")
        if kind == "drum":
            quays.drum(beacon,rng)
        elif kind == "ships":
            quays.ships(layer.place((x,-4.,11.641), label="roadstead"),rng)
        elif kind == "crane":
            dock = layer.place((x,ground,.532),-13.6,f"crane{i}")
            dock.block("brick", (0,-5.911,0), (3.763,12.277,3.998))
            quays.crane(dock)
        else:
            quays.tower(beacon, rng, *args,kind,ornate=True)


def build_landscape(assets, base, place, sky, text, drawing, centre, reaches):
    sheet = alpine.Glacier(sky, centre) if place == "alpine" else Sheet(sky)
    layers = []
    if len(reaches) != 9 or not all(isinstance(s, Reach) for s in reaches):
        raise ValueError("The chart needs nine 40 degree reaches")
    for i,sector in enumerate(reaches):
        if place == "alpine":
            layer = _layer(sheet,base+i,i,f"ridge{i}",2,centre)
            alpine.ridge(layer,i,sky["seed"])
        else:
            layer = _layer(sheet,base+i,i,sector.name,2,centre)
            _port(layer,sector,sky["seed"])
        layers.append(layer)
    if place == "port":
        layers.extend(neighbours(sheet, base+100, text, drawing))
    models = [layer.write(assets) for layer in layers]
    sheet.write(assets)
    return models
