"""Recovery 07 cab. A stamped dash, cable instruments and a live steering wheel."""
from math import cos, hypot, pi, sin, tau
from random import Random

from workshop import Part, Z, art, shift


# Base colour, perceptual roughness, metallic, lamp mask. The lower two rows
# include face printing, drawn at the same resolution as the surface maps.
MATERIALS = {
    "vinyl": ("363d40",146,4,0), "seat": ("353538",124,4,0),
    "black": ("0e1316",189,0,0), "steel": ("929da0",93,174,0),
    "metal": ("414b50",102,126,0), "orange": ("ff7527",109,24,0),
    "seam": ("c09f72",147,0,0), "knob": ("161d20",112,8,0),
    "tach": ("10181a",73,38,0), "pull": ("12191b",73,38,0),
    "radio": ("0e211e",62,82,0), "tag": ("192020",136,13,0),
    "needle": ("ff5426",92,15,222), "amber": ("ffc565",73,23,214),
    "glint": ("dedbc8",59,184,97), "drive": ("0f171b",74,55,0),
}
TILE = 192
PRINTS = ("tach","pull","drive","radio","tag")
# Single-stroke lettering on the scales, the receiver and the gear drum.
GLYPH = {
    "0":"103041453616050110", "1":"02102026 0636", "2":"0110304142050646",
    "3":"004023334445361605", "5":"400003334445361605", "7":"004016",
    "A":"060110304146 0343", "C":"401001051646",
    "D":"00063645413000", "E":"40000646 0333", "H":"0006 4046 0343",
    "I":"0040 2026 0646", "k":"0006 420446", "L":"000646", "M":"0600234046",
    "N":"06004640", "O":"103041453616050110", "P":"06003041423303",
    "R":"06003041423303 1346", "T":"0040 2026", "X":"0046 4006",
}


def printing():
    """Lay out two circular scales with a three-radian sweep, plus radio presets."""
    honey, chalk, red, mint = "ffbd63","f9e3b2","ff4820","99f0ca"
    ink = {}

    def line(x,y,u,v,size,colour,power=195):
        dx,dy = u-x,v-y
        steps = int(2*hypot(dx,dy))+1
        radius = size*.5
        rgb = art.rgb(colour)
        for k in range(steps+1):
            a,b = x+dx*k/steps,y+dy*k/steps
            for i in range(int(a-radius),int(a+radius)+2):
                for j in range(int(b-radius),int(b+radius)+2):
                    coverage = min(1.,radius+.5-hypot(i-a,j-b))
                    if coverage>0:
                        address = (tile,i,j)
                        if coverage>ink.get(address,(0,))[0]:
                            ink[address] = coverage,rgb,power

    def label(word,x,y,width,stroke,colour,power=175):
        for k,c in enumerate(word):
            if c==" ":
                continue
            left = x+(k-(len(word)-1)*.5)*width*1.55-width*.5
            for path in GLYPH[c].split():
                p = [(left+int(a)*width/4,y+(int(b)-3)*width/4)
                     for a,b in zip(path[::2],path[1::2])]
                for a,b in zip(p,p[1:]):
                    line(*a,*b,stroke,colour,power)

    # HUD revs and line_bar use 2,500 rpm and 25.96 kN for 1.0.
    # Tension can briefly exceed that scale before the line parts.
    for tile,limit,warning,last in [("tach",25,22,25),("pull",25.96,16.7,31)]:
        def point(i,r):
            angle = 3*(i/limit-.5)
            return 96+r*sin(angle),96-r*cos(angle)
        for i in range(last+1):
            colour = red if i>=warning else chalk
            line(*point(i,85),*point(i,72 if i%5==0 else 78),3 if i%5==0 else 1.65,colour)
            if i%5==0:
                x,y = point(i,55)
                label(str(i),x,y+(13 if i==0 or i==last else 0),8.4,2.1,colour)
        for i in range(96):
            high = i*last/96>warning
            line(*point(i*last/96,90),*point((i+1)*last/96,90),2.6 if high else 1.2,
                 red if high else honey)
        label("RPM" if tile=="tach" else "LINE",96,122,11,2.6,honey if tile=="tach" else mint)
        label("X100" if tile=="tach" else "kN",96,142,8.5,2.1,chalk)
    tile = "radio"
    label("CH",40,97,14,3.8,mint,135)
    label("07",108,96,23,4.7,mint,135)
    for i in range(5):
        line(150+i*5,110,150+i*5,105-i*6,2.8,mint,135)
    tile = "drive"
    label("D",51,96,47,10,mint,202)
    label("R",142,96,47,10,honey,230)
    tile = "tag"
    label("NORTH REACH",96,96,10,2.35,chalk,56)
    label("P",44,42,24,5.4,honey,242)
    for i in range(32):
        a,b = tau*i/32,tau*(i+1)/32
        line(44+30*cos(a),42+30*sin(a),44+30*cos(b),42+30*sin(b),4.5,honey,242)
    # A line taken around a snatch block, below the selector.
    for y in (18,63):
        line(126,y,166,y,6,mint,225)
    for x in (132,160):
        line(x,18,x,63,5.3,mint,225)
    for y in (26,36,46):
        line(132,y,160,y+9,4,mint,225)
    line(160,54,180,54,6,mint,225)
    return ink


