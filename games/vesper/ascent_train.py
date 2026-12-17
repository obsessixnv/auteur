"""Turning brass, the five cathedral clocks and their eclipsed hour.

The moving train uses the same module throughout. The iron pinions sit below
the great wheel, on 12 m centres, each a half-tooth out of step. Front faces
look along local positive Z. All bearings use the same zero at noon.
"""
from math import cos, pi, sin, tau

from oculus_mesh import Cast
from oculus_instruments import boss


def at(a,r,t=0,z=0):
    # Radial distance r, tangent t along a clockwise path.
    s,c=sin(a),cos(a)
    return r*s+t*c,r*c-t*s,z


def stock(m,a,r,t,z,length,width,depth,metal):
    s,c=sin(a),cos(a)
    m.box(at(a,r,t,z),(width,length,depth),metal,((c,-s,0),(s,c,0),(0,0,1)))


def relief(m,a,outline,z,mat,*,back=None,rim='bronze',closed=False):
    """Convex chased plate parallel to the dial. Coordinates are tangent, radius."""
    area=sum(x*h-y*w for (x,y),(w,h) in zip(outline,outline[1:]+outline[:1]))
    pts=[at(a,r,t,z) for t,r in outline[::1 if area>0 else -1]]
    xs=[t for t,_ in outline]
    ys=[r for _,r in outline]
    def extent(q,p):
        return .055+.89*(q-min(p))/(max(p)-min(p))
    uv=[(extent(x,xs),extent(y,ys)) for x,y in outline[::1 if area>0 else -1]]
    m.face(pts,mat,uvs=uv)
    if back is None:
        return
    base=[(x,y,back) for x,y,_ in pts]
    if closed:
        m.face(base[::-1],rim,uvs=uv[::-1])
    for i,p in enumerate(pts):
        m.face([pts[i-1],base[i-1],base[i],p],rim)


def oval(m,a,r,width,length,z,mat,*,back=None):
    relief(m,a,[(0,r-length*.5),(width*.5,r),(0,r+length*.5),(-width*.5,r)],
           z,mat,back=back,rim='brass',closed=True)


def rim(m,teeth):
    """Six replaceable cast sectors joined with dovetailed teeth and sunk keys."""
    r=teeth/12
    w=.595 if teeth==96 else .426
    n=teeth
    m.ring(0,0,[(r-w,-.272,'iron'),(r-w,.223,'bronze'),(r-w+.063,.304,'brass'),
                (r-w+.116,.304,'gold'),(r-w+.147,.241,'bronze'),
                (r-.194,.239,'iron'),(r-.166,.282,'brass'),
                (r-.164,-.239,'bronze'),(r-.215,-.306,'brass'),
                (r-w+.054,-.302,'patina'),(r-w,-.272,'brass')],n)
    for k in range(teeth):
        a=tau*k/teeth
        # The narrow mouth lets the neighbouring pinion engage either side.
        mat='iron' if k%13 else 'patina'
        relief(m,a,[(-.154,r-.171),(.154,r-.171),(.096,r+.128),(-.096,r+.128)],
               .196,mat,back=-.174,rim='bronze',closed=True)
        if k%2==0:
            stock(m,a,r-w*.602,0,.273,.114,.146,.091,'brass' if k%6 else 'gold')


def crossing(m,a,r):
    """An I-section arm with a riveted shoe and deep fork at the outer rim."""
    stock(m,a,r*.5+.147,0,.005,r-1.153,.295,.461,'iron')
    stock(m,a,r*.5+.217,0,.258,r-1.254,.127,.083,'brass')
    stock(m,a,r-.778,0,.041,.448,.698,.682,'bronze')
    stock(m,a,r-.774,0,.391,.162,.716,.095,'brass')
    for s in (-1,1):
        m.span(at(a,1.016,s*.339,.137),at(a,2.073,s*.092,.122),.099,.137,'brass')
        m.span(at(a,3.985,s*.072,.012),at(a+s*pi/12,7.503,0,.002),.166,.164,'bronze')
        m.span(at(a,5.646,s*.082,.118),at(a,6.936,s*1.436,.112),.084,.111,'brass')
        x,y,z=at(a,r-.789,s*.248,.444)
        m.disk(x,y,z,.048,'gold',6)


