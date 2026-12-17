"""The fixed astronomical pavement, six minutes before a missing bell stroke.

Each warm numeral faces its own hour. The walkable plane and all gameplay
distances come from sites.py. These are shallow, noncolliding inlays.
"""
from math import cos, pi, sin, tau
from random import Random

from oculus_mesh import bezier, install


WEDGE=pi/6
NAMES=("XII","I","II","III","IIII","V","VI","VII","VIII","IX","X","XI")


def tessera(m,lo,hi,a,b,y,color,rng):
    """Worn corners expose the dark grout. The grain spans the cut as one piece."""
    def size():
        return rng.uniform(.009,.058) if rng.random()>.105 else rng.uniform(.073,.159)
    def p(u,v):
        r=lo+u*(hi-lo)
        angle=a+v*(b-a)
        return r*sin(angle),y,r*cos(angle)
    du=min(.892,.592*(hi-lo))
    dv=min(.892,.596*(b-a)*(lo+hi)*.5)
    u0=.054+(.892-du)*rng.random()
    v0=.054+(.892-dv)*rng.random()
    reverse=rng.random()<.54
    def uv(u,v):
        return u0+du*u,v0+dv*(1-v if reverse else v)
    outline=[(size(),0),(1-size(),0),(1,size()),(1,.5),(1,1-size()),
             (1-size(),1),(size(),1),(0,1-size()),(0,.5),(0,size())]
    for i,corner in enumerate(outline):
        tri=[(.5,.5),outline[i-1],corner]
        m.face([p(*c) for c in tri],color,uvs=[uv(*c) for c in tri])
    for i in (0,2,5,7):
        start,end=outline[i-1],outline[i]
        x,_,z=p(*start)
        v,_,w=p(*end)
        # One broken arris on the longest cuts, catching the low winter light.
        if (x-v)**2+(z-w)**2>.013:
            toe=p(round(start[0]),round(start[1]))
            m.face([(x,y,z),(toe[0],.0032,toe[2]),(v,y,w)],'bone')


def mend(m,seed):
    """Iron staples across the widest faults and the stain below their sockets."""
    rng=Random(53781+seed)
    for begin,end,angle in ((3.83,6.712,-.199),(8.125,10.202,.146),(16.113,18.929,-.089)):
        points=[]
        cur=angle+.061*(seed-1)
        for k in range(17):
            cur+=rng.uniform(-.041,.039)
            r=begin+k*(end-begin)/16
            points.append((r*sin(cur),r*cos(cur)))
        m.stroke(points,[rng.uniform(.016,.039) for _ in points],.0078,'shadow')
        for k in (3,7,13):
            x,z=points[k]
            if k!=7 and rng.random()<.603:
                continue
            length=rng.uniform(.076,.124)
            slope=rng.uniform(-.047,.048)
            for s in (-1,1):
                m.flatdisk(x+s*length,z+s*slope,.045,.0096,'iron',6)
                m.flatdisk(x+s*length,z+s*slope,.028,.0112,'bronze',6)
            m.stroke([(x-length,z-slope),(x+length,z+slope)],.047,.0103,'patina')


def course(m,lo,hi,n,shift,palette,rng):
    step=WEDGE/n
    phase=-WEDGE/2+step*shift
    average=(lo+hi)/2
    cuts=Random(int(2511*lo+131*hi+41*shift))
    for j in range(n):
        a,b=phase+j*step,phase+(j+1)*step
        color=rng.choice(palette)
        t=rng.uniform(.0051,.0065)
        gap=rng.uniform(.006,.015)/average
        if 3.49<lo<11 or 12.35<lo<13 or 16.19<lo<19.2:
            tessera(m,lo+.008,hi-.008,a+gap,b-gap,t,color,cuts)
        else:
            m.annulus(lo+.008,hi-.008,t,color,2,a+gap,b-gap)
        if rng.random()<.14:
            # Hairline fractures through the pale diagonal veins.
            ripple=rng.uniform(-.45,.45)
            curve=[]
            x=rng.uniform(.22,.74)
            for k in range(7):
                r=lo+.018+(hi-lo)*k*.133
                x+=rng.uniform(-.058,.058)+ripple*.125
                u=a+x*step
                curve.append((r*sin(u),r*cos(u)))
            m.stroke(curve,[.023,.018,.014,.013,.012,.008,.003],t+.0007,"shadow")


def fillet(m,r,w=.11,material="brass",n=18):
    m.band([(r-w*.5,.0067,"shadow"),(r-w*.28,.0103,"bronze"),
            (r+w*.29,.0103,material),(r+w*.5,.0067,"bronze")],n)


