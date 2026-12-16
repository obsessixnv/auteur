"""Luminous metalwork, fractured circles and trails for Vesper Keep."""
from math import cos, pi, sin, tau
from random import Random

from cantor_art import Form, MATS, art, add

# The last channel scales the surface's emitted light. A dark rim preserves
# depth and helps the brightest strokes read on pale stone.
INK={
    "gold":("ffc75a",192), "pearl":("ffedac",244), "bronze":("d46b20",115), "copper":("85361d",63),
    "blood":("f20531",151), "rubrum":("b20327",107), "coal":("660926",34), "hot":("ff3c24",211),
    "ice":("adf9ff",211), "blue":("58aaf4",121), "smoke":("738fa7",46), "mint":("61ffbc",165),
    "bone":("dfba91",39), "ash":("443040",4), "ember":("ed4427",104), "wine":("ff358a",169),
}


def paint():
    n=24
    rng=Random(57391)
    layers=[[],[],[]]
    colors=list(INK.values())
    for y in range(n*4):
        rows=[bytearray(),bytearray(),bytearray()]
        for rgb,heat in colors[4*(y//n):4*(y//n+1)]:
            for x in range(n):
                b=rng.uniform(.87,1)
                rows[0].extend(round(c*b) for c in bytes.fromhex(rgb))
                rows[1].extend((128,128,255))
                rows[2].extend((round(heat*b),119,79))
        for layer,row in zip(layers,rows,strict=True):
            layer.append(row)
    for name,pixels in zip(("ink","face","heat"),layers,strict=True):
        art.png("rite_"+name,n*4,n*4,pixels)


class Flame(Form):
    def __init__(self):
        self.mesh=art.Mesh("rite_ink")

    def face(self,points,material,*args,**kwargs):
        super().face(points,MATS[list(INK).index(material)],*args,**kwargs)

    def save(self,name,description):
        self.mesh.export("rite_"+name,description,normal_map="rite_face",
                         finish_map="rite_heat",assembly=True)

    def shard(self,a,b,width,color):
        self.tube([a,art.lerp(a,b,.31),b],[width*.13,width,width*.055],color,4,True)


def _at(a,r,y):
    return r*sin(a),y,-r*cos(a)


def _boundary():
    m=Flame()
    # Each joint is on the specified radius, with the ends curved away
    # from the tangent. The short inner stroke always points into danger.
    m.tube([(-.62,0,.071),(-.13,0,.003),(.06,0,.002),(.62,0,.071)],
           [.009,.028,.026,.008],"blood",4,True)
    m.shard((.0,.008,-.017),(.0,.012,.205),.027,"hot")
    m.save("rim","A curved scarlet edge and an inward-pointing drop")
    m=Flame()
    for s in (-1,1):
        m.shard((s*.115,0,.162),(0,.018,-.203),.019,"blood")
    m.shard((0,.019,.082),(0,.028,-.142),.018,"hot")
    m.save("arrow","A marker along the edge of a committed attack")
    m=Flame()
    for j in range(5):
        a=tau*j/5
        m.shard(_at(a,.084,.012),_at(a,.636,.03),.023,"rubrum")
        path=[_at(a+.096+.983*i/9,.351+.109*sin(i*pi/9),.012) for i in range(10)]
        m.tube(path,[.005+.014*sin(pi*i/9) for i in range(10)],"blood",4)
        m.shard(_at(a,.566,0),_at(a,.674,.243),.021,"ember")
        m.tube([_at(a+.066+.217*i,.827,.008) for i in range(6)],
               [.007,.011,.018,.016,.009,.005],"rubrum",4)
        for side in (-1,1):
            m.shard(_at(a,.798,.015),_at(a+side*.198,1.121,.017),.014,"blood")
    m.gem((0,.046,0),.046,.11,"hot")
    m.save("sigil","A five-fold hinge opening beneath the marked target")
    m=Flame()
    for j in range(4):
        a=tau*j/4
        m.shard(_at(a,.169,.011),_at(a,.087,.448),.026,"hot")
        m.shard(_at(a,.081,.367),_at(a,.033,.736),.014,"blood")
    m.save("lock","Four flames at the centre of a locked strike")
    m=Flame()
    for j in range(6):
        x=(j-2.5)*.107
        m.shard((x,.012,.16),(x+.063,.28+.154*cos(j*2.7),-.163),
                .024,"hot" if j%2 else "blood")
        m.shard((x+.036,.031,.225),(x+.017,.136,-.312),.011,"ember")
    m.save("crest","Short flames rising between the advancing edges of the wave")


def _trail(name,radius,span,hostile):
    m=Flame()
    rng=Random(170+round(100*radius))
    n=42 if radius>2.65 else 31
    colors=("hot","blood","rubrum","coal") if hostile else ("pearl","gold","bronze","copper")
    def centre(t,d=0,h=0):
        a=span*(1-2*t)
        r=radius*(.76+.225*sin(pi*(.048+.843*t))+.041*t)+d
        return _at(a,r,h+radius*(.128-.249*t+.043*sin(pi*t*2)))
    # The band has thickness, a bright cutting rim and two fraying wakes.
    for j in range(4):
        def edge(u,v):
            fall=sin(pi*u)**.74
            wave=sin(9*u+1.6*j)
            y=(v-.5)*(.005+(.092 if j==1 else .043)*fall)+.028*wave
            return centre(u,-.064*j+.023*wave,y-.027*j+.033*wave*fall*j)
        m.grid(edge,n,1,colors[j],back=True)
    for j in range(3):
        path=[centre(t/n,(.055+.064*j)*sin(2.7*pi*t/n+1.489*j),
                     .074*cos(2*pi*t/n+2.17*j)) for t in range(n+1)]
        m.tube(path,[.002+.014*sin(pi*t/n) for t in range(n+1)],colors[j],4)
    for j in range(23):
        t=rng.uniform(.08,.98)
        a=centre(t,rng.uniform(-.238,.174),rng.uniform(-.13,.098))
        b=add(a,(-.119*cos(span*(1-2*t)),rng.uniform(-.106,.094),-.124*sin(span*(1-2*t))))
        m.shard(a,b,rng.uniform(.006,.018),colors[j%3])
    m.save(name,"Folded ribbons with a bright edge and a spray of metal")


def _pillar():
    m=Flame()
    rng=Random(8830)
    # A thin broken spine, with six twisting tongues climbing the shaft.
    for j in range(6):
        a=j*tau/6
        path=[]
        for k in range(12):
            u=k/11
            r=.19+.297*(1-u)**5+.125*sin(13*u+1.17*j)
            path.append(_at(a+u*(4.4+j*.13),r,8.88*u+.035))
        m.tube(path,[.027+.043*(1-k/11) if k<11 else .006 for k in range(12)],
               "blood" if j%2 else "rubrum",4,True)
    m.tube([_at(.9*k,.043,.019+1.12*k) for k in range(9)],
           [.082,.071,.061,.071,.094,.021,.051,.041,.008],"hot",5,True)
    for j in range(14):
        a=j*2.39
        p=_at(a,rng.uniform(.24,.56),.021)
        m.shard(p,_at(a+.226,rng.uniform(.31,1.12),rng.uniform(.61,2.77)),
                rng.uniform(.027,.051),"blood" if j%2 else "hot")
    m.save("pillar","A column of six twisting flames and a narrow molten spine")
    m=Flame()
    for j in range(11):
        a=j*2.4
        y=rng.uniform(.093,1.74)
        r=rng.uniform(.059,.57)
        m.shard(_at(a,r,y),_at(a+.182,r*.68,y+rng.uniform(.156,.616)),
                rng.uniform(.008,.028),"ember" if j%2 else "hot")
    m.save("shower","Falling cinders above the mark")


def _flare(name,palette):
    m=Flame()
    rng=Random(35569)
    for i in range(17):
        a=2.4*i
        h=rng.uniform(-.467,.841)
        length=rng.uniform(.298,.889)
        start=_at(a,.034,h*.024)
        end=_at(a,length*(1-abs(h)*.67),h*length)
        m.shard(start,end,.014+.027*rng.random(),palette[i%3])
    m.orb((0,0,0),(.077,.101,.084),palette[0],7,4)
    m.save(name,"Needles of light radiating from the point of contact")


def _halo(name,colors,r):
    m=Flame()
    for j in range(3):
        a=j*tau/3
        path=[_at(a+k*.2,r*(1+.11*sin(k*.77)),r*(.09+.39*sin(k*.5+j))) for k in range(10)]
        m.tube(path,[r*(.011+.054*sin(pi*k/9)) for k in range(10)],colors[j],4)
        m.shard(path[2],add(path[2],(0,.61*r,0)),r*.092,colors[0])
    m.save(name,"A circling thread with three flares of light")


def _burst():
    m=Flame()
    rng=Random(1837)
    for k in range(15):
        a=k*tau/15
        path=[_at(a+.388*i/4,4.65,.016+.103*sin(a*5+i*.1)) for i in range(5)]
        m.tube(path,[.007,.032,.039,.023,.004],"gold",4)
        for j in range(2):
            arch=[]
            for n in range(9):
                t=n/8
                radius=2.90+(1.436-.331*j)*sin(pi*t)**.68
                arch.append(_at(a+.424*t,radius,.179*sin(t*tau+j+a*3)))
            m.tube(arch,[.006+.012*sin(pi*n/8) for n in range(9)],"gold" if j else "bronze",4)
        m.shard(_at(a,3.027,.023),_at(a+.017,4.565,.139+.28*sin(a*4)),.033,
                "pearl" if k%3 else "bronze")
    m.save("chorus","A complete circle of fifteen golden arches")
    m=Flame()
    for k in range(26):
        a=k*2.4
        r=rng.uniform(.12,.95)
        y=rng.uniform(-.42,.507)
        p=_at(a,r,y)
        m.shard(p,_at(a+.024,r+.186,y+rng.uniform(.08,.391)),
                rng.uniform(.011,.041),("ash","bone","ember")[k%3])
    m.save("ash","Soot, chips of porcelain and a handful of live embers")


def geometry():
    paint()
    _boundary()
    _pillar()
    _burst()
    for name,r,span in (("quick",2.17,1.26),("final",2.54,1.82),("heavy",3.2,1.69),
                        ("small",1.454,1.161),("large",2.194,1.88),("great",3.966,2.24)):
        _trail(name,r,span,name in ("small","large","great"))
    _flare("gold",("pearl","gold","bronze"))
    _flare("scar",("hot","blood","ember"))
    _flare("frost",("ice","blue","smoke"))
    _halo("hand",("gold","pearl","bronze"),.167)
    _halo("pulse",("blood","rubrum","hot"),.39)
    _halo("grace",("ice","mint","blue"),.492)
    _halo("swell",("blood","hot","ember"),1.22)
    _halo("charge",("blood","hot","rubrum"),.258)
