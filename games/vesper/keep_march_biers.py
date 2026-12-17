"""The toll has been paid for one bier. A half-burnt taper marks the other."""
from math import atan, cos, pi, sin

from keep_march_posies import bouquet
from keep_march_wake import Draper, line


def taper(m,x,y,z,height,r,lit):
    """The socket, tallow and wick all touch. Rain has guttered one side."""
    top=y+height
    m.lathe(x,z,[(y-.013,r*1.6,'lead'),(y+.017,r*1.57,'gold'),
                  (y+.056,r*1.21,'ash'),(y+.061,r*1.29,'gold'),
                  (y+.064,r,'gold'),(top,r,'ivory'),(top+.006,.59*r,'ivory'),
                  (top-.007,.19*r,'oak'),(top+.043,.105*r,'black')],6)
    for i in range(2):
        a=2.14*i+7*x+1.91*z
        u,v=x+r*.97*cos(a),z+r*.97*sin(a)
        m.pipe((u,top-.004,v),(u,top-height*(.21+.227*i),v),r*.221,'ivory',4,tip=r*.098)
    if lit:
        m.lathe(x,z,[(top+.017,r*.121,'wick'),(top+.032,r*.464,'wick'),
                     (top+.091,r*.083,'wick')],6)


def body(m,lacquer):
    """Planed oak coffin with planted runners under the foot and shoulders."""
    for side in (-1,1):
        m.box((side*.223,.182,0),(.098,.115,2.658),'ash')
        for end in (-1,1):
            x,z=side*.216,end*.957
            m.lathe(x,z,[(-.159,.088,'lead'),(.077,.081,'oak'),(.09,.092,'gold'),
                         (.128,.067,'ash'),(.136,.082,'gold'),(.237,.093,'oak')],6)
            m.span((x,.123,z),(x*.72,.279,z-.232*end),.067,.073,'oak')
    outline=[(-.279,-1.301),(.279,-1.301),(.452,.49),(.352,1.227),(-.352,1.227),(-.452,.49)]
    bands=[(.207,1.018,'oak'),(.223,1.129,'ash'),(.261,1.129,'oak'),(.284,1.067,'gold'),
           (.336,1.086,'ash'),(.35,1,'copper'),(.467,1,'oak'),(.49,1.013,'ash'),
           (.673,1.014,lacquer),(.695,1.045,'gold'),(.744,1.11,'oak'),(.789,1.11,'gold'),
           (.796,1.072,'black'),(.827,1.113,'ash'),(.858,1.106,'oak'),(.946,.901,'ash'),
           (.951,.886,'gold'),(.976,.859,lacquer)]
    for i,(h,k,tone) in enumerate(bands):
        row=[(x*k,h,z*k) for x,z in outline]
        for j in range(len(row)):
            if i:
                m.face([prev[j-1],row[j-1],row[j],prev[j]],tone)
            else:
                m.face([(0,h,0),row[j-1],row[j]],'ash')
        prev=row
    for j in range(len(row)):
        m.face([(0,h,0),row[j],row[j-1]],lacquer)
    for side in (-1,1):
        for z in (-.834,.861):
            slope=.173/1.791 if z<.49 else -.1/.737
            x=(.452+(z-.49)*slope)*1.012
            with m.at(side*x,.525,z,side*(pi/2+atan(slope))):
                m.pipe((0,.042,-.047),(0,.042,.022),.103,'iron',8)
                m.pipe((0,.042,.012),(0,.042,.037),.074,'gold',8)
                m.pipe((0,.059,.019),(0,.059,.093),.035,'lead',6)
                m.pipe((0,.059,.088),(0,.059,.098),.043,'gold',6)
                profile=[(.076,.044,'gold'),(.076,.081,'iron'),(.093,.089,'gold'),
                         (.11,.075,'gold'),(.11,.046,'copper'),(.076,.044,'iron')]
                m.ring(0,-.045,profile,11)
        with m.at(0,.542,side*(1.243 if side>0 else 1.316),0 if side>0 else pi):
            m.box((0,0,0),(.348,.249,.038),'iron')
            for x in (-.142,.142):
                m.box((x,0,.026),(.018,.2,.012),'gold')
            m.disk(0,0,.021,.097,'copper',9)
            for i in (-1,1):
                m.span((-.061,.063*i,.026),(.061,-.063*i,.026),.019,.011,'gold')


def cover(m,side):
    """One heavy piece folds twice over the ridges of the lid."""
    # The outer two rows hang free. Pleats flatten over the top of the case.
    fold=[(1.224,.346),(1.213,.524),(1.172,.832),(1.123,.87),(.889,.969),(.776,.989)]
    steps=fold+[(.51,.99),(.236,.985),(0,.985),(.236,.985),(.51,.99)]+fold[::-1]
    def cloth(u,v):
        j=round(u*16)
        scale,y=steps[j]
        z=(v-.5)*1.358-.043+.058*sin(3*u+4*v)+.074*side
        width=.452+(.173/1.791 if z<.49 else -.1/.737)*(z-.49)
        pulse=sin(v*15+u+side)+.722*sin(28*v-3*u)
        if j<4 or j>12:
            scale=min(1.256,scale+.051*pulse)
            y+=max(0.,(.88-y))*(.251*side*(2*u-1)+.188*sin(8*v+side))
        else:
            y+=.008*pulse
        return (-1 if j<8 else 1)*scale*width,y,z
    m.billow(cloth,16,12,'shroud' if side>0 else 'velvet')
    for edge in (0,1):
        def hem(t):
            return cloth(edge,t)
        m.cable(hem,.009,'cord',12,3)


def bier(side):
    # The smaller case farther along the road has been here longer.
    # Burnt-down candles keep a clear view of the watch on the next landing.
    m=Draper(scale=.85 if side<0 else 1.)
    body(m,'ash' if side>0 else 'oak')
    cover(m,side)
    for i in range(5 if side>0 else 3):
        x,z=.172*cos(2.4*i),.826+.119*sin(2.4*i)
        h=.26+.085*cos(7.7*i+side) if side>0 else .13+.011*cos(7.7*i+side)
        taper(m,x,.974,z,h,.042+.007*sin(8*i),side>0 or i==1)
    bouquet(m,(-.097,.967,-.772),(.051,1.054,-.187),side+32,n=8 if side>0 else 6)
    # The deputy's seal on the docket. The braid falls behind its raised corner.
    with m.at(.016,.978,.387,side*.312):
        def docket(u,v):
            x,z=(u-.5)*.291,(v-.5)*.421
            return x,.019+.046*u**4+.007*sin(v*4+u),z
        m.billow(docket,3,4,'ledger')
        m.cable(line((-.211,-.014,.078),(.134,.041,.067),-.028),.009,'wine',6)
        m.lathe(-.016,.071,[(.008,.051,'wine'),(.05,.053,'wine'),(.062,.04,'wine')],8)
    return m
