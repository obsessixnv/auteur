"""West porch, open stair and the breached ambulatory behind the grille."""
from math import cos, sin, tau

from keep_mesh import Mason, fleche, lancet, pointed, radial
from keep_vault import shaft


# Metres from the outer wall at z=-6. The grille stands at z=.8.
HALF, SPRING, TIP = 2.29, 3.67, 7.382
RISE, GOING, STEPS = .15, .494, 16


def porch():
    m=Mason(True)
    m.offset=(3,0,0)
    arc=[(HALF,-.42)]+pointed(HALF,SPRING,TIP)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for z,side in ((0,1),(-1.23,-1)):
                ring=[(sign*u,y,z),(sign*6.083,y,z),(sign*6.083,h,z),(sign*v,h,z)]
                m.face(ring[::sign*side])
        m.face([(sign*6.083,-.42,0),(sign*6.083,-.42,-1.23),
                (sign*6.083,TIP,-1.23),(sign*6.083,TIP,0)][::sign])
    m.arch(0,-.42,HALF,SPRING,TIP,[(0,-1.23,''),(0,0,'')])
    m.box((0,(12.084+TIP)/2,-.615),(12.166,12.084-TIP,1.23))
    # Each course is cut to a different bond. Nosing is carried by the tread.
    for i in range(STEPS):
        z=-GOING*(i+.5)
        joints=[-2.336,-1.16+.46*(i%3),.67+.55*(i%2),2.336]
        for j,(a,b) in enumerate(zip(joints,joints[1:])):
            height=-(i+1)*RISE-.003*(j%2)
            m.box(((a+b)/2,height-.136,z),(b-a-.007,.272,GOING-.003))
            m.box(((a+b)/2,height-.044,z+.246),(b-a-.012,.079,.049))
    m.span((0,-.536,-.01),(0,-2.936,-7.914),4.592,.49)
    end=STEPS*GOING
    m.box((0,-2.974,-(end+19.65)/2),(4.676,1.143,19.65-end))
    m.box((0,-3.015,-20.873),(9.341,1.192,2.451))
    for sign in (-1,1):
        x=sign*2.166
        m.span((x,-.215,-.04),(x,-2.656,-8.055),.474,.81)
        for z,y in ((-3.18,-.935),(-8.04,-2.41),(-15.437,-2.42)):
            m.box((3.167*sign,(y+.56)/2,z),(2.322,7.36-y,2.175))
    return m


def beacon(m,x,y,z,r):
    """An oil light in an open, six-sided weather hood."""
    m.lathe(x,z,[(y+k*r,w*r,mat) for k,w,mat in (
        (-2.32,.19,'gold'),(-1.757,.684,'lead'),(-1.279,1.1,'iron'),
        (-1.018,.916,'gold'),(.963,1,'ember'),(1.09,1.108,'gold'),
        (1.304,1.36,'iron'),(2.243,.431,'lead'),(3.045,.074,'gold'))],6)
    for k in range(6):
        a=tau*(k+.5)/6
        m.span(radial(x,z,y-1.11*r,.938*r,a),radial(x,z,y+1.106*r,r,a),
               .129*r,.144*r,'iron')


def trim():
    m=Mason()
    with m.at(3,0,0):
        m.arch(0,-.074,HALF,SPRING,TIP,[(0,-.241,'black'),(0,.134,'shadow'),
               (.095,.212,'stone'),(.223,.247,'ivory'),(.352,.179,'shadow'),
               (.418,.299,'stone'),(.448,.32,'gold'),(.521,.32,'stone'),
               (.704,.146,'shadow'),(.761,.27,'ivory'),(.821,-.037,'stone')])
        for sign in (-1,1):
            sx=sign*2.622
            for x in (2.472,2.801):
                shaft(m,sign*x,.193,SPRING,.111)
            m.box((sx,.242,.134),(.786,.566,.476),'shadow')
            m.box((sx,SPRING-.105,.15),(.916,.193,.498),'ivory')
            lancet(m,3.951*sign,.008,.686,.728,5.772,'moon')
            for j in range(2):
                m.box((sign*3.958,1.937+1.66*j,.131),(1.466,.052,.064),'iron')
            for i in range(4):
                lancet(m,sign*(3.429+.624*i),.013,.097,.192,.483,'black',False)
            # The lamp sits on a bracket occupying the last 43 cm of the wall.
            m.box((sign*2.132,1.116,.152),(.59,.104,.128),'gold')
            m.span((sign*2.349,.746,.157),(sign*1.912,1.106,.152),.096,.074,'iron')
            beacon(m,1.927*sign,1.516,.15,.172)
            m.lathe(sign*1.986,-.14,[(-.223,.229,'shadow'),(.213,.231,'stone'),
                    (.309,.191,'ivory'),(.733,.163,'stone'),(.828,.207,'ivory'),
                    (.901,.124,'lead'),(1.129,.118,'iron')])
            # Return the two handrails down the stair, over pierced balusters.
            x=sign*1.988
            for offset,wd,mat in ((.172,.108,'stone'),(.954,.118,'lead'),(1.017,.067,'gold')):
                m.span((x,offset,-.111),(x,offset-RISE*STEPS,-8.048),wd,.072,mat)
            for i in range(STEPS):
                z=-(i+.55)*GOING
                y=-(i+1)*RISE
                m.lathe(x,z,[(y-.053,.113,'shadow'),(y+.184,.11,'moss'),
                        (y+.334,.084,'stone'),(y+.817,.054,'iron'),
                        (y+.997,.123,'stone'),(y+1.071,.104,'lead')],6)
                if i+1<STEPS:
                    m.span((x,y+.75,z),(x,y+.302,z-GOING),.067,.053,'iron')
        m.disk(0,9.273,.014,1.231,'rose',32)
        m.ring(0,9.273,[(1.209,.011,'iron'),(1.221,.199,'iron'),
               (1.321,.243,'ivory'),(1.359,.208,'stone'),(1.489,-.027,'shadow')])
        for i in range(12):
            a=tau*i/12
            m.span((0,9.273,.077),(1.226*cos(a),9.273+1.226*sin(a),.077),.127,.059,'iron')
    return m


