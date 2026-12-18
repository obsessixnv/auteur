"""A small bronze rival to the great bell, hung from the left-hand pier."""
from atelier import *
from actors import star

# Support reaches from the first left court pier to the eye above the bell.
X=-2.4
Z=5.52
height=3.47

def make():
    m=Mesh()
    a=atan2(3.8-Z,-4.6-X)
    # From the eye back towards the stone, the strut and braces end inside the pier.
    reach=hypot(X+4.6,Z-3.8)-.57
    u,v=cos(a),sin(a)
    for y,r,t in [(.188,.087,.063),(.027,.064,.052)]:
        m.rod((-.18*u,y,-.18*v),(reach*u,y,reach*v),r,'iron',8,t)
        m.rod((-.19*u,y+.047,-.19*v),(reach*u,y+.047,reach*v),.022,'gold',6)
    for side in (-1,1):
        m.rod((.322*u,0,.322*v),(reach*u+side*v*.32,-.958,reach*v-side*u*.32),.036,'bronze',8)
        m.rod((.307*u,.23,.307*v),(reach*u+side*v*.324,.906,reach*v-side*u*.324),.028,'gold',6)
    for j in range(6):
        d=.2+.33*j
        m.rod((d*u,-.011,d*v),(d*u,.216,d*v),.04,'gold',6)
    m.rod((0,-.061,0),(0,.31,0),.099,'bronze',8)
    m.hoop((0,-.113,0),.132,.033,'gold',16,5,rx(pi*.5))
    m.rod((0,.241,0),(0,.657,0),.114,'bronze',6,.006)
    for i in range(6):
        rot=rx(pi/2) if i%2==0 else rz(pi/2)
        m.hoop((0,-.288-.123*i,0),.089,.018,'gold' if i%2 else 'bronze',12,5,rot)
    m.oval((0,-1.013,0),(.084,.125,.084),'gold',9,4)
    m.write('prayer_arm')

    m=Mesh()
    # The lower edge is the reference surface for the fall.
    profile=[(-.36,.42),(-.324,.456),(-.267,.45),(-.224,.396),(-.172,.343),
             (-.093,.304),(.183,.251),(.208,.268),(.232,.259),(.247,.247),
             (.289,.202),(.321,.123),(.329,.077),(.275,.059),(.234,.153),
             (.172,.214),(-.097,.262),(-.175,.294),(-.303,.378),(-.36,.395)]
    cols=['gold','bronze','gold','bronze','bronze','bronze','gold','verdigris','gold',
          'bronze','bronze','gold','bronze','iron','pitch','pitch','pitch','pitch','iron','gold']
    m.lathe((0,0,0),profile,cols,40,True,loop=True)
    for y,r,col,w in [(-.332,.449,'gold',.009),(-.285,.451,'fire',.007),
                       (-.156,.335,'gold',.009),(-.126,.319,'verdigris',.012),
                       (-.088,.312,'gold',.009),(.183,.259,'gold',.008)]:
        m.hoop((0,y,0),r,w,col,36,5)
    for j in range(8):
        with m.at(r=ry(ring(j,8))):
            m.rod((0,-.088,.313),(0,.177,.251),.009,'gold',5)
            m.oval((0,-.312,.453),.012,'pearl',6,4)
            m.rod((0,.221,.256),(0,.314,.11),.019,'gold',6,.012)
            with m.at(r=ry(pi/8)):
                m.hoop((0,.024,.285),.069,.009,'gold',12,5,rx(pi/2-.121))
                star(m,(0,.02,.296),.098,.023,.021,'gold')
                m.oval((0,.032,.311),.022,'ice',6,3)
                for side in (-1,1):
                    m.rod((side*.096,-.049,.276),(side*.041,.156,.259),.008,'bronze',5)
    m.hoop((0,.392,0),.085,.024,'gold',20,6,rx(pi/2))
    m.rod((0,.314,0),(0,.353,0),.061,'bronze',8)
    m.rod((0,.292,0),(0,-.241,0),.023,'bronze',7)
    m.oval((0,-.242,0),(.093,.096,.093),'gold',12,6)
    # The red band remains tied to the crown after release.
    m.lathe((0,0,0),[(.428,.046),(.464,.077),(.493,.064),(.53,.043)],
            ['red','velvet','red'],10)
    for j in (-1,1):
        m.rod((.034*j,.486,0),(.139*j,.407,.013),.031,'red',6,.018)
        m.rod((.139*j,.407,.013),(.234*j,.373,.069),.018,'red',6,.012)
    m.write('prayer_bell')

    m=Mesh()
    # Span runs along -Z. A narrow central strand makes the cut location visible.
    m.rod((0,0,0),(0,0,-1),.036,'velvet',7)
    for j in range(3):
        q=[]
        for i in range(37):
            a=ring(i,6)+ring(j,3)
            q.append((i/36,.017,.017,.033*cos(a),.033*sin(a)))
        m.lathe((0,0,0),q,['red','gold','red'][j],5,rot=rx(-pi*.5))
    m.write('prayer_line')
    m=Mesh()
    for j in range(2):
        turn=[]
        for i in range(25):
            a=ring(i,18)+j*pi
            turn.append((i/24,.009,.009,.052*sin(a),.052*cos(a)))
        m.lathe((0,0,0),turn,'ice',5,rot=rx(-pi*.5))
    # Small opposed arrowheads mark the height reached by the sword.
    for j in (-1,1):
        m.rod((j*.184,0,-.851),(j*.068,0,-.887),.037,'ice',4,.002)
        m.rod((0,j*.184,-.851),(0,j*.068,-.887),.037,'ice',4,.002)
    m.write('lit_thread')

    m=Mesh()
    # An eight-pointed star, split at the two cut marks.
    for j in range(8):
        with m.at(r=rz(ring(j,8))):
            m.rod((0,.447,0),(0,.537+(j%2==0)*.087,0),.026,'ice',5,.004)
            m.rod((0,.552,0),(.086,.463,0),.011,'ice',4)
            m.rod((0,.552,0),(-.086,.463,0),.011,'ice',4)
    for r,w in [(.455,.01),(.49,.005)]:
        m.hoop((0,0,0),r,w,'ice',48,5,rx(pi/2))
    m.write('prayer_star')
    m=Mesh()
    # On a true interruption the ward fractures into falling slivers.
    m.rod((0,-.161,0),(0,.077,0),.002,'ice',4,.061)
    m.rod((0,.077,0),(0,.189,0),.061,'pearl',4,.002)
    m.write('splinter')