def pavement(m,seed):
    rng=Random(5501+seed)
    # A dark bed makes the cut joints read all the way to the skyline.
    m.annulus(.69,30.29,.0028,"shadow",34)
    grey=("slate","slate","slate","nero")
    dark=("nero","nero","nero","slate")
    stone=("ivory","ivory","rose","slate")
    for j,(lo,hi,n,mat) in enumerate((
        (1.01,2.77,2,dark),(2.77,3.54,2,stone),(3.54,4.42,2,grey),
        (4.42,5.25,3,grey),(5.25,6.21,3,dark),(6.21,7.29,3,grey),
        (7.29,8.48,4,grey),(8.48,9.42,4,grey),(9.42,10.38,4,grey),
        (10.38,11.06,5,stone),(11.06,12.42,5,dark),(12.42,13.07,5,("rose","ivory")),
        (13.07,16.22,5,dark),(16.22,16.88,6,stone),(16.88,17.92,8,grey),
        (17.92,18.79,7,grey),(18.79,19.34,7,("bronze","slate")),
        (19.34,20.72,8,dark),(20.72,22.07,8,dark),(22.07,24.65,8,dark),
        (24.65,27.23,9,dark),(27.23,30.28,10,dark),
    )):
        course(m,lo,hi,n,.5 if j%2 else 0,mat,rng)

    mend(m,seed)

    # Inlaid spokes and lancets around the central eight-metre wheel.
    for sign in (-1,1):
        m.stroke(bezier((.083*sign,2.94),(2.57*sign,6.14),(.01*sign,10.45),12),
                 .093,.0079,"bronze")
        m.stroke(bezier((.083*sign,2.96),(2.57*sign,6.14),(.01*sign,10.43),12),
                 .033,.0092,"brass")
        m.stroke(bezier((.06*sign,6.46),(.84*sign,7.22),(.015*sign,9.27),8),
                 .044,.0094,"gold")
        m.stroke(bezier((.79*sign,4.42),(.91*sign,5.56),(.22*sign,5.92)),.078,.0085,"patina")
        m.stroke(bezier((.31*sign,6.38),(1.83*sign,6.87),(1.71*sign,8.44)),.048,.0087,"bronze")
    m.lozenge(0,7.65,.42,2.27,.0103,"patina")
    m.lozenge(0,7.7,.15,1.52,.0115,"brass")
    m.lozenge(0,5.27,.17,.42,.0096,"gold")
    m.lozenge(0,8.92,.17,.43,.0098,"gold")
    for j in range(7):
        a=(j-3)*WEDGE/7
        r=rng.uniform(6.78,9.97)
        with m.at(0,0,0,a):
            m.lozenge(0,r,.051,.157,.0098,"pearl")
            m.lozenge(0,r,.115,.049,.0109,"pearl")
    with m.at(0,0,0,WEDGE*.5):
        m.stroke([(0,2.71),(0,10.46)],.076,.0077,"bronze")
        for r in (3.15,5.73,6.38,9.7):
            m.lozenge(0,r,.43,.94,.0088,"brass")
            m.lozenge(0,r,.22,.59,.0101,"enamel")
            m.flatdisk(0,r,.045,.0116,"gold",8)

    # Gilt minute marks and fine chasing sit just above the stone.
    for r,w,mat in [(3.49,.082,"bronze"),(5.84,.13,"brass"),(6.19,.086,"brass"),
                    (10.41,.11,"brass"),(10.58,.054,"bronze"),(11.04,.15,"gold"),
                    (12.36,.134,"brass"),(12.47,.056,"bronze"),(12.98,.12,"brass"),
                    (16.21,.134,"brass"),(16.34,.073,"gold"),(16.9,.127,"bronze"),
                    (17.96,.21,"gold"),(18.14,.083,"bronze"),(18.79,.16,"brass"),
                    (19.24,.14,"bronze")]:
        fillet(m,r,w,mat)
    m.annulus(5.88,6.16,.0098,"bronze")
    m.annulus(11.08,12.3,.0081,"enamel")
    m.annulus(16.96,17.89,.0081,"bronze")
    for j in range(-2,3):
        with m.at(0,0,0,j*tau/60):
            long=j==0
            m.lozenge(0,17.45,.25 if long else .14,.92 if long else .65,.0117,
                      "pearl" if long else "brass")
            m.flatdisk(0,18.48,.105,.0091,"bronze",8)
            m.flatdisk(0,18.48,.062,.0107,"gold",8)
            m.lozenge(0,16.62,.35,.37,.0092,"rose")
            m.lozenge(0,16.62,.14,.21,.0109,"enamel")
            m.flatdisk(0,12.7,.109,.0094,"bronze",8)
            m.flatdisk(0,12.7,.061,.0109,"brass",8)
            for a in range(-2,3):
                with m.at(0,0,0,a*tau/300):
                    if a:
                        m.stroke([(0,17.08),(0,17.31)],.031,.0108,"brass")
            for a in (-1,0,1):
                with m.at(0,0,0,a*tau/180):
                    m.stroke([(0,5.93),(0,6.11)],.027,.0116,"gold")
    # Rusted chapter plate, black enamel recessed in its iron rim.
    m.annulus(13.04,16.14,.0088,"iron")
    m.annulus(13.16,16.04,.0098,"enamel",20,-.254,.254)
    for r in (13.22,16):
        m.annulus(r-.03,r+.03,.0115,"brass",20,-.252,.252)
    for sign in (-1,1):
        with m.at(0,0,0,.248*sign):
            m.stroke([(0,13.16),(0,16.05)],.089,.0115,"brass")
            for r in (13.42,15.78):
                m.flatdisk(0,r,.14,.0124,"bronze")
                m.flatdisk(0,r,.092,.0135,"gold",8)
        x=sign*2.85
        m.lozenge(x,14.31,.53,1.6,.0119,"brass")
        m.lozenge(x,14.31,.31,1.23,.0132,"patina")
        m.flatdisk(x,14.31,.09,.0144,"pearl")
        m.stroke(bezier((x,13.64),(2.16*sign,14.41),(x,14.98),9),.041,.0123,"brass")
        m.stroke(bezier((x,13.64),(3.52*sign,14.18),(x,14.98),9),.041,.0123,"brass")


