"""Willow Mill, a pocket theatre cut from lacquered wood and brass."""
from math import cos,sin,pi,tau
from random import Random
from art import Toy,keeper,pine,house,image,INK,BRASS,GOLD,CREAM,RED,WOOD,BARK,BLUE,DEEP,LEAF

HONEY='ffdc71'
CORAL='ef6233'
MINT='5affcd'
TEAL='27888e'
RIVER='12658c'
SKY='202751'
IRIS='625987'
DARK='151b38'
CEDAR='9b482b'
FIRE='ffff52'

def disc(m,c,x,y,z,r,h=.05,n=16):
    m.drum(c,x,y,z,r,h,n=n,axis='z')

def radial(m,c,t,r,z,w,h,d):
    m.box(c,-sin(t)*r,cos(t)*r,z,w,h,d,roll=t)

def wheel(dest):
    m=Toy()
    disc(m,WOOD,0,0,0,.49,1.12)
    # Twelve pairs of timber spokes and a curved band of scoops on each face.
    for j in range(12):
        t=tau*j/12
        for sign in (-1,1):
            z=.36*sign
            radial(m,CEDAR,t,1,z,.17,1.33,.16)
            radial(m,BRASS,t,1.29,z,.24,.14,.19)
            radial(m,WOOD,t,1.595,z,.89,.23,.17)
            radial(m,GOLD if j==0 else RED,t,1.59,z+sign*.085,.814,.146,.055)
            radial(m,HONEY,t,1.72,z,.92,.035,.205)
            radial(m,BRASS,t,1.465,z,.79,.055,.19)
        radial(m,WOOD,t,1.76,0,.148,.467,.94)
        radial(m,CORAL,t,1.93,0,.188,.107,.99)
        radial(m,GOLD,t,1.99,0,.206,.04,1.01)
        disc(m,GOLD,-1.59*sin(t),1.59*cos(t),.51,.059,.055,8)
        radial(m,BRASS,t,.57,.45,.12,.19,.04)
        radial(m,HONEY if j==0 else 'df8942',t,.968,.45,.054,.542,.038)
    for z,r,c in ((.51,.47,BRASS),(.55,.414,HONEY),(.58,.368,DEEP),(.61,.26,TEAL),(.647,.2,GOLD),(.69,.122,CREAM)):
        disc(m,c,0,0,z,r,.07,20)
    for j in range(8):
        t=tau*j/8
        disc(m,CREAM,-.318*sin(t),.318*cos(t),.62,.036,.035,6)
    # The moving firefly is physically part of the rotor mesh.
    for j in (-1,1):
        m.box(INK,.19*j,1.692,.549,.36,.19,.067,roll=j*.61)
        m.box(CREAM,.19*j,1.692,.593,.303,.14,.04,roll=j*.61)
    disc(m,INK,0,1.545,.61,.215)
    disc(m,HONEY,0,1.545,.644,.174)
    disc(m,FIRE,0,1.553,.686,.126)
    disc(m,INK,0,1.778,.62,.103)
    for j in (-1,1):disc(m,CREAM,j*.044,1.79,.673,.021,.022,6)
    m.save(dest/'rotor')