def textures():
    ink = printing()
    rng = Random(827)
    maps = [],[],[]
    for row in range(4):
        for j in range(TILE):
            albedo, bump, finish = bytearray(),bytearray(),bytearray()
            for mat in list(MATERIALS)[row*4:row*4+4]:
                tint,rough,metal,glow = MATERIALS[mat]
                colour = bytes.fromhex(tint)
                for i in range(TILE):
                    fine = rng.uniform(-1,1)
                    dx,dy = 2*fine,0
                    shade = fine*4
                    paint,lamp = colour,glow
                    if mat in ("vinyl","seat","black"):
                        grain = sin(i+.23*j)+cos(j*.73-.3*i)+sin(.29*(i+j)+cos(.51*i))
                        shade = (grain*2+8*fine)*(.45 if mat=="black" else 1)
                        dx,dy = shade*1.7,fine*11-grain
                    elif mat in ("steel","metal"):
                        shade += 5*sin(.74*j)+3*cos(.33*j)+1.4*cos(.07*i+.05*j)
                        dy = 6*cos(.74*j)
                    elif mat == "knob":
                        shade += 10*sin(tau*i/12)
                        dx = 48*cos(tau*i/12)
                    elif mat in PRINTS:
                        shade = 3*sin((i+j)*.04)+fine*2
                        if mat in ("tach","pull"):
                            shade += max(0,19-.54*abs(j+.33*i-97))
                            shade -= min(9,hypot(i-96,j-96)*.13)
                        elif mat=="radio":
                            shade += 8*sin(.06*i)+5*cos(.03*j)-7*(j%3==0)
                        mark = ink.get((mat,i,j))
                        if mark:
                            opacity,rgb,power = mark
                            paint = art.lerp(paint,rgb,opacity)
                            lamp = round(opacity*power)
                    albedo.extend(min(255,max(0,round(c+shade))) for c in paint)
                    bump.extend((128+round(dx),128+round(dy),249))
                    finish.extend((lamp,round(rough+fine*8),metal))
            for data,line in zip(maps,(albedo,bump,finish)):
                data.append(line)
    for name,pixels in zip(("cabtrim","cabgrain","cabfinish"),maps):
        art.png(name,4*TILE,4*TILE,pixels)


