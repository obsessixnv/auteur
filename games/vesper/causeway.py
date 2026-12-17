"""What the funeral procession left behind, in the local frame of each paving slab."""
import json
from math import ceil, cos, hypot, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_houses import Joiner

HERE = Path(__file__).parent
DEPTH = .0105
PAVING = "cobblestone_floor_001_diff_1k"


def attach(lines, owner, part, field, title, tint, rough, normal, finish, extra=()):
    if not field.vertices:
        return
    key = 17100 + (owner-4000)*4 + part
    name = f"road_{owner}_{part}"
    field.export(name, title, normal_map=normal, finish_map=finish, assembly=True)
    file = art.MODELS/(name+".gltf")
    data = json.loads(file.read_text())
    pbr = data["materials"][0]["pbrMetallicRoughness"]
    pbr["baseColorFactor"] = [*tint, 1.]
    pbr["roughnessFactor"] = rough
    file.write_text(json.dumps(data, separators=(",",":"))+"\n")
    lines += [f"{key}.mount {owner}", f"{key}.model models/{name}.gltf"]
    lines.extend(f"{key}.{row}" for row in extra)


class Course:
    def __init__(self, owner, width, bed, run):
        self.half = width/2
        self.end = run/2
        self.top = bed/2
        self.rng = Random(45852+owner)
        self.trace = art.Mesh(PAVING)
        self.pools = art.Mesh("inundation_rain")
        self.debris = Joiner()

    def mark(self, vertices, height, pool=False):
        # The wet edge repeats exactly the underlying UV, even on a grade.
        # A lower frequency liquid normal breaks the reflection at its centre.
        field = self.pools if pool else self.trace
        scale = 5.42 if pool else 3.3
        field.face([(x,self.top+height,z) for x,z in vertices],
                   uv=[(.5+x/scale,.5+z/scale) for x,z in vertices])

    def runoff(self, x, z, width, length, water):
        rng = self.rng
        n = 39
        twist = rng.uniform(-.21,.21)
        lag = rng.uniform(0,tau)
        bias = rng.uniform(0,tau)
        jitter = rng.uniform(0,.0013)
        def contour(j, share):
            a = tau*j/n
            r = share*(.879+.144*cos(3*a+lag)+.098*sin(7*a+bias)+rng.uniform(-.084,.084))
            u, v = width*r*cos(a), length*r*sin(a)
            return x+u+twist*v,z+v
        for pool in (False,True) if water else (False,):
            border = [contour(i,.597 if pool else 1.) for i in range(n)]
            for j in range(n):
                self.mark([(x,z),border[j],border[j-1]],(.0094 if pool else .0043)+jitter,pool)

    def furrow(self, lane, ax):
        rng = self.rng
        steps = ceil(self.end*2/.294)
        side = ax*.837
        for i in range(steps+1):
            z = self.end*(2*i/steps-1)
            x = side+lane+.18*sin(z*.342+.77*lane)+.084*cos(z*.816)
            width = .087+.029*cos(z*2.35+lane)+rng.uniform(-.043,.061)
            edges = (x-width,z),(x+width,z)
            if i and rng.random()>.138 and sin(z*.907+ax*1.6)+.82*cos(z*.73+lane)>-.75:
                self.mark([previous[0],edges[0],edges[1],previous[1]],.0022)
            previous = edges

    def flakes(self, x, z, angle, count):
        """Little drifts of flattened copper leaves, wax and torn hymn paper."""
        rng = self.rng
        for _ in range(count):
            u,v = rng.gauss(0,.213),rng.gauss(0,.463)
            px,pz = x+u*cos(angle)-v*sin(angle),z+v*cos(angle)+u*sin(angle)
            if abs(px)>self.half-.16 or abs(pz)>self.end-.15:
                continue
            h = self.top+rng.uniform(.012,.026)
            a = angle+rng.uniform(-1.32,1.72)
            r = rng.uniform(.033,.107)
            w = r*rng.uniform(.255,.572)
            def p(i,j,up=0):
                return px+i*r*cos(a)-j*w*sin(a),h+up,pz+j*w*cos(a)+i*r*sin(a)
            pigment = rng.choice(("rust","rust","ochre","cinnabar","soot","ivory","slate","oak"))
            mid = p(-.13,0,rng.uniform(.005,.024))
            row = [p(-1,0),p(.18,1,.005),p(1,0,.009),p(.01,-.83)]
            for n in range(4):
                self.debris.face([row[n-1],row[n],mid],pigment)

    def scupper(self, x, z):
        """Wrought grille with a silt bed and two stone borders."""
        m = self.debris
        h = self.top
        m.box((x,h-.032,z),(.39,.091,1.61),"black")
        for sign in (-1,1):
            m.box((x+sign*.243,h-.011,z),(.091,.077,1.669),"slate")
            m.box((x+sign*.176,h+.018,z),(.035,.027,1.637),"iron")
        for i in range(-9,10):
            m.box((x,h+.019,z+i*.084),(.331,.018,.024),"rust" if i%7==3 else "iron")
        m.box((x,h+.027,z),(.021,.017,1.636),"lead")

    def verge(self, sign):
        rng, m = self.rng, self.debris
        x = sign*(self.half-.72)
        count = ceil(self.end*2/.786)
        dz = self.end*2/count
        for j in range(count):
            z = -self.end+(j+.5)*dz
            width = rng.uniform(.312,.495)
            depth = rng.uniform(.069,.099)
            grade = rng.uniform(.012,.048)
            if j%13==6:
                self.flakes(x-sign*.43,z,sign*.361,17)
            if rng.random()>.084:
                base = x+sign*rng.uniform(-.051,.042)
                mat = rng.choice(("slate","ashlar","ashlar","soot","stone"))
                m.box((base,self.top+grade-depth*.5,z),(width,depth,dz-.023),mat)
                # A cut chamfer catches the light along the inside lip.
                lip = base-sign*(width*.5)
                a,b = z-dz*.5+.013,z+dz*.5-.013
                m.face([(lip,self.top+grade,a),(lip,self.top+grade,b),
                        (lip-.044,self.top+.002,b),(lip-.044,self.top+.002,a)]
                       [:: -sign],mat)
            if j%16==3:
                self.scupper(x-sign*.574,z)
        for _ in range(int(self.end*.84)):
            self.flakes(x-sign*rng.uniform(.31,1.61),
                        rng.uniform(-self.end+.41,self.end-.41),sign*.445,rng.randrange(5,16))

    def paint(self, owner, slope):
        rng = self.rng
        for sign in (-1,1):
            self.verge(sign)
        for lane in (-1.88,1.52) if self.half>6.8 else (0.,):
            for ax in (-1,1):
                self.furrow(lane,ax)
        for _ in range(int(.86*self.end)):
            x = rng.uniform(-self.half+2.118,self.half-2.118)
            z = rng.uniform(-self.end+2.36,self.end-2.36)
            a = rng.uniform(.142,.862)
            self.runoff(x,z,a,rng.uniform(.35,1.772),not slope and a>.261)
            if rng.random()>.43:
                self.flakes(x+a,z+.211,rng.uniform(-1,1),rng.randrange(4,17))
        if owner == 4000:
            # First footsteps cross fresh standing water at the join.
            self.runoff(-.598,2.097,.754,1.051,True)
            self.runoff(1.088,-3.986,.826,1.643,True)
            self.flakes(-1.176,2.9,.7,24)
            self.flakes(.976,-5.27,-.67,27)

    def install(self, lines, owner):
        attach(lines,owner,0,self.trace,"Wet wheel furrows and saturated stone",
               (.369,.347,.322),.485,"pave_unit","pave_relief",(f"relief {DEPTH}",))
        attach(lines,owner,1,self.pools,"Shallow rainwater in the wheel paths",
               (.75,.679,.614),.695,"inundation_rain_normal","inundation_rain_finish",
               ("flow .004 -.017",))
        attach(lines,owner,2,self.debris.mesh,"Stone gutters, fallen leaves and rusted grilles",
               (.66,.657,.625),.86,"keep_joinery_normal","keep_joinery_finish")


def surface(lines, models):
    """Attach the verge after the ten walkable rectangles are in place."""
    art.MODELS = models
    for name in ("inundation_rain","keep_joinery"):
        for suffix in ("","_finish","_normal"):
            file = name+suffix+".png"
            if not (models/file).exists():
                shutil.copyfile(HERE/file,models/file)
    fields = dict(line.split(" ",1) for line in lines if " " in line)
    for i in range(10):
        owner = 4000+i
        assert fields[f"{owner}.model"].startswith("models/pave_")
        width,bed,run = map(float,fields[f"{owner}.shape"].split()[1:])
        slope = float(fields[f"{owner}.rotation"].split()[0])
        layer = Course(owner,width,bed,run)
        layer.paint(owner,slope)
        layer.install(lines,owner)