def digit(m,glyph,x,y,mat,thickness):
    """Roman numerals cut in relief, with wedge serifs on the long downstrokes."""
    def cut(a,b,w,v):
        width=w*thickness*.5
        end=v*thickness*.5
        def p(dx,h):return x+dx,14.59-h-.018*x*x
        m.slab([p(a-width,1.045),p(a+width,1.045),
                p(b+end,-1.045),p(b-end,-1.045)],y,mat)
        for pos,s in ((a,1),(b,-1)):
            if glyph=="V" and a>0 and s<0:continue
            k=.081*thickness
            m.slab([p(pos-.227,s*1.066),p(pos+.227,s*1.066),
                    p(pos+k,s*.948),p(pos-k,s*.948)],y+.00062,mat)
    if glyph=="I":
        cut(0,0,.176,.176)
    elif glyph=="X":
        cut(-.442,.442,.191,.188)
        cut(.442,-.442,.106,.114)
    else:
        cut(-.48,0,.197,.167)
        cut(.48,0,.099,.098)


def chapters(m):
    for hour,name in enumerate(NAMES):
        with m.at(0,0,0,pi-hour*WEDGE):
            widths=[.624 if q=="I"else 1.516 for q in name]
            x=-sum(widths)*.5
            for glyph,w in zip(name,widths):
                x+=w*.5
                digit(m,glyph,x+.048,.0117,"bronze",1.65)
                digit(m,glyph,x,.0141,"gold",1.0)
                x+=w*.5
            # One enamelled moon for each hour, a smaller brass lozenge
            # at the half hour. A curved terminator reveals the phase.
            radius=11.702
            for r,y,mat in ((.548,.0099,"bronze"),(.497,.011,"brass"),(.437,.0122,"enamel")):
                m.flatdisk(0,radius,r,y,mat,24)
            if hour:
                for j in range(15):
                    def limb(k,t):
                        ang=(-.5+k/15)*pi
                        return (.389*cos(ang)*t,.0137,radius+.389*sin(ang))
                    lit=-1 if hour>6 else 1
                    edge=lit*cos(hour*WEDGE)
                    pts=[limb(j,edge),limb(j+1,edge),limb(j+1,lit),limb(j,lit)]
                    if j==0:pts.pop()
                    if j==14:pts.pop(2)
                    if hour>6:pts.reverse()
                    m.face(pts,"ivory")
            with m.at(0,0,0,.5*WEDGE):
                m.lozenge(0,11.702,.84,.82,.0109,"patina")
                m.lozenge(0,11.702,.41,.42,.0123,"gold")
                for s in (-1,1):
                    for j in range(4):
                        m.lozenge(s*(.55+j*.53),11.702,.145,.26,.0113,"brass")