def corona(m,a,kind,k):
    """Pierced sun, tidal wave, or broken wheel of the star watchers."""
    sat=a+pi/12
    if kind==0:
        # Gold rays cut back from alternating brass flares.
        for s in (-1,1):
            relief(m,sat,[(0,1.87),(s*.476,2.826),(s*.245,4.173),(0,5.707)],
                   .184 if s>0 else .19,'gold' if s>0 else 'brass',
                   back=-.089,rim='bronze',closed=True)
        oval(m,sat,3.212,.539,1.383,.201,'enamel')
        oval(m,sat,3.016,.138,.427,.218,'flame')
    elif kind==1:
        # The open inner ring is braced by twenty-four wave crests.
        for s in (-1,1):
            m.span(at(a,1.81,s*.093,.132),at(sat,2.815,0,.113),.163,.118,'brass')
            m.span(at(sat,2.812,0,.113),at(sat,4.563,s*.793,.05),.096,.131,'patina')
        oval(m,sat,2.822,.411,.583,.219,'gold',back=.091)
    else:
        if k in (3,9):
            return
        oval(m,sat,3.018,1.009,3.851,.14,'patina',back=-.089)
        oval(m,sat,3.042,.68,2.158,.156,'enamel')
        oval(m,sat,3.047,.18,.429,.169,'gold')
    x,y,z=at(sat,5.932,0,.123)
    hole=.62 if kind!=1 else .466
    m.ring(x,y,[(hole,-.143,'iron'),(hole,.154,'bronze'),(hole+.058,.219,'gold'),
                (hole+.112,.176,'patina'),(hole+.128,-.142,'bronze'),
                (hole,-.143,'bronze')],12)
    m.span(at(sat,5.927+hole,0,.065),at(sat,7.445,0,.079),.117,.152,'brass')
    if k%3==0:
        m.disk(x,y,.131,hole,'enamel',12)
        for i in range(8):
            a=i*tau/8
            with m.at(x,y,.138):
                oval(m,a,.29,.098,.43,.014,'pearl' if i%2 else 'gold')


def hub(m,r):
    """A rear journal extends to the fixed line shaft behind the wheel."""
    m.pipe((0,0,-1.991),(0,0,.668),r*.568,'iron',16)
    m.ring(0,0,[(r*.419,.672,'bronze'),(r*.462,.771,'brass'),
                (r*.619,.731,'patina'),(r*.672,.665,'bronze'),
                (r*.727,.664,'gold'),(r*.739,.574,'brass'),
                (r*.958,.427,'bronze'),(r,.374,'gold'),(r,-.298,'brass'),
                (r*.81,-.437,'patina'),(r*.594,-.502,'brass'),
                (r*.528,-.539,'bronze')],32 if r>1 else 16)
    m.disk(0,0,.712,r*.444,'enamel',18)
    m.disk(0,0,.723,r*.243,'brass',16)
    m.disk(0,0,.729,r*.183,'flame',16)
    for k in range(8):
        x,y,z=at(k*tau/8,r*.548,0,.761)
        m.disk(x,y,z,.076*r,'gold',6)


def great(kind):
    """Ninety-six teeth. Three wheels cast from the same pattern, reworked later."""
    m=Cast()
    rim(m,96)
    for i in range(12):
        a=tau*i/12
        crossing(m,a,8.)
        corona(m,a,kind,i)
    # The outer split hoop ties the castings down from both sides.
    for sign in (-1,1):
        with m.at(0,0,0,0 if sign>0 else pi):
            r=(4.216,3.771,4.139)[kind]
            m.ring(0,0,[(r-.119,.019,'iron'),(r-.091,.314,'bronze'),
                        (r,.382,'gold'),(r+.124,.322,'patina'),
                        (r+.151,.059,'brass')],60)
            for i in range(12):
                a=tau*i/12
                x,y,z=at(a,r,0,.389)
                m.disk(x,y,z,.069,'pearl',7)
    m.ring(0,0,[(1.031,-.256,'bronze'),(1.184,.312,'patina'),
                (1.376,.374,'gold'),(1.667,.25,'enamel'),
                (1.821,.297,'gold'),(1.912,.173,'brass'),
                (1.916,-.153,'bronze'),(1.676,-.308,'patina'),
                (1.332,-.289,'gold'),(1.031,-.256,'bronze')],48)
    for k in range(36):
        oval(m,k*tau/36,1.569,.095,.189,.331,'pearl' if k%3 else 'flame')
    hub(m,1.197)
    return m