def fittings(dest):
    # The radial bracket encloses the same angular sector as the catch test.
    m=Toy()
    for j in range(-2,3):
        t=j*.098
        radial(m,DEEP,t,2.1,0,.22,.12,.09)
        radial(m,MINT,t,2.1,.055,.209,.055,.04)
    for side in (-1,1):
        t=side*.245
        radial(m,INK,t,1.77,0,.125,.79,.081)
        radial(m,MINT,t,1.77,.052,.071,.74,.042)
        radial(m,CREAM,t,1.37,.055,.156,.085,.064)
        m.box(CREAM,side*.084,1.946,.069,.235,.085,.061,roll=.77*side)
    m.save(dest/'guide')
    m=Toy()
    for z,r,c in ((0,.295,INK),(.045,.253,BRASS),(.089,.222,DEEP),(.119,.176,DARK)):
        disc(m,c,0,0,z,r)
    for j in (-1,1):
        m.box(GOLD,0,j*.252,.085,.25,.085,.105)
        m.box(CREAM,j*.227,0,.103,.046,.063,.041)
    m.save(dest/'port')
    m=Toy()
    disc(m,GOLD,0,0,0,.241)
    for j in range(10):radial(m,HONEY,tau*j/10,.263,.017,.05,.106,.05)
    disc(m,FIRE,0,0,.047,.186)
    disc(m,CREAM,-.042,.037,.087,.107)
    for s in (-1,1):m.box(CREAM,0,0,.089,.056,.326,.034,roll=pi*(s+1)/4)
    m.save(dest/'lit')
    m=Toy()
    disc(m,INK,0,0,0,.269)
    disc(m,RED,0,0,.039,.221)
    for s in (-1,1):m.box(CREAM,.069*s,0,.074,.07,.217,.048)
    m.save(dest/'brake')
    # A two-sided curved arrow. Flip it about Y to show clockwise motion.
    m=Toy()
    for c,h,d in ((INK,.148,.03),(HONEY,.082,.061)):
        for i in range(18):
            radial(m,c,-1.47+.14*i,.539,0,.102,h,d)
        for t in (.24,1.94):
            m.box(c,-.485+.094*cos(t),.24+.094*sin(t),0,.261,h,d,roll=t)
    m.save(dest/'arrow')
    # Upright brake symbol inside the rim. Use both colour and shape.
    for name,c in (('ghost','fa4545'),('aligned',MINT)):
        m=Toy()
        disc(m,INK,0,0,0,.226,.078)
        disc(m,c,0,0,.048,.193,.054)
        disc(m,INK,0,0,.074,.147,.053)
        if name=='ghost':
            for j in (-1,1):m.box(CREAM,j*.052,0,.113,.053,.172,.03)
        else:
            m.box(MINT,-.068,-.025,.113,.117,.052,.025,roll=-.778)
            m.box(MINT,.033,.014,.113,.217,.052,.025,roll=.86)
        m.save(dest/name)
    m=Toy()
    disc(m,FIRE,0,0,0,.105)
    for side in (-1,1):m.box(CREAM,side*.094,.076,.01,.159,.059,.046,roll=.7*side)
    m.save(dest/'sparkle')
    m=Toy()
    for i in range(11):
        t=i/10
        x=-2.72+1.94*t
        y=.578+.139*sin(pi*t)-.216*t
        m.box(RIVER if i%2 else TEAL,x,y,0,.248,.142,.156,roll=.1-.5*t)
        m.box('9de6ea',x,y+.068,.047,.223,.043,.089,roll=.1-.5*t)
        if i%2:m.box(CREAM,x-.032,y+.206,.01,.093,.063,.071,roll=-t)
    m.save(dest/'jet')
    for skin,c in [('sun',RED),('moon',BLUE)]:
        m=Toy()
        keeper(m,0,0,c)
        m.save(dest/skin)

class Backed(Toy):
    """Pin separated decorations behind a painted panel or below the water."""
    def __init__(self,axis,base):
        super().__init__()
        self.axis=axis
        self.base=base

    def rivet(self,a,b):
        def behind(p):
            return tuple(self.base if i==self.axis else v for i,v in enumerate(p))
        if sum((v-w)**2 for v,w in zip(a,b))<.055:
            super().rivet(a,b)
        else:
            super().rivet(a,behind(a))
            super().rivet(behind(a),behind(b))
            super().rivet(behind(b),b)

def backdrop(dest):
    m=Backed(2,-5.7)
    m.box(SKY,0,2,-5.7,29,11,.17)
    for i,c in enumerate(('282c59','333263','433868','523d6d','634173','784873','91557b','ac6382','c97883','eb9181')):
        m.box(c,0,4.562-i*.213,-5.563,29,.217,.09)
    for x,y,z,r,c in [(-5.3,4.35,-5.49,.836,'675784'),(-5.3,4.35,-5.418,.734,'d9a377'),(-5.3,4.35,-5.35,.664,CREAM)]:
        disc(m,c,x,y,z,r,.087,32)
    rng=Random(261)
    for i in range(75):
        x,y=rng.uniform(-9,8),rng.uniform(3.2,6)
        if (x+5.3)**2+(y-4.35)**2<1:continue
        r=rng.uniform(.016,.052)
        m.box(CREAM if i%2 else HONEY,x,y,-5.398,r*1.5,r*1.5,.034,roll=.785)
    for layer in (0,1):
        for i in range(-9,10):
            x=i+(.43 if layer else 0)
            h=rng.uniform(.62,2.37)
            m.box(('443c66','30365b')[layer],x,.99,-5+layer*.6,h,h,.26,roll=.785)
    for i in range(-14,15):
        h=rng.uniform(1,3.55)
        m.drum('183650',i*.58,h*.5,-3.99,.85,h,top=.025,n=5)
    m.save(dest/'sky')