class Cab(Part):
    def __init__(self):
        self.mesh = art.Mesh("cabtrim")

    def face(self,points,mat,flip=False,normals=None,uvs=None):
        row,col = divmod(list(MATERIALS).index(mat),4)
        src = uvs
        if mat not in PRINTS:
            # Project every chamfer at a fixed texel density so its narrow
            # triangles never sample the backlit portion of the atlas.
            normal = art.normal(*points[:3])
            axes = sorted(range(3),key=lambda d:abs(normal[d]))[:2]
            def projected(axis):
                samples = [v[axis] for v in points]
                lo,hi = min(samples),max(samples)
                scale = .90/max(.15,hi-lo)
                return [.5+scale*(s-(lo+hi)*.5) for s in samples]
            src = zip(*(projected(d) for d in sorted(axes)))
        uv = [((col+u)/4,(row+v)/4) for u,v in src]
        self.mesh.face(points,uv=uv,normals=normals)

    def label(self,center,size,mat,window):
        x,y,z = center
        w,h = size
        left,top,right,bottom = window
        self.face([(x+i*w/2,y+j*h/2,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],mat,
                  uvs=[(left,bottom),(right,bottom),(right,top),(left,top)])

    def housing(self,center,size,corner,mat):
        """Pressed corners and a chamfer around the front edge."""
        x,y,z = center
        w,h,d = size
        bevel = min(.004,d*.22,corner*.5)
        def ring(depth,b):
            u,v,r = w/2-b,h/2-b,corner-b
            return [(x+i,y+j,z+depth) for i,j in
                    [(-u+r,-v),(u-r,-v),(u,-v+r),(u,v-r),(u-r,v),(-u+r,v),(-u,v-r),(-u,-v+r)]]
        self.shell([ring(-d/2,0),ring(d/2-bevel,0),ring(d/2,bevel)],[mat,mat],mat,mat)

    def export(self,name,description):
        self.mesh.export(name,description,normal_map="cabgrain",finish_map="cabfinish",assembly=True)


COLUMN = (-.43,.582,-.593)
GAUGES = [("tach",(-.512,.644,-.739),"revs"),("pull",(-.348,.644,-.739),"line_bar")]


def bezel(cab,center,mat):
    """Deep return on the bezel keeps the tick marks out of direct sun."""
    n = 48
    rings = []
    for r,z,metal in [(.060,-.024,None),(.060,-.012,"black"),(.059,-.009,"metal"),
                      (.057,-.008,"steel"),(.055,-.009,"metal"),(.053,-.014,"black")]:
        ring = [art.add(center,(r*cos(tau*i/n),r*sin(tau*i/n),z)) for i in range(n)]
        if rings:
            prev = rings[-1]
            for i in range(n):
                cab.face([prev[i-1],prev[i],ring[i],ring[i-1]],metal)
        rings.append(ring)
    p = shift(center,(Z,-.014))
    for i in range(n):
        uv = [(.5,.5)]+[(.5+.495*cos(tau*k/n),.5-.495*sin(tau*k/n)) for k in (i-1,i)]
        cab.face([p,ring[i-1],ring[i]],mat,uvs=uv)


def pointer():
    m = Cab()
    # Both hands sit 1.5 radians counterclockwise of vertical at zero.
    axis = (-sin(1.5),cos(1.5),0)
    across = (-axis[1],axis[0],0)
    def profile(z):
        return [shift((0,0,z),(axis,a),(across,b))
                for a,b in [(-.006,-.002),(.046,-.00095),(.046,.00095),(-.006,.002)]]
    m.shell([profile(-.0132),profile(-.012)],["needle"],"needle","needle")
    m.pipe((0,0,-.015),(0,0,-.01),.0064,"black",16)
    m.pipe((0,0,-.01),(0,0,-.008),.004,"steel",16,tip=.003)
    return m


def handwheel():
    """Leather rim, orange centre index and a pressed three-spoke hub."""
    m = Cab()
    slices,sides = 112,20
    def vertex(i,j):
        a,b = i*tau/slices,j*tau/sides
        spoke = (cos(a),sin(a),0)
        normal = art.add(art.mul(spoke,cos(b)),art.mul(Z,sin(b)))
        grip = .0156+.004*cos(a)**6
        return shift((0,0,0),(spoke,.205),(normal,grip)),normal
    rings = [[vertex(i,j) for j in range(sides)] for i in range(slices)]
    for i in range(slices):
        stripe = abs(i-.5-slices/4)
        leather = "orange" if stripe<1 else "seat"
        for j in range(sides):
            points,normals = zip(rings[i-1][j-1],rings[i][j-1],rings[i][j],rings[i-1][j])
            m.face(points,leather,normals=normals)
        # Short diagonal saddle stitches catch the light on the inside radius.
        if stripe>=1:
            a = vertex(i-.92,6.35)[0]
            b = vertex(i-.25,6.92)[0]
            m.span(a,b,.0011,.0011,"seam")
    for a in (0,pi,-pi/2):
        along = (cos(a),sin(a),0)
        across = (-sin(a),cos(a),0)
        m.box(art.mul(along,.122),(.159,.066,.04),"seat",(along,across,Z))
        m.box(shift((0,0,.02),(along,.118)),(.116,.043,.007),"metal",(along,across,Z))
        for t in (.111,.138,.162):
            p = art.mul(along,t)
            m.pipe(shift(p,(Z,.022)),shift(p,(Z,.024)),.008,"black",10)
    m.pipe((0,0,-.162),(0,0,.011),.029,"black",24,tip=.055)
    m.pipe((0,0,.009),(0,0,.033),.069,"metal",32,tip=.066)
    m.pipe((0,0,.031),(0,0,.045),.065,"seat",32,tip=.062)
    return m


def instrument_panel(cab):
    def profile(z,top):
        return [(-.65,.51,z),(-.21,.51,z),(-.21,top-.041,z),(-.251,top,z),
                (-.609,top,z),(-.65,top-.041,z)]
    cab.shell([profile(-1.107,.608),profile(-.782,.712)],["vinyl"],"seat","black")
    cab.box((-.43,.623,-.778),(.397,.165,.019),"black")
    cab.box((-.43,.713,-.772),(.346,.012,.08),"seat")
    for s in (-1,1):
        cab.span((-.43+s*.171,.713,-.772),(-.43+s*.214,.671,-.772),.08,.014,"seat")
    for name,p,_ in GAUGES:
        bezel(cab,p,name)
    for x in (-.629,-.231):
        for y in (.574,.68):
            cab.pipe((x,y,-.780),(x,y,-.765),.006,"steel",10)
            cab.box((x,y,-.764),(.008,.002,.003),"black")
    cab.box((-.43,.668,-.758),(.046,.065,.017),"metal")
    cab.box((-.43,.668,-.744),(.044,.064,.012),"black")
    for x in (-.444,-.416):
        cab.housing((x,.622,-.746),(.026,.026,.014),.004,"metal")
        cab.box((x,.622,-.738),(.021,.021,.005),"black")


def receiver(cab):
    """Weatherproof marine radio recessed into a rubber mounting collar."""
    x = -.052
    cab.housing((x,.593,-.892),(.282,.162,.13),.017,"vinyl")
    cab.housing((x,.598,-.827),(.266,.144,.024),.014,"metal")
    cab.housing((x,.603,-.815),(.255,.125,.014),.011,"black")
    cab.housing((x,.628,-.807),(.166,.059,.011),.008,"metal")
    cab.housing((x,.628,-.801),(.156,.051,.009),.007,"black")
    cab.label((x,.628,-.796),(.133,.041),"radio",(.04,.33,.96,.67))
    for s in (-1,1):
        cx = x+s*.102
        for z,r,h,mat in [(-.812,.022,.006,"steel"),(-.806,.019,.022,"knob"),
                          (-.786,.017,.006,"metal"),(-.782,.014,.004,"black")]:
            cab.pipe((cx,.627,z),(cx,.627,z+h),r,mat,24)
        for i in range(5):
            angle = .76*i-1.52
            p = (cx+.026*sin(angle),.627+.026*cos(angle),-.806)
            cab.box(p,(.002,.003,.004),"seam")
        cab.span((cx+s*.002,.632,-.777),(cx+s*.005,.641,-.777),.002,.003,"amber")
    for i in range(6):
        cx = x+(i-2.5)*.037
        cab.housing((cx,.575,-.805),(.034,.024,.013),.004,"vinyl")
        cab.box((cx,.58,-.797),(.014,.0024,.002),"amber" if i==3 else "steel")
    cab.housing((x,.665,-.809),(.139,.015,.008),.003,"metal")
    cab.label((x,.665,-.804),(.119,.014),"tag",(.04,.423,.96,.577))


def rain(cab):
    """Salt spray beyond the wipers. Model the edges, leaving the centres clear."""
    rng = Random(774)
    for _ in range(64):
        x,y = rng.uniform(-.832,-.039),rng.uniform(.608,1.116)
        if -.741<x<-.128 and y<1.06 and hypot(x+.073,y-.501)<.734:
            continue
        if rng.random()<.25:
            x = rng.uniform(.048,.346)
        for i in range(rng.randint(2,5)):
            u,v = (x,y) if not i else (x+rng.uniform(-.025,.025),y+rng.uniform(-.04,.04))
            r = rng.uniform(.0021,.0042) if not i else rng.uniform(.0011,.0022)
            stretch = rng.uniform(1,1.6) if not i else 1
            def rim(k,b):
                c,s = cos(k*tau/12),sin(k*tau/12)
                h = v+r*b*s*(stretch if s>0 else 1)
                return u+r*b*c*(1-.18*s),h,-1.22+.57*(h-.526)+r*(1-b)
            inner = [rim(k,.8-.36*max(0,-sin(k*tau/12))**3) for k in range(12)]
            for k in range(12):
                mat = "glint" if k in (4,9,10) else "metal"
                cab.face([rim(k-1,1),rim(k,1),inner[k],inner[k-1]],mat)


def grab(cab):
    """A ribbed grab handle on two bent steel supports."""
    low,high = (-.872,.70,-1.079),(-.858,1.061,-.86)
    a = art.add(low,(.028,.002,.112))
    b = art.add(high,(.028,-.076,.071))
    for base,bend,other in ((low,a,b),(high,b,a)):
        cab.box(base,(.059,.063,.071),"black")
        start = art.lerp(bend,base,.34)
        end = art.lerp(bend,other,.13)
        cab.pipe(base,start,.014,"metal",16)
        side = art.unit(art.cross(art.sub(bend,start),art.sub(end,bend)))
        for i in range(9):
            t = i/8
            p,q = art.lerp(start,bend,t),art.lerp(bend,end,t)
            c = art.lerp(p,q,t)
            up = art.cross(art.unit(art.sub(q,p)),side)
            ring = [shift(c,(side,.014*cos(tau*j/16)),(up,.014*sin(tau*j/16))) for j in range(16)]
            if i:
                for j in range(16):
                    cab.face([prev[j-1],prev[j],ring[j],ring[j-1]],"metal")
            prev = ring
        cab.pipe(art.lerp(bend,other,.12),art.lerp(bend,other,.15),.018,"steel",16)
    cab.pipe(art.lerp(a,b,.14),art.lerp(a,b,.86),.017,"seat",16)
    for t in (.15,.824):
        cab.pipe(art.lerp(a,b,t),art.lerp(a,b,t+.026),.019,"orange",16)
    for t in (.22,.30,.38,.46,.54,.62,.70,.78):
        cab.pipe(art.lerp(a,b,t),art.lerp(a,b,t+.021),.0177,"black",16)


def trim():
    m = Cab()
    m.box((0,.525,-.976),(1.74,.066,.388),"seat")
    m.box((0,.524,-.702),(1.74,.056,.205),"vinyl")
    for x in (-.763,.209):
        m.housing((x,.592,-.834),(.183,.15,.142),.016,"vinyl")
        m.housing((x,.607,-.758),(.152,.091,.022),.013,"steel")
        m.housing((x,.607,-.747),(.145,.084,.013),.012,"black")
        for i in range(6):
            w = .123 if i in (0,5) else .133
            m.box((x,.574+i*.0134,-.735),(w,.0056,.015),"metal")
            m.box((x,.576+i*.0134,-.727),(w,.0016,.002),"steel")
        m.housing((x+.017,.609,-.721),(.039,.015,.013),.003,"vinyl")
        for dx in (-.006,0,.006):
            m.box((x+.017+dx,.609,-.714),(.002,.011,.002),"metal")
    # Rubber seals along the two windscreen panes.
    m.span((-.873,.517,-1.199),(-.851,1.123,-.849),.065,.047,"seat")
    m.span((-.874,.518,-1.172),(-.858,1.124,-.837),.046,.044,"metal")
    m.box((-.871,.563,-.62),(.036,.13,.83),"vinyl")
    m.box((-.87,.625,-.62),(.036,.034,.83),"seat")
    m.span((0,.558,-1.21),(0,1.14,-.871),.047,.022,"seat")
    m.span((0,.558,-1.196),(0,1.133,-.868),.035,.011,"black")
    m.span((0,.558,-1.188),(0,1.133,-.86),.024,.007,"metal")
    m.box((-.238,1.138,-.827),(1.19,.028,.098),"seat")
    grab(m)
    instrument_panel(m)
    receiver(m)
    rain(m)
    return m


def signal(x0,x1):
    m = Cab()
    m.box((0,0,0),(.021,.021,.007),"black")
    m.face([(.01,-.01,-.004),(-.01,-.01,-.004),(-.01,.01,-.004),(.01,.01,-.004)],"tag",
           uvs=[(x0,.40),(x1,.40),(x1,.03),(x0,.03)])
    return m


def gear_drum():
    m = Cab()
    m.box((0,0,0),(.04,.055,.011),"black")
    m.label((0,0,.006),(.031,.041),"drive",(.05,.205,.48,.795))
    m.face([(.0155,-.0205,-.006),(-.0155,-.0205,-.006),(-.0155,.0205,-.006),(.0155,.0205,-.006)],"drive",
           uvs=[(.52,.795),(.95,.795),(.95,.205),(.52,.205)])
    return m


def build(lines):
    textures()
    trim().export("cab","Driver side dashboard, engine instruments, radio and stamped cabin surrounds")
    handwheel().export("helm","Leather three-spoke steering wheel with centre stripe")
    pointer().export("gaugehand","Backlit orange instrument pointer with steel centre pin")
    gear_drum().export("geardrum","Rotating drive and reverse selector indicator")

    signal(.045,.413).export("park","Handbrake indicator")
    signal(.565,.953).export("coupled","Winch spool indicator")

    def mount(key,name,at=(0,0,0),drive=None,emission="2.35 2.2 1.8"):
        # A mount shows on any nonzero value. In the C view the exterior
        # glass and bodywork occlude it. The default chase omits it entirely.
        lines.extend([f"{key}.mount 2",f"{key}.model models/{name}.gltf",
                      f"{key}.position "+art.numbers(at),f"{key}.show view"])
        if emission:
            lines.append(f"{key}.emission {emission} mask")
        if drive:
            # The wheel has 3:1 travel. Gauge needles sweep three radians
            # per unit and the telltales flip almost half a turn.
            lines.append(f"{key}.rotate "+" ".join([drive]*3))

    mount(31,"cab")
    mount(32,"helm",COLUMN,"-z angle",None)
    for i,(_,at,value) in enumerate(GAUGES):
        mount(33+i,"gaugehand",at,"-z "+value)
    mount(35,"geardrum",(-.43,.668,-.730),"y reverse")
    mount(36,"park",(-.444,.622,-.731),"y truck_parked")
    mount(37,"coupled",(-.416,.622,-.731),"y hooked")