def pinion():
    m=Cast()
    rim(m,48)
    for k in range(8):
        a=tau*k/8
        stock(m,a,2.09,0,0,3.028,.24,.315,'bronze')
        stock(m,a,2.09,0,.184,3.067,.106,.091,'brass')
        for s in (-1,1):
            m.span(at(a,1.638,s*.034,.078),at(a+pi*s/8,3.612,0,.045),
                   .131,.149,'patina')
        oval(m,a,3.463,.253,.428,.27,'gold',back=.093)
    hub(m,.82)
    return m


def long_case():
    m=Cast()
    # Forked steel straps carry the weight. The lens at their pivot remains
    # level while the brass hub of the train spins behind it.
    for side in (-1,1):
        m.span((side*.573,-.312,0),(side*.125,-15.08,.12),.232,.196,'bronze')
        m.span((side*.571,-.313,.113),(side*.142,-15.08,.236),.079,.077,'gold')
        m.span((side*1.93,-13.75,.12),(side*.247,-10.65,0),.128,.162,'brass')
    for y in (-.553,-1.7,-9.6,-10.15):
        m.box((0,y,.034),(1.54+.088*y,.196,.411),'brass')
    for y,r,n in ((0,1.097,32),(-15.53,2.767,48)):
        m.ring(0,y,[(r*.398,-.213,'bronze'),(r*.428,.354,'patina'),
                    (r*.506,.421,'gold'),(r*.542,.325,'brass'),
                    (r*.689,.343,'bronze'),(r*.868,.356,'enamel'),
                    (r*.919,.427,'brass'),(r,.212,'gold'),(r,-.223,'brass'),
                    (r*.827,-.469,'iron'),(r*.579,-.439,'bronze'),
                    (r*.398,-.213,'brass')],n)
        m.disk(0,y,.336,r*.436,'shadow',24)
        with m.at(0,y,0):
            for i in range(24):
                a=tau*i/24
                oval(m,a,r*.712,r*.081,r*(.31 if i%2 else .209),
                     .361,'flame' if i%6==0 else 'pearl' if i%2 else 'brass')
            for side in (-1,1):
                m.pipe((side*.79*r,.044*r,.182),(side*.291*r,-.296*r,.397),
                       .048*r,'brass',6,tip=.073*r)
                m.pipe((side*.79*r,.044*r,.182),(side*.277*r,.297*r,.397),
                       .048*r,'brass',6,tip=.073*r)
            boss(m,0,0,.397,r*.373,'gold','flame')
    return m


def hours(m,worn):
    """Raised ivory numerals on dark fired enamel. The foundry used IIII for four."""
    for k,sig in enumerate(('XII','I','II','III','IIII','V','VI','VII','VIII','IX','X','XI')):
        theta=tau*k/12
        widths=[.381 if letter=='I' else .913 for letter in sig]
        x=-.5*sum(widths)
        for i,(letter,w) in enumerate(zip(sig,widths)):
            centre=x+w*.5
            z=.43+.005*i
            cracked=worn and k in (3,7) and i==len(sig)-1
            mat='bone' if worn and (i+3*k)%4==2 else 'ivory'
            if letter=='I':
                if cracked:
                    stock(m,theta,9.275,centre,z-.039,1.002,.143,.082,'patina')
                    stock(m,theta,8.925,centre,z-.022,.269,.121,.113,'bone')
                else:
                    stock(m,theta,9.275,centre,z-.022,1.002,.137,.116,mat)
            else:
                for s in (-1,1):
                    end=centre-s*.307 if letter=='X' else centre
                    relief(m,theta,[(centre+s*.301-.091,9.768),(centre+s*.301+.087,9.768),
                                    (end+.059,8.782),(end-.065,8.782)],
                           z+.029+.009*s,mat,back=z-.083+s*.004,rim='brass')
            # The cuff broadens into the projecting feet of an old inscription.
            for r in (8.768,9.78):
                tips=[centre]
                if letter=='X' or (letter=='V' and r>9):
                    tips=[centre-.297,centre+.297]
                for t in tips:
                    stock(m,theta,r,t,.461,.085,.311,.069,'gold')
            x+=w
        if not worn or k%4!=3:
            delta=theta+tau/24
            # A bright stud holds each pair of chased wings on a blue ground.
            oval(m,delta,9.351,.413,.914,.391,'gold',back=.294)
            oval(m,delta,9.339,.143,.497,.413,'flame')
            for d in (-1,1):
                relief(m,delta,[(d*.197,9.352),(d*.653,9.554),(d*1.04,9.342),
                       (d*.67,9.229)],.37,'brass',back=.318)
                relief(m,delta,[(d*.337,9.375),(d*.684,9.503),(d*.912,9.352),
                       (d*.669,9.286)],.381,'patina')
                x,y,z=at(delta,9.371,d*.637,.393)
                m.disk(x,y,z,.048,'ivory',6)