def shore(dest):
    m=Backed(1,-.28)
    for w,h,d,y,c in ((13.5,.44,6.6,-.41,BARK),(13.28,.157,6.38,-.16,BRASS),
                      (13.22,.065,6.31,-.082,GOLD),(13.15,.122,6.21,-.032,RIVER)):
        m.box(c,0,y,0,w,h,d)
    rng=Random(23)
    for i in range(95):
        x,z=rng.uniform(-6,6),rng.uniform(-1.5,3)
        m.box(rng.choice((TEAL,'3fa5ac','188bb7','164969')),x,.03,z,rng.uniform(.18,1.09),.02,.08)
    for side in (-1,1):
        for i in range(4):
            x=side*(2.76+i*.88)
            m.drum(INK,x,.08,-.57,.96,.46,.91,n=7)
            m.drum(LEAF,x,.315,-.57,.92,.09,.925,n=7)
        for i in range(3):
            m.box(WOOD,side*4.74,.396,1+i*.23,2.8,.118,.218)
        for i in (-1,1):
            x=side*4.74+i*1.132
            m.drum(BARK,x,.337,1.531,.12,.72)
            m.drum(GOLD,x,.635,1.531,.13,.09)
        for j in range(13):
            x=side*rng.uniform(2.1,5.55)
            z=rng.uniform(1.98,2.92)
            m.drum(LEAF,x,.054,z,.15,.057,n=7)
            if j%4==0:m.drum('ff9785',x,.129,z,.118,.101,.046,n=7)
    m.save(dest/'river')
    m=Backed(1,-.17)
    m.box(TEAL,0,-.17,0,.44,.06,.15)
    for j in range(36):
        x,z=rng.uniform(-2.885,2.885),rng.uniform(.247,2.302)
        m.box(rng.choice(('82dcd9','388798','74bfd3')),x,.058,z,rng.uniform(.064,.392),.013,.044)
    m.save(dest/'foam')
    m=Toy()
    m.box(WOOD,0,1.49,-1.25,.84,3.17,.67)
    disc(m,INK,0,2.06,-.8,.621,.364)
    m.box(INK,0,2.06,-1.35,5.8,.19,.34)
    m.box(CEDAR,0,3.54,-1.36,.166,1.96,.21)
    m.box(GOLD,0,4.46,-.478,.097,.097,1.8)
    for side in (-1,1):
        m.box(CEDAR,side*1.52,1.49,-1.24,.249,4.04,.21,roll=side*.703)
        m.box(WOOD,side*2.35,1.49,-.48,.186,2.73,.288)
        m.box(BRASS,side*2.35,2.675,-.032,.107,.105,.92)
        for j in range(5):
            pine(m,side*(2.16+j*.834),-2.21,rng.uniform(1.9,3.9))
    m.save(dest/'grove')

def cottages(dest):
    for side in (-1,1):
        m=Toy()
        # A timber-framed miller's lodge and a matching tiled boat house.
        x=side*4.27
        roof=RED if side<0 else BLUE
        m.box(BARK,x,.65,-.47,2,.52,1.51)
        m.box('edaa69',x,1.36,-.47,1.88,1.52,1.42)
        for i in (-1,1):
            m.box(roof,x+.56*i,2.43,-.47,1.46,.21,1.875,roll=-i*.643)
            m.box(BRASS,x+.56*i,2.33,-.47,1.53,.1,1.908,roll=-i*.643)
            m.box(INK,x+i*.848,1.44,.299,.156,1.55,.178)
            m.box(BARK,x+i*.34,1.56,.31,.52,.76,.116)
            m.box(GOLD,x+i*.34,1.56,.38,.395,.621,.067)
            m.box(CREAM,x+i*.34,1.54,.428,.03,.646,.028)
            m.box(WOOD,x+i*.34,1.54,.428,.42,.048,.028)
            m.box(roof,x+i*.34,1.16,.41,.65,.085,.21)
        m.box(BRASS,x,2.858,-.47,.15,.14,1.964)
        m.box(WOOD,x,2.02,.332,1.978,.139,.157)
        m.box(CEDAR,x+.61*side,2.781,-.65,.34,1.012,.388)
        m.box(BARK,x+.61*side,3.24,-.65,.453,.146,.522)
        disc(m,BARK,x,2.307,.415,.204)
        disc(m,HONEY,x,2.307,.479,.155)
        m.box(BARK,x,2.307,.506,.32,.052,.073)
        for i in (-1,1):
            m.box(roof,x+.552*i,2.467,-.47,1.46,.191,1.887,roll=-i*.643)
            for k in range(4):
                t=.245+.241*k
                m.box(CORAL if side<0 else TEAL,x+t*i,2.962-t*.75,-.441,.072,.062,1.926,roll=-i*.643)
            m.box(LEAF,x+i*.34,1.208,.511,.524,.116,.153)
            for j in range(-1,2):
                disc(m,'f8736c' if j else HONEY,x+i*.34+.157*j,1.263,.568,.069,.061,6)
            m.box(BRASS,x+i*.794,.658,.399,.079,.436,.132)
        m.box(CEDAR,x,.92,.376,1.818,.095,.134)
        house(m,side*5.681,-.81,roof)
        pine(m,side*2.928,.18,1.544)
        m.save(dest/('lodge' if side<0 else 'boat'))

def build(dest):
    dest.mkdir()
    image(dest/'relief.png',2,2,bytes([128,128,255]*4))
    image(dest/'lacquer.png',2,2,bytes([0,154,10]*4))
    wheel(dest)
    fittings(dest)
    backdrop(dest)
    shore(dest)
    cottages(dest)