def place(s):
    hidden=(0,-50,0)
    s.body(701,hidden,'prayer_arm')
    s.body(702,hidden,'prayer_bell',emission='2 2 2 mask')
    s.body(703,hidden,shape='ball .008',col=(.68,.112,.032))
    s.body(704,hidden,shape='ball .008',col=(.68,.112,.032))
    s.mount(705,703,'prayer_line',span='704 0 0 0',show='prayeron')
    s.body(706,hidden,'prayer_star',additive='on',emission='1 5 7 mask',fade='prayerglow')
    s.body(707,hidden,shape='ball .008',light='.49 .92 1 3734 2.96')
    s.mount(708,703,'lit_thread',span='704 0 0 0',show='litline',emission='2 5 7 mask',additive='on')
    for i in range(9):
        s.body(710+i,hidden,'splinter',emission='2 4 5 mask',additive='on')

def sounds():
    # A small D, exactly two octaves above the great bell.
    import organ as o
    o.seed(2413)
    r=587.328
    air=o.silence(1.34)
    for i,f in enumerate((r*2,r*2.997)):
        o.place(air,.168*i,o.bell(f,1.046,.39),.632 if not i else .34)
    o.save('invoke',air,.204,.31,.79,drive=1.121)
    for ok in (False,True):
        z=o.silence(2.4)
        o.place(z,0,o.steel(1158,.232,.83),.73)
        o.place(z,.011,o.bell(r if ok else r*.834,1.981 if ok else .543,.736),1.31)
        o.place(z,.023,o.swish(.49,518,2880,.421),.62)
        if ok:
            # Release the harmonic fifth as the ward opens.
            o.place(z,.069,o.bell(r*1.498,1.611,.397),.791)
            o.place(z,.157,o.bell(r*2,1.714,.273),.529)
            o.place(z,.073,o.drum(.564,86,.193,.227),1.14)
        else:
            o.place(z,.044,o.steel(387,.41,.42),.63)
            o.place(z,.102,o.steel(281,.24,.46),.48)
        o.save('absolve' if ok else 'unheard',z,.466 if ok else .335,.327,1.254,drive=1.246)
    seat=o.silence(1.54)
    o.place(seat,0,o.drum(.285,98,.068,.961),.993)
    o.place(seat,.003,o.bell(426,1.47,.626),.864)
    o.place(seat,.117,o.steel(609,.587,.26),.537)
    o.place(seat,.17,o.steel(985,.361,.22),.34)
    o.save('bronze',seat,.344,.298,1.08,drive=1.293)