def pointer(m,a,r,z):
    """A fixed broken index pinned to the sector plate."""
    for side in (-1,1):
        m.span(at(a,1.916,0,z),at(a,5.759,side*.302,z),.111,.128,'bronze')
        m.span(at(a,5.759,side*.302,z),at(a,r-.153,0,z),.134,.124,'brass')
    stock(m,a,r*.5+.188,0,z,r+.33,.081,.235,'gold')
    oval(m,a,r-1.11,1.288,2.247,z+.214,'gold',back=z-.106)
    oval(m,a,r-1.11,.803,1.528,z+.228,'enamel')
    oval(m,a,r-1.11,.366,.861,z+.241,'flame')


def dial(kind):
    m=Cast()
    # Graduations continue along the reverse face, seen from the final landing.
    # Two flanges form an open casing. The pinions enter the lower
    # quadrant between the plates, clear of the reverse decoration.
    m.ring(0,0,[(8.34,.116,'iron'),(8.34,.476,'iron'),(8.438,.649,'gold'),
                (8.572,.662,'brass'),(8.672,.36,'bronze'),(9.891,.352,'enamel'),
                (9.967,.529,'gold'),(10.349,.489,'patina'),(10.424,.631,'brass'),
                (10.538,.718,'gold'),(10.664,.469,'bronze'),
                (10.664,.106,'nero'),(8.34,.116,'bronze')],96)
    m.ring(0,0,[(8.34,-.668,'iron'),(10.664,-.668,'iron'),
                (10.664,-.934,'nero'),(10.554,-1.181,'brass'),
                (10.37,-1.211,'bronze'),(10.339,-.978,'patina'),
                (8.76,-.971,'iron'),(8.627,-1.198,'bronze'),
                (8.419,-1.177,'brass'),(8.34,-1.041,'bronze'),
                (8.34,-.668,'iron')],80)
    for k in (-4,-3,-2,-1,0,1,2,3,4,6):
        stock(m,tau*k/12,9.376,0,-.331,1.71,.413,.973,'bronze')
    for k in range(60):
        a=tau*k/60
        stock(m,a,10.177,0,.535,.331,.089 if k%5 else .224,.109,
              'brass' if k%5 else 'gold')
        if k%5:
            # Thin etched graduations reach from copper to enamel.
            stock(m,a,9.739,0,.383,.252,.038,.079,'brass')
            continue
        x,y,z=at(a,10.171,0,.601)
        m.disk(x,y,z,.082,'flame',8)
        side=a+pi/12
        stock(m,side,9.443,0,-1.04,1.851,.174,.201,'patina')
        for d in (-1,1):
            m.span(at(a,8.651,d*.276,-1.173),at(a,10.438,d*1.791,-1.109),
                   .121,.146,'brass')
    hours(m,kind==2)
    if kind==1:
        with m.at(0,0,-1.352,pi):
            for i in range(12):
                a=tau*i/12
                oval(m,a,9.447,.815,1.451,.021,'brass',back=-.466)
                oval(m,a,9.447,.419,.803,.037,'enamel')
                oval(m,a,9.447,.116,.346,.042,'flame')
    # The upper dial has stopped. Its wheel and pendulum are still moving.
    pointer(m,(-.652,.831,1.698)[kind],9.298,.693)
    return m