def automaton(m):
    """The little singing automaton, inlaid on the axis of the stopped clock."""
    for side in (-1,1):
        for i in range(5):
            root=side*(.053+.008*i)
            shoulder=side*(.597-.084*i)
            tip=side*(1.025-.068*i)
            reach=.511-.201*i
            m.slab([(root,.047+.073*i),(shoulder,-.341+.124*i),
                    (tip,-reach),(shoulder,-.102+.136*i)],.0153,'bronze')
            m.slab([(root+.03*side,.052+.073*i),(shoulder,-.311+.124*i),
                    (tip-.048*side,-reach+.053),(shoulder,-.134+.136*i)],
                   .0161,'pearl' if i in (0,3) else 'brass')
        m.stroke(bezier((.057*side,-.053),(.479*side,-.574),(1.091*side,-.518),8),
                 [.194,.186,.161,.136,.123,.119,.086,.051,.011],.0171,'gold')
        m.flatdisk(.448*side,-.344,.095,.0177,'bronze',10)
        m.flatdisk(.448*side,-.344,.058,.0189,'wine',10)
        m.slab([(.094*side,.171),(.383*side,1.003),(.067*side,.842)],.0163,'brass')
        m.slab([(.062*side,.406),(.312*side,.925),(.067*side,.781)],.0171,'gold')
    m.lozenge(0,.089,.492,1.347,.0181,'bronze')
    m.lozenge(0,.092,.366,1.237,.0193,'gold')
    m.flatdisk(0,.09,.171,.0201,'wine',14)
    m.flatdisk(0,.09,.099,.0209,'brass',14)
    m.flatdisk(0,.09,.046,.0214,'pearl',10)
    m.flatdisk(0,-.496,.226,.0184,'brass',16)
    m.flatdisk(-.031,-.512,.166,.0197,'pearl',16)
    m.flatdisk(-.087,-.536,.047,.0219,'enamel',10)
    m.slab([(-.128,-.449),(-.143,-.587),(-.437,-.499)],.0213,'gold')
    m.lozenge(0,-.971,.193,.426,.0162,'pearl')
    m.lozenge(0,-.969,.339,.131,.0174,'brass')


def pivot(m):
    for r,h,mat in ((3.48,.0079,"bronze"),(3.35,.009,"enamel"),
                    (1.672,.0105,"patina"),(1.48,.012,"gold"),
                    (1.34,.0134,"iron"),(1.28,.0147,"enamel")):
        m.flatdisk(0,0,r,h,mat,120)
    for i in range(36):
        with m.at(0,0,0,i*tau/36):
            m.lozenge(0,2.32,.37,1.851 if i%3==0 else 1.4,.0112,"brass")
            m.lozenge(0,2.25,.184,1.46 if i%3==0 else .92,.0122,"gold")
            m.flatdisk(0,1.78,.086,.0136,"bronze",8)
            m.flatdisk(0,1.78,.044,.0148,"pearl",8)
            if i%3==0:
                for s in (-1,1):
                    m.stroke(bezier((0,3.126),(.476*s,2.911),(.624*s,2.344),8),
                             .042,.0128,'brass')
                    m.flatdisk(.622*s,2.342,.057,.0137,'pearl',8)
                m.flatdisk(0,3.116,.091,.0126,'bronze',8)
                m.flatdisk(0,3.116,.054,.0139,'gold',8)
    automaton(m)


def hands(m):
    minute=54
    long=pi-tau*minute/60
    short=pi-tau*(4+minute/60)/12
    for angle,length,y in ((long,12.82,.0172),(short,8.79,.0214)):
        with m.at(0,0,0,angle):
            # Tapered shafts ending in circular, trefoil-pierced sight rings.
            m.stroke([(0,1.3),(0,length-1.42)],[.51,.293],y,"bronze")
            m.stroke([(0,1.33),(0,length-1.37)],[.346,.21],y+.001,"gold")
            m.stroke([(0,1.46),(0,length-1.4)],[.146,.092],y+.002,"patina")
            z=length-.85
            for r,t,mat in ((.836,0,"bronze"),(.723,.001,"gold"),(.617,.002,"enamel")):
                m.flatdisk(0,z,r,y+t,mat,30)
            for j in range(3):
                with m.at(0,0,z,j*tau/3):
                    m.flatdisk(0,.293,.255,y+.003,"brass",16)
                    m.flatdisk(0,.293,.186,y+.004,"enamel",16)
            m.flatdisk(0,z,.083,y+.0052,"pearl",12)
            for s in (-1,1):
                m.stroke(bezier((0,2.66),(s*.9,2.11),(s*.6,1.17)),.083,y+.0012,"brass")


def pave(s):
    for i in range(12):
        n=i%3
        install(s,"dial_"+str(n),lambda m:pavement(m,n),
                "A sector of the stained astronomical clock pavement",yaw=i*WEDGE)
    install(s,"chapters",chapters,"Raised gold numerals and twelve lunar phases")
    install(s,"pivot",pivot,"A gilded sunburst, bronze boss and dark enamel")
    install(s,"hands",hands,"The two stopped hands with trefoil sight rings")