def walk(m):
    """Wind-exposed pier. The roof has failed between the transverse ribs."""
    for sign in (-1,1):
        x=sign*1.989
        for j in range(12):
            z=-8.037-j*1.034
            if (sign<0 and j in (3,4,8)) or (sign>0 and j in (6,7,10)):
                continue
            m.box((x,-2.237,z),(.351,.471,.977),'moss')
            m.box((x,-1.975,z),(.397,.123,1.029),'stone')
            m.lathe(x,z,[(-2.01,.139,'iron'),(-1.869,.148,'stone'),
                    (-1.629,.061,'iron'),(-1.462,.09,'gold'),(-1.223,.034,'iron')],6)
        spans=((0,2),(5,7),(9,11)) if sign<0 else ((0,5),(8,9))
        for a,b in spans:
            m.span((x,-1.579,-8.048-1.034*a),(x,-1.579,-8.048-1.034*b),.082,.071,'iron')
        for z,y in ((-3.18,-.935),(-8.04,-2.41),(-15.437,-2.42)):
            for u in (-.79,.794):
                m.lathe(2.137*sign,z+u,[(y-.491,.316,'shadow'),(y+.653,.287,'moss'),
                        (y+.739,.307,'ivory'),(y+.867,.179,'stone'),(y+5.341,.179,'stone'),
                        (y+5.429,.297,'ivory'),(y+5.758,.307,'shadow')])
            m.box((2.986*sign,y+4.991,z),(2.245,.34,2.42),'stone')
            m.lathe(2.997*sign,z,[(y+5.133,1.078,'moss'),(y+6.163,.973,'stone'),
                   (y+6.672,.992,'shadow'),(y+6.79,1.066,'ivory')])
            fleche(m,2.997*sign,y+6.677,z,1.132,5.475)
        for z in (-8.025,-15.473):
            m.lathe(1.749*sign,z,[(-2.458,.168,'shadow'),(-1.917,.171,'stone'),
                    (-1.811,.098,'gold'),(-.462,.051,'iron'),(-.326,.149,'gold')],6)
            beacon(m,1.749*sign,.062,z,.186)
    for z,offset in ((-3.18,0),(-8.04,-1.03),(-15.437,-1.196)):
        with m.at(0,offset,z):
            m.arch(0,3.614,2.009,3.614,6.968,[(0,-.811,'shadow'),(0,.833,'stone'),
                    (.116,.974,'ivory'),(.267,.884,'shadow'),(.39,1.058,'stone'),
                    (.468,1.02,'ivory'),(.631,.611,'moss'),(.631,-.814,'stone')])


def bridge():
    """A narrow glimpse of the ruined upper court from the stairhead."""
    m=Mason()
    with m.at(-3,0,0):
        walk(m)
        for sign in (-1,1):
            for x,z,h in ((3.018,-20.948,5.639),(7.143,-31.49,12.128),
                          (9.345,-43.117,9.416),(4.509,-48.42,17.92)):
                x*=sign
                h+=.51*sign
                m.lathe(x,z,[(-4.331,1.274,'moss'),(-1.24,1.189,'moss'),
                        (-.757,1.347,'stone'),(-.308,1.081,'stone'),
                        (h-1.342,1.081,'shadow'),(h-.918,1.449,'stone'),
                        (h-.743,1.47,'ivory'),(h-.092,1.287,'stone'),(h,1.503,'lead')])
                fleche(m,x,h,z,1.68,h*.543)
                for dx in (-.438,.438):
                    lancet(m,x+dx,z+1.012,.133,.252,3.087,'amber',False)
        with m.at(0,0,-20.948):
            m.arch(0,4.217,2.049,4.217,7.771,[(0,-.67,'shadow'),(0,.775,'stone'),
                   (.191,.831,'ivory'),(.52,.642,'stone'),(.864,.575,'moss'),
                   (.955,-.67,'stone')])
        beacon(m,0,2.028,-20.937,.407)
        m.pipe((0,2.926,-20.937),(0,7.796,-20.937),.047,'iron',6)
        m.box((-1.816,-2.721,-31.7),(23.723,2.293,2.832),'moss')
        for i in (-4,-3,-1,0,3):
            m.box((2.149*i,-.878,-31.666),(1.341,1.492,2.813),'stone')
            m.box((2.149*i,-.069,-31.652),(1.476,.197,2.936),'ivory')
    return m
