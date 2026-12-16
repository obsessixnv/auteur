"""North Reach's inshore repair pier, across the channel from the slipway."""
from math import cos, dist, sin, tau
from random import Random

from workshop import Part, X, Y, Z, art, shift


DECK = 2.12
# Albedo, roughness, metalness and the lit sections of the windows.
PAINT = {
    "tar": ("25241f", 145, 12, 0), "iron": ("262c30", 116, 95, 0),
    "stone": ("787366", 146, 10, 0), "zinc": ("88959a", 86, 155, 0),
    "tin": ("993d29", 129, 25, 0), "roof": ("46545a", 86, 113, 0),
    "door": ("435254", 129, 87, 0), "bone": ("d6cfb9", 109, 35, 0),
    "yellow": ("d18e36", 103, 56, 0), "navy": ("174052", 83, 55, 0),
    "oxide": ("9a3e23", 135, 49, 0), "rubber": ("131617", 192, 0, 0),
    "glass": ("233c4b", 41, 128, 0), "lit": ("ffac54", 65, 26, 52),
    "sodium": ("ffc775", 63, 41, 255), "sign": ("192a32", 149, 35, 0),
}
TILE = 96


def coatings():
    """Rain tracks, rust from fasteners and the slip number share a small atlas."""
    rng = Random(226)
    maps = [[], [], []]
    stencil = [(15,16,16,14,1,1,30), (16,16,16,16,16,16,31),
               (31,4,4,4,4,4,31), (30,17,17,30,16,16,16),
               (0,)*7, (14,17,1,6,8,16,31)]
    for row in range(4):
        for j in range(TILE):
            albedo, bump, finish = bytearray(), bytearray(), bytearray()
            for mat in list(PAINT)[row*4:row*4+4]:
                tint, rough, metal, glow = PAINT[mat]
                colour = bytes.fromhex(tint)
                for i in range(TILE):
                    grain = rng.uniform(-1,1)
                    rain = sin(.91*i+.03*j) + .62*cos(.28*i+.5*sin(j*.1))
                    edge = min(i,j,TILE-1-i,TILE-1-j)
                    wear = max(0, .89-edge*.056) + .22*rain + grain*.14
                    shade = grain*8 + rain*5 - 36*max(0,wear)
                    dx, dy = 6*grain, 3*rain
                    paint = colour
                    if mat in ("glass","lit","sodium"):
                        shade = (34-j*.64) + 2*grain
                        if mat=="lit":
                            shade -= 54*(i/48-1)**2 + 19*sin(.07*i+.05*j)
                    elif mat == "sign":
                        glyph, x = divmod((i-12)//2, 6)
                        y = (j-41)//2
                        if 0<=glyph<6 and 0<=y<7 and x<5 and stencil[glyph][y] & (16>>x):
                            paint = (242,221,167)
                    elif mat in ("tin","roof","door"):
                        rib = tau*(i if mat!="door" else j)/10.5
                        shade += 10*sin(rib)
                        if mat == "door":
                            dy += 43*cos(rib)
                        else:
                            dx += 20*cos(rib)
                        if wear>.54 or (rain>1.3 and j>50):
                            paint = (115,65,41)
                        if mat == "tin":
                            shade -= max(0,j-65)*(1.23+.6*rain)
                    elif mat in ("stone","tar"):
                        shade += grain*13 - 9*sin(.22*i-.04*j)
                        dx += grain*16
                    elif wear>.77 and mat!="rubber":
                        paint = (133,74,38)
                    albedo.extend(min(255,max(0,round(c+shade))) for c in paint)
                    bump.extend((128+round(dx),128+round(dy),249))
                    finish.extend((glow,round(rough+12*grain+23*max(0,wear)),metal))
            for data, line in zip(maps, (albedo,bump,finish)):
                data.append(line)
    for name, rows in zip(("yard","yardrelief","yardwear"),maps):
        art.png(name,4*TILE,4*TILE,rows)


class Yard(Part):
    def __init__(self):
        self.mesh = art.Mesh("yard")
        self.lit = False

    def face(self,points,mat,normals=None,uvs=None):
        row,col = divmod(list(PAINT).index(mat),4)
        self.lit |= bool(PAINT[mat][3])
        source = uvs or [(0,1),(1,1),(1,0),(0,0)]
        if mat=="sign":
            # Keep each stroke roughly square in texels through the mip chain.
            source = [(u,.5+.21*(v-.5)) for u,v in source]
        else:
            # Narrow rails and cables only need a sliver of paint. Sampling the
            # entire tile there lets the lamp mask bleed into neighbouring metal.
            u_span = min(1,dist(points[0],points[1])*.45)
            v_span = min(1,dist(points[1],points[2])*.45)
            source = [(.5+u_span*(u-.5),.5+v_span*(v-.5)) for u,v in source]
        uv = [((col+.06+.88*u)/4,(row+.06+.88*v)/4) for u,v in source]
        self.mesh.face(points,uv=uv,normals=normals)


def wharf():
    m = Yard()
    # Broad apron over open pile bents, with doubled walers at the exposed face.
    m.box((0,-.31,0),(28,.60,30),"iron")
    for x in range(-12,13,4):
        for z in range(-12,13,6):
            m.box((x,-.045,z),(3.99,.09,5.99),"stone")
    for i in range(8):
        x = i*3.86-13.51
        m.box((x,-.71,0),(.48,.44,29.89),"tar")
        for j in range(8):
            z = j*4.12-14.42
            m.pipe((x,-3.6,z),(x,-.73,z),.31,"tar",8)
            if i==0 and j<7:
                m.span((x,-2.62,z),(x,-.87,z+4.12),.22,.25,"tar")
            if j==7 and i>0:
                m.span((x,-2.62,z),(x-3.86,-.87,z),.22,.25,"tar")
    # A rescue ladder straddles the low tide mark in the first clear bay.
    for x in (-11.21,-10.57):
        m.tube([(x,.03,14.46),(x,.65,14.46),(x,.65,15.46),(x,-3,15.46)],.068,"yellow",7)
    for i in range(9):
        m.span((-11.21,-.32*i,15.46),(-10.57,-.32*i,15.46),.13,.089,"zinc")
    rng = Random(142)
    for corner,along,outside,n,size in [
            ((-14,0,-15),Z,(-1,0,0),10,30), ((-14,0,15),X,Z,9,28)]:
        def at(d,h,b):
            return shift(corner,(along,d),(Y,h),(outside,b))
        for y in (-.87,-.24):
            m.span(at(0,y,0),at(size,y,0),.32,.37,"tar")
        for j in range(n):
            d = size*(.5+j)/n
            h = rng.uniform(.14,.46)
            m.pipe(at(d,-3,.34),at(d,h,.34),.2,"tar",9)
            m.pipe(at(d,h-.11,.34),at(d,h,.34),.213,"bone",9)
            if j%3!=1:
                m.pipe(at(d,.01,-.63),at(d,.49,-.63),.14,"iron",9)
                m.pipe(at(d-.26,.38,-.63),at(d+.26,.38,-.63),.115,"yellow",8)
            if j in (1,5,8):
                m.pipe(at(d,-1.19,.34),at(d,-1.19,.64),.49,"rubber",16)
                m.pipe(at(d,-1.19,.63),at(d,-1.19,.65),.23,"tar",12)
    # Stock for the next sailing. Stack totes near the side door and keep
    # the route through the bay and the swept area of the crane clear.
    for x,z,n in [(-11.9,3.8,2),(-10.6,4.0,3),(-10.1,5.3,1),(-7.52,6,2)]:
        for i in range(n):
            mat = "navy" if i else "oxide"
            m.box((x,i*.69+.34,z),(1.2,.68,1.05),mat)
            m.box((x,i*.69+.61,z),(1.28,.101,1.11),"zinc")
            for dx in (-.43,-.21,0,.21,.43):
                m.box((x+dx,i*.69+.33,z+.52),(.055,.41,.072),"iron")
    # The yard service on a tapered pole receives a drooping feed from the wall.
    m.pipe((1.95,0,8.48),(1.95,6.11,8.48),.166,"iron",9,tip=.086)
    m.tube([(1.95,5.42,8.48),(1.95,6.04,9.12),(1.95,6.04,9.73)],.085,"zinc",7)
    m.tube([(1.95,6.07,8.48),(1.65,5.17,6.3),(1.49,4.88,5.1),(1.47,5.05,3.97)],.043,"iron",6)
    return m


def shed():
    """A two-storey ribbed shed with an annex, clerestory and roller shutter."""
    m = Yard()
    # Wall sheets overlap their posts. Leave the bay open below the shutter.
    m.box((0,2.7,-8.85),(13,5.4,.28),"tin")
    for side in (-1,1):
        x = side*6.5
        for j in range(6):
            z = -7.5+3*j
            m.box((x,2.71,z),(.15,5.42,3),"tin")
            m.box((x,2.73,z-1.5),(.26,5.46,.094),"oxide")
            m.box((x+side*.09,3.87,z),(.058,1.14,2.43),"iron")
            for k in (-1,0,1):
                glass = "lit" if j in (1,4) and k!=1 else "glass"
                m.box((x+side*.126,3.90,z+.77*k),(.037,.92,.717),glass)
        m.box((x,.34,0),(.31,.68,18),"stone")
        m.pipe((x,5.32,-9.41),(x,5.32,9.43),.11,"zinc",8)
        m.pipe((x+side*.18,.1,8.48),(x+side*.18,5.37,8.48),.081,"zinc",8)
        # Ridge cap and standing seams follow each roof fall.
        for j in range(8):
            z = (j-3.5)*2.36
            m.span((0,7.63,z),(side*6.95,5.39,z),2.36,.21,"roof")
            m.span((0,7.74,z-1.18),(side*6.95,5.50,z-1.18),.079,.07,"zinc")
        m.span((0,7.64,9.45),(side*6.96,5.4,9.45),.10,.28,"bone")
        m.box((side*4.98,2.71,8.9),(3.18,5.42,.24),"tin")
        m.box((side*3.48,2.71,9.05),(.22,5.42,.24),"zinc")
        m.box((side*6.45,2.71,9.05),(.19,5.42,.24),"bone")
    for z in (-8.96,8.96):
        triangle = [(-6.56,5.35,z),(6.56,5.35,z),(0,7.66,z)]
        m.face(triangle if z>0 else triangle[::-1],"tin",uvs=[(0,1),(1,1),(.5,0)])
    m.pipe((0,7.68,-9.53),(0,7.68,9.53),.14,"zinc",9)
    m.box((0,4.47,8.84),(6.8,1.93,.19),"door")
    m.box((0,3.51,8.95),(6.89,.145,.16),"zinc")
    m.box((0,5.99,9.04),(6.34,1.37,.15),"sign")
    m.box((0,5.11,9.29),(7.5,.145,.87),"roof")
    m.box((-4.88,1.20,9.055),(1.37,2.4,.095),"door")
    m.box((-4.88,1.68,9.135),(.87,.75,.054),"lit")
    m.box((0,1.77,3),(11,3.54,.18),"rubber")
    for y in (.22,2.38):
        m.box((2,y,4.87),(5,.12,.88),"iron")
    for x in (1.7,2.61,3.52):
        m.pipe((x,.28,4.87),(x,1.41,4.87),.38,"oxide",10)
        m.pipe((x,.8,4.87),(x,.96,4.87),.389,"bone",10)
    m.box((1.75,2.78,4.28),(2.58,.13,.24),"lit")
    # Exhaust hoods along the ridge.
    for z in (-6.22,.04):
        m.box((-.95,7.37,z),(.91,.83,1.3),"door")
        for y in (7.5,7.71):
            m.box((-1.4,y,z),(.14,.099,1.23),"iron")
        m.box((-.95,7.89,z),(1.22,.19,1.57),"roof")
    # Lean-to and vent flue behind the lifting berth.
    m.box((9.4,1.62,-2.2),(5.7,3.24,13.3),"door")
    m.span((6.41,4.01,-2.2),(12.65,3.24,-2.2),14,.21,"roof")
    m.pipe((8.4,0,-4),(8.4,8,-4),.31,"zinc",12)
    m.pipe((8.4,7.68,-4),(8.4,8.34,-4),.36,"iron",12)
    for x in (7.85,9.36,10.87):
        m.box((x,2.23,4.51),(1.35,.86,.12),"glass" if x==9.36 else "lit")
    return m


def crane():
    """Short lattice jib on a slewing base. Local +Z points over the water."""
    m = Yard()
    for lo,hi,r1,r2,mat in [(0,.25,1.66,1.66,"stone"),(.23,2.4,1.19,.87,"yellow"),
                            (2.38,2.78,1.15,1.15,"iron"),(2.76,3.21,1.44,1.55,"yellow")]:
        m.pipe((0,lo,0),(0,hi,0),r1,mat,18,tip=r2)
    m.box((0,3.32,-.55),(3.36,.41,5.1),"iron")
    m.box((0,4.26,-1.72),(3.12,1.56,2.49),"yellow")
    m.box((0,4.11,-2.87),(3.24,1.45,.87),"iron")
    for y in (4,4.24,4.48,4.72):
        m.box((-1.58,y,-1.65),(.08,.121,1.67),"iron")
    m.box((-1.19,4.09,.73),(1.05,1.13,2.16),"yellow")
    m.box((-1.19,5.13,.73),(1.03,1.02,2.13),"glass")
    m.box((-1.19,5.72,.73),(1.23,.16,2.35),"yellow")
    for z in (-.28,.6,1.74):
        m.box((-1.7,5.12,z),(.11,1.16,.11),"yellow")
    # Access ladder and handrails wrap the counterweight.
    for z in (-.68,.04):
        m.pipe((-1.45,.17,z),(-1.45,3.27,z),.072,"iron",6)
    for i in range(8):
        m.pipe((-1.45,.39+.36*i,-.69),(-1.45,.39+.36*i,.05),.046,"zinc",6)
    m.box((-1.75,3.42,-.45),(.61,.15,4.6),"zinc")
    for z in (-2.67,-1.24,.52,1.81):
        m.box((-2.02,3.97,z),(.074,1,.074),"yellow")
    for y in (3.99,4.46):
        m.box((-2.02,y,-.44),(.074,.073,4.56),"yellow")
    # Triangulated sides narrow together at the hoisting sheave.
    root,tip = (0,4.12,1.17),(0,10.43,14.06)
    top = (0,8.35,-.84)
    sections = 9
    for side in (-1,1):
        m.span((side*.79,4.32,-2.65),top,.15,.19,"yellow")
        m.span((side*.79,4.11,1.14),top,.15,.21,"yellow")
        m.pipe(top,shift(art.lerp(root,tip,.86),(X,.2*side),(Y,.32)),.071,"iron",6)
        def chord(i,level):
            t = i/sections
            return shift(art.lerp(root,tip,t),(X,side*(.60-.44*t)),(Y,level*(.83-.59*t)))
        for i in range(sections):
            for level in (-1,1):
                m.span(chord(i,level),chord(i+1,level),.17,.17,"yellow")
            level = 1 if i%2 else -1
            m.span(chord(i,level),chord(i+1,-level),.106,.106,"yellow")
            point = chord(i,level)
            if side<0:
                m.span(point,(-point[0],*point[1:]),.088,.094,"iron")
    down = art.add(tip,(0,-7.12,0))
    for p,r in ((tip,.38),(down,.26)):
        m.pipe(shift(p,(X,-.25)),shift(p,(X,.25)),r,"iron",12)
    for dz in (-.19,.19):
        m.pipe(shift(tip,(Z,dz)),shift(down,(Z,dz)),.066,"iron",6)
    m.box(down,(.44,.68,.52),"yellow")
    m.box(shift(tip,(Y,.35)),(.29,.23,.26),"sodium")
    hook = [(0,y,z) for y,z in [(-.23,0),(-.58,0),(-.79,.16),(-1.04,.04),(-.98,-.24)]]
    m.tube([art.add(p,down) for p in hook],.082,"iron",7)
    return m


def trawler():
    """Inshore trawler at the piles. Loft the hull from the square stern to a raked stem."""
    m = Yard()
    stations = [(-8,1.91,1.72),(-7.3,2.25,1.58),(-5.4,2.53,1.42),(-1,2.69,1.30),
                (1,2.64,1.43),(3.8,2.40,1.67),(6,1.79,1.99),(7.7,.83,2.44),(8.64,.09,2.81)]
    rings = []
    for z,w,h in stations:
        rake = max(0,z-3)*.116
        half = [(w*.23,-1.62,z-1.6*rake),(w*.81,-.59,z-.7*rake),(w*.94,.22,z),
                (w,h-.42,z+.48*rake),(w,h-.23,z+.59*rake),(w*.99,h,z+.63*rake)]
        rings.append(half+[(-x,y,d) for x,y,d in reversed(half)])
    bands = ["oxide","oxide","navy","bone","navy","tar","navy","bone","navy","oxide","oxide","oxide"]
    for a,b in zip(rings,rings[1:]):
        for i,mat in enumerate(bands):
            j = (i+1)%len(a)
            m.face([a[i],a[j],b[j],b[i]],mat)
    for ring in (rings[0][::-1],rings[-1]):
        center = tuple(sum(axis)/len(axis) for axis in zip(*ring))
        for i in range(len(ring)):
            m.face([center,ring[i-1],ring[i]],"navy")

    # Wheelhouse with a reverse-raked windscreen and storm visor.
    m.box((0,2.35,1.62),(3.68,1.99,4.52),"bone")
    m.box((0,3.24,1.75),(3.84,.22,4.75),"navy")
    m.box((0,3.99,1.68),(3.67,1.39,4.5),"glass")
    m.box((0,4.77,1.82),(4.15,.24,5.25),"bone")
    m.box((0,4.92,1.8),(4.07,.15,5.14),"navy")
    m.face([(-1.83,3.34,3.99),(1.83,3.34,3.99),(1.83,4.64,4.32),(-1.83,4.64,4.32)],"glass")
    for x in (-1.84,-.61,.61,1.84):
        m.span((x,3.27,3.99),(x,4.69,4.34),.115,.17,"bone")
    for s in (-1,1):
        for z in (-.58,.91,2.49,3.94):
            m.box((s*1.83,3.98,z),(.14,1.47,.14),"bone")
        m.box((s*1.86,3.97,.16),(.05,1.22,1.29),"lit")
        m.box((s*1.88,2.4,.15),(.06,1.63,1.12),"door")
        for z in (1.63,2.97):
            m.pipe((s*1.77,2.56,z),(s*1.92,2.56,z),.29,"glass",12)
        # Bow rails stand directly on the flared sheer line.
        rail = []
        for ring in rings[4:]:
            x,y,z = ring[5]
            p = (s*x,y+.71,z)
            rail.append(p)
            m.pipe((s*x,y,z),p,.04,"zinc",6)
        m.tube(rail,.048,"zinc",6)
        # Stern gallows with a diagonal stay and a compact net drum.
        m.span((s*1.94,1.5,-6.14),(s*1.66,5.31,-6.91),.22,.21,"yellow")
        m.span((s*1.94,1.42,-3.96),(s*1.66,5.31,-6.91),.14,.16,"iron")
        m.pipe((s*1.20,2.31,-4.01),(s*1.38,2.31,-4.01),.98,"yellow",12)
        m.pipe((s*1.77,4.83,1.08),(0,7.99,.99),.039,"iron",6)
        m.pipe((s*1.33,2.33,-4.01),(s*1.48,2.33,-4.01),.27,"iron",9)
        m.box((s*1.58,2.12,-4.01),(.17,1.47,.36),"yellow")
        # A low pair of stern rails behind the gallows.
        m.tube([(s*1.91,1.65,-7.85),(s*1.91,2.39,-7.85),
                (s*2.39,2.11,-5.43),(s*2.56,2.08,-1.37),(s*2.56,1.33,-1.37)],.056,"iron",6)
        for z in (-5.06,-3.22):
            m.pipe((s*2.47,1.33,z),(s*2.47,2.12,z),.053,"zinc",6)
        m.pipe((s*1.63,5.21,-6.85),(s*.9,2.68,-4.06),.06,"iron",6)
        m.box((s*1.31,5.04,3.13),(.67,.27,.68),"navy")
        m.box((s*1.31,5.22,3.33),(.21,.17,.23),"lit")
    # Fenders sit outboard just above the waterline.
    for z,x in [(-5.44,-2.61),(-1.28,-2.76),(2.81,-2.56)]:
        m.pipe((x,.39,z),(x,1.26,z),.234,"rubber",10)
        m.pipe((x,1.23,z),(x,1.45,z),.209,"bone",10,tip=.07)
        m.pipe((x,1.43,z),(x+.16,2.08,z),.043,"tar",6)
    m.box((0,5.28,-6.87),(3.79,.31,.36),"yellow")
    m.pipe((-1.21,2.31,-4.01),(1.21,2.31,-4.01),.81,"tar",16)
    for z in (0,-1.04):
        m.pipe((.82,1.29,z),(.82,5.86,z-.44),.23,"iron",10)
    m.pipe((0,4.93,1.63),(0,8.70,.89),.14,"bone",10,tip=.072)
    m.pipe((-1.59,6.45,1.33),(1.59,6.45,1.33),.084,"zinc",8)
    m.box((0,6.64,1.34),(1.79,.23,.49),"bone")
    m.pipe((0,8.68,.89),(0,8.92,.89),.11,"sodium",9)
    m.pipe((0,7.86,1.07),(0,5.44,-6.89),.044,"iron",6)
    m.pipe((1.46,4.93,2.29),(1.54,7.55,2.4),.038,"iron",6)
    # A life ring against the wheelhouse and the hand rail beneath the windows.
    ring = [(-1.99,2.51+.44*cos(tau*i/16),1.68+.44*sin(tau*i/16)) for i in range(16)]
    for i in range(16):
        m.pipe(ring[i-1],ring[i],.115,"oxide" if i%4 else "bone",7)
    m.pipe((-1.95,3.24,-.56),(-1.95,3.24,3.87),.049,"zinc",6)
    for z,h,target in [(-6.25,1.72,-9.5),(5.72,2.23,8.5)]:
        m.pipe((1.81,h-.52,z),(1.81,h+.14,z),.11,"iron",7)
        m.tube([(1.81,h,z),(3,h-.14,(z+target)/2),(4.11,DECK+.37,target)],.053,"tar",6)
    return m


def breakwater():
    """A low rubble-mound spine behind the sheltered repair berth."""
    m = Yard()
    rng = Random(452)
    for i in range(90):
        x = i*.48
        z = .17*x+rng.uniform(-2.2,2.2)
        radius = rng.uniform(.87,2.77)
        height = rng.uniform(.34,.98)*radius*(1-.38*x/43)
        material = rng.choice(("iron","tar","iron","stone","iron"))
        start = rng.random()*tau
        count = rng.randint(5,8)
        edges = [start+(k+rng.uniform(-.26,.26))*tau/count for k in range(count)]
        lower = [(x+radius*cos(a),-1.42,z-radius*sin(a)) for a in edges]
        for size,y in ((1.02,.37),(.58,.88)):
            ring = [(x+size*radius*cos(a),height*(y+rng.uniform(-.16,.16)),z-size*radius*sin(a))
                    for a in edges]
            for j in range(count):
                m.face([lower[j-1],lower[j],ring[j],ring[j-1]],material)
            lower = ring
        for j in range(count):
            m.face([(x,height,z),ring[j-1],ring[j]],material)
    return m


def build(lines,body):
    coatings()

    def place(ident,model,name,description,position,yaw=0,*,copies=()):
        model.mesh.export(name,description,normal_map="yardrelief",finish_map="yardwear",assembly=True)
        size = tuple(max(col)-min(col) for col in zip(*model.mesh.edges))
        for key,pos in enumerate((position,*copies),ident):
            body(key,size,pos,art.turn(yaw))
            lines.extend([f"{key}.collision off",f"{key}.model models/{name}.gltf"])
            if model.lit:
                lines.append(f"{key}.emission 9 6 3 mask")

    place(700,wharf(),"yardpier","Repair apron on timber piles with fenders and mooring bitts",
          (40,DECK,-260))
    place(701,shed(),"yardshed","Corrugated slip shed, galvanized roof, vent stack and lean-to",
          (37.5,DECK,-265))
    place(702,crane(),"yardcrane","Pedestal crane with lattice boom suspended by a backstay",
          (47.5,DECK,-249),.52)
    place(703,trawler(),"yardboat","Pot and net boat with a raked stem, drum and fishing gallows",
          (22.52,0,-264))
    flood = Yard()
    flood.box((0,.12,0),(.68,.21,.49),"iron")
    flood.box((0,-.084,0),(.59,.22,.41),"sodium")
    place(704,flood,"yardlamp","Sodium downlights beneath the loading canopy and on the quay",
          (35.02,DECK+4.81,-255.45),copies=((39.98,DECK+4.81,-255.45),(41.95,DECK+5.88,-250.27)))
    for ident in (704,705,706):
        lines.append(f"{ident}.light 1 .58 .23 63000 8")
    place(707,breakwater(),"yardmole","Weathered stone arm curving around the outer berth",
          (52,0,-268))
