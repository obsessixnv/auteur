"""Memorial stones, suspended banners and the wreck of a funeral coach."""
from math import cos,pi,sin,tau
from random import Random

from workshop import art
from keep_mesh import fleche,pointed
from keep_march_patina import Patina
from reliquaries import candle


def halo(m,x,y,z,r,metal='gold',n=14):
    m.ring(x,y,[(r*.832,z-.047,'iron'),(r*.853,z+.011,metal),
           (r*.964,z+.023,metal),(r,z-.029,'shadow')],n)


def inscription(m,y,z,index):
    """A date cut into the plinth. Each family has a different terminal glyph."""
    pattern=('XIII','XIX','VI','LV','XXI','XLI')[index]
    spacing=.14
    for j,glyph in enumerate(pattern):
        x=(j-(len(pattern)-1)*.5)*spacing
        a=.043
        for sign in (-1,1):
            if glyph=='I':
                m.box((x,y+.071*sign,z),(.066,.012,.021),'stone')
            elif glyph=='L' and sign<0:
                m.box((x,y-.071,z),(.1,.013,.022),'ivory')
            elif glyph in 'VX':
                m.span((x+sign*a,y+.067,z),(x-(sign*a if glyph=='X' else 0),y-.067,z),
                       .019,.022,'stone')
        if glyph in 'LI':
            m.box((x-(a if glyph=='L' else 0),y,z),(.02,.142,.023),'stone')


def broken(m,h):
    edge=[(-.446,.466),(.464,.466),(.456,h-.276),(.331,h-.288),
          (.292,h-.147),(.079,h-.115),(.019,h+.09),(-.081,h+.123),
          (-.223,h+.121),(-.341,h+.204),(-.47,h+.213)]
    for i,(x,y) in enumerate(edge):
        a,b=edge[i-1]
        m.face([(a,b,-.172),(x,y,-.172),(x,y,.173),(a,b,.173)][::-1],
               'ivory' if i in (3,7,9) else 'stone')
        for side in (-1,1):
            z=.173*side
            m.face([(0,.79,z),(a,b,z),(x,y,z)][::side],'shadow')
    for i in range(3):
        m.span((.21*i-.371,h+.13-.137*i,.117),
               (.21*i-.502,h+.216-.113*i,.129),.047,.063,'lead')


def tablet(index,outer=False,narrow=False):
    """Corbels carry the stelae beyond the parapet and clear of passing heads."""
    m=Patina((.829,.614,.93) if narrow else None)
    setback=2.786 if outer else 1.409
    h=(1.887,1.71,2.067,1.536,2.44,1.784)[index]
    rng=Random(index+412)
    with m.at(0,0,-setback):
        # The footing projects from the bridge pier beneath the railing.
        for x in (-.358,.358):
            m.span((x,-1.69,1.118),(x,.038,-.418),.28,.315,'moss')
            m.box((x,-.213,.357),(.31,.442,1.393),'shadow')
        m.box((0,.091,.413),(1.322,.326,1.782),'stone')
        m.box((0,.279,.155),(1.426,.137,1.235),'ivory')
        m.box((0,.449,0),(1.081,.343,.76),'moss')
        m.box((0,.612,.005),(1.167,.135,.832),'stone')
        m.box((0,.959,.007),(.941,.605,.593),'shadow')
        m.box((0,1.263,.02),(1.028,.137,.681),'ivory')
        m.box((0,1.353,.016),(1.065,.105,.772),'moss')
        if index==3:
            broken(m,h+.17)
        elif index==1:
            m.box((0,1.694,0),(.811,.712,.397),'shadow')
            m.box((0,2.034,.025),(1.015,.169,.451),'stone')
            m.lathe(0,.044,[(2.108,.313,'moss'),(2.238,.21,'ivory'),
                (2.417,.356,'stone'),(2.489,.381,'lead'),(2.553,.217,'shadow'),
                (2.684,.069,'stone'),(2.719,.041,'gold')],8)
        else:
            top=h+.8
            spring=top-.727
            m.box((0,(1.373+spring)*.5,0),(.858,spring-1.291,.314),'shadow')
            m.pane(0,.163,1.338,.363,spring,top,'black',6)
            m.arch(0,1.378,.368,spring,top,[(0,.124,'black'),(.016,.259,'lead'),
                (.06,.268,'stone'),(.107,.193,'ivory'),(.157,.217,'moss'),
                (.157,-.194,'stone')],6)
            for s in (-1,1):
                m.lathe(.438*s,.13,[(1.356,.119,'stone'),(1.462,.09,'ivory'),
                    (spring-.117,.069,'stone'),(spring,.106,'gold'),
                    (spring+.065,.111,'stone')],6)
            if index in (2,4):
                for s in (-1,1):
                    for i,(x,y) in enumerate(pointed(.368,spring,top,.157,n=5)[:-1]):
                        m.pipe((x*s,y,.032),((x+.073)*s,y+.178,.071),.067,
                               'ivory' if i%2 else 'stone',5,tip=.023)
                fleche(m,0,top+.138,.051,.157,.486,'stone',5)
        if index in (0,2,4,5):
            cy=h+.097
            halo(m,0,cy,.226,.252,'copper')
            if index==2:
                m.lathe(0,.219,[(cy-.231,.027,'lead'),(cy-.142,.173,'stone'),
                    (cy+.111,.139,'ivory'),(cy+.188,.069,'gold')],7)
            else:
                for s in (-1,1):
                    x=.141*s
                    m.span((x,cy,.247),(0,cy+.194,.247),.029,.044,'gold')
                    m.span((x,cy,.247),(0,cy-.251,.247),.034,.031,'copper')
                    m.span((x,cy,.248),(1.75*x,cy+.167,.252),.021,.025,'gold')
                m.pipe((0,cy-.28,.247),(0,cy+.312,.247),.021,'gold',6)
        inscription(m,1.577,.214 if index==1 else .185,index)
        for j in range((2,0,4,5,0,3)[index]):
            x=.413 if j==0 else -.366+.143*(j-1)
            z=.592+.092*sin(j+index*2)
            candle(m,x,.344,z,rng.uniform(.178,.593),rng.uniform(.027,.051))
        if index in (1,3,4):
            for j in range(3):
                x=.274*cos(j*2.7)
                candle(m,x,1.405,.319,.136+.24*abs(sin(index+j*2.3)),.038)
        for k in range(index%4):
            # Dead ivy curls around the inscription.
            last=None
            for i in range(8):
                x=.418-.086*k+.046*sin(k*7+i)
                p=(x,1.459-.122*i,.397+.028*cos(i))
                if last:m.pipe(last,p,.013,'moss',4)
                last=p
                a,b,c=p
                sign=-1 if i%2 else 1
                m.face([p,(a+.061*sign,b-.146,c+.064),(a+.118*sign,b-.107,c+.031),
                       (a+.086*sign,b-.028,c+.011)][::sign],'moss')
    return m


def cloth(m,point,nx,ny,tone='cloth',holes=None):
    """Fold a complete embroidered panel over a two-sided worn grid."""
    grid=[[point(i/nx,j/ny) for i in range(nx+1)] for j in range(ny+1)]
    for j in range(ny):
        for i in range(nx):
            if holes and (i,j) in holes:continue
            for step in ([(0,0),(0,1),(1,1)],[(0,0),(1,1),(1,0)]):
                pts=[grid[j+y][i+x] for x,y in step]
                uv=[((i+x)/nx,(j+y)/ny) for x,y in step]
                m.face(pts,tone,uvs=uv)
                m.face(pts[::-1],tone,uvs=uv[::-1])


def pall(seed,side,bridge=False):
    """Shredded silk held by straps, blowing away from the playable viaduct."""
    m=Patina()
    rng=Random(461+seed)
    x=-.791
    offset=(4.752 if bridge else 2.034)*side
    with m.at(x,0,-offset):
        run=2.842 if bridge else 1.682
        m.box((run*.5-.433,.154,side*.084),(run,.411,.533),'stone')
        m.span((run-.387,-run*.819,0),(-.116,.073,0),.237,.219,'stone')
        m.lathe(0,0,[(-.33,.142,'iron'),(.307,.204,'shadow'),
            (.493,.143,'copper'),(.63,.179,'lead'),(.76,.111,'iron'),
            (5.726,.074,'wood'),(5.771,.136,'copper'),(5.918,.076,'lead'),
            (6.148,.127,'gold'),(6.463,.021,'lead')],8)
        for i in range(5):
            h=.693+i*1.229
            m.lathe(0,0,[(h,.119,'iron'),(h+.063,.124,'copper'),
                (h+.105,.107,'gold')],8)
        m.pipe((.264,5.598,.026),(-2.024,5.65,.051),.059,'wood',8)
        m.pipe((0,4.682,.033),(-.988,5.619,.041),.031,'copper',6)
        for i in range(6):
            a=-.179-.321*i
            m.pipe((a,5.721,.051),(a,5.263,.066),.038,'gold',5)
        hems=[rng.uniform(.0,.37) for i in range(25)]
        for j in range(7):
            i=rng.randrange(24)
            hems[i]=rng.uniform(.7,1.38)
            hems[i+1]+=.41
        holes={(rng.randrange(24),rng.randrange(8,21)) for i in range(8)}
        def shape(u,t):
            a=-.151-1.668*u-.142*t-.089*sin(u*6.633+t*3.19)-.095*t*t
            y=5.478-2.207*t-.081*sin(pi*u)+hems[round(u*24)]*t**5
            z=(.13+.117*sin(u*19+.66*t)+.036*sin(43*u+4*t)+
               t*(.481*sin(5.688*t+seed)+.264*t+.181*u))
            return a,y,z
        cloth(m,shape,24,21,holes=holes)
        for j in range(7):
            u=(j+.37)/7
            a,b,c=shape(u,.99)
            m.pipe((a,b,c),(a-.104,b-rng.uniform(.088,.58),c+.187),.013,'gold',4,tip=.003)
        halo(m,.002,6.199,.023,.226,'copper')
    return m


def wheel(m,r,broken=False):
    """Thin metal tyre, paired wooden felloes and a carved central boss."""
    for side in (-1,1):
        m.ring(0,0,[(r*.837,-.012*side,'wood'),(r*.866,.046*side,'wood'),
                      (r*.953,.044*side,'shadow'),(r*.966,.053*side,'lead'),
                      (r,.051*side,'iron'),(r,0,'iron')],24)
    for i in range(14):
        a=tau*i/14
        s,c=sin(a),cos(a)
        if broken and i in (0,1,13):
            m.pipe((.04*s,.042*c,0),(.09+.193*s,.209*c,.14),.027,'wood',5,tip=.012)
        else:
            m.pipe((.049*s,.054*c,.013),(r*.91*s,r*.91*c,-.012),.029,'wood',6,tip=.014)
            m.pipe((.092*s,.093*c,.013),(.127*s,.127*c,.01),.035,'copper',6)
        m.disk(.91*r*s,.91*r*c,.051,.011,'gold',5)
    m.pipe((0,0,-.116),(0,0,.076),.098,'wood',8,tip=.081)
    m.pipe((0,0,.071),(0,0,.109),.086,'copper',8,tip=.071)
    m.pipe((0,0,.106),(0,0,.132),.054,'gold',6,tip=.029)


def carriage(variant):
    """A halted cortège, a coach stripped for salvage, then a broken axle."""
    m=Patina()
    for z in (-1.006,1.043):
        m.pipe((-.559,.522,z),(.559,.522,z),.066,'iron',8)
        m.pipe((-.34,.611,z),(.34,.611,z),.086,'wood',7)
        for side in (-1,1):
            with m.at(side*.552,.524,z,side*pi*.5):
                wheel(m,.528,variant==2 and z>0)
            for offset in (-1,1):
                m.span((side*.354,.535,z),(side*.364,.841,z+offset*.327),.079,.062,'wood')
            m.pipe((side*.417,.518,z),(side*.417,.724,z),.061,'copper',6)
    m.box((0,.761,0),(.811,.161,2.964),'black')
    for j in range(9):
        m.box(((j-4)*.103,.844,.017),(.096,.061,2.899),'wood')
    for y,h,mat in ((.797,.061,'iron'),(.896,.057,'gold'),(1.276,.098,'copper'),(1.35,.052,'gold')):
        m.box((0,y,.072),(.957,h,2.795),mat)
    for sign in (-1,1):
        with m.at(.436*sign,0,.072,sign*.5*pi):
            for i in range(-2,3):
                x=.495*i
                m.box((x,1.079,0),(.47,.313,.087),'wood')
                m.box((x,1.083,.062),(.433,.242,.052),'shadow')
                m.box((x,1.078,.086),(.377,.197,.025),'black')
                for s in (-1,1):
                    m.span((x+.162*s,1.078,.11),(x,1.167,.11),.014,.016,'copper')
                    m.span((x+.162*s,1.078,.11),(x,.996,.11),.014,.016,'gold')
                m.disk(x,1.078,.114,.044,'gold',8)
            for x in (-1.292,-.801,-.261,.261,.801,1.292):
                m.lathe(x,0,[(.881,.05,'wood'),(1.277,.049,'copper'),
                    (1.318,.067,'gold'),(1.416,.059,'iron'),(1.471,.034,'gold'),
                    (1.862,.031,'wood'),(1.937,.043,'gold'),(1.994,.061,'copper')],6)
            for i in range(-2,3):
                x=.525*i
                m.arch(x,1.366,.197,1.713,1.952,
                     [(0,-.041,'black'),(.005,.032,'gold'),(.061,.041,'copper'),
                      (.079,-.04,'wood')],4)
                if variant==1 and i>0 or variant==2 and i%2==0:
                    m.span((x-.219,1.413,.068),(x+.274,1.686,.093),.032,.094,'wood')
                    continue
                m.pane(x,-.041,1.365,.2,1.725,1.96,'black',5)
                for s in (-1,1):
                    m.span((x+.161*s,1.391,.027),(x+.184*s,1.682,.041),.029,.018,'copper')
                def folds(u,t):
                    return (x+.32*(u-.5)*(1-.527*t),1.837-.413*t-.063*sin(7*u),
                            .013+.041*sin(16*u+t))
                cloth(m,folds,7,3)
            for y,h,mat in ((1.978,.119,'wood'),(2.012,.037,'gold'),(2.059,.063,'lead')):
                m.box((0,y,-.021),(2.848,h,.191),mat)
        for z in (-1.211,1.349):
            m.lathe(.43*sign,z,[(1.968,.068,'lead'),(2.093,.055,'gold'),
                    (2.144,.083,'iron'),(2.293,.061,'gold'),(2.497,.006,'iron')],6)
        m.span((sign*.369,.813,-1.022),(sign*.433,.147,-1.848),.069,.082,'wood')
        # The former footstep hangs from its rings.
        if sign==-1 or variant:
            m.box((.564*sign,.567,.097),(.231,.046,.846),'iron')
            for z in (-.212,.381):
                m.span((.421*sign,.83,z),(.553*sign,.569,z),.041,.039,'lead')
    for side in (-1,1):
        with m.at(0,0,.069+side*1.319,0 if side>0 else pi):
            m.box((0,1.088,0),(.834,.336,.108),'wood')
            m.box((0,1.121,.069),(.68,.229,.046),'shadow')
            m.arch(0,1.354,.326,1.761,2.208,[(0,-.012,'black'),(.024,.067,'copper'),
                       (.089,.067,'gold'),(.127,-.047,'wood')],6)
            m.pane(0,-.013,1.343,.332,1.765,2.207,'black',6)
            def mourning(u,t):
                return ((u-.5)*.686,2.074-.698*t-.163*abs(2*u-1)+.117*t*sin(u*pi),
                        .035+.053*sin(25*u+1.6*t))
            cloth(m,mourning,14,6)
            halo(m,0,1.651,.144,.171,'gold')
            for i in range(7):
                m.box(((i-3)*.094,1.693,.123),(.012,.684,.019),'lead')
            for sign in (-1,1):
                x=sign*.386
                m.span((x,1.537,.012),(x,1.718,.171),.038,.042,'copper')
                m.lathe(x,.17,[(1.632,.017,'gold'),(1.693,.086,'iron'),
                    (1.812,.083,'ember' if side>0 and variant==0 else 'amber'),
                    (1.869,.092,'gold'),(1.962,.011,'lead')],6)
    # Pitched ribs of the hood. A strip is missing over the abandoned coach.
    def cover(i,z,r=1.):
        a=pi*i/12
        return r*.511*cos(a),2.057+r*.297*sin(a),z
    for i in range(12):
        if variant==2 and 3<=i<=5:continue
        for j in range(4):
            a=-1.349+j*.711
            b=a+.709
            m.face([cover(i,a),cover(i+1,a),cover(i+1,b),cover(i,b)],'lead' if i%4==0 else 'iron')
    for i in range(5):
        z=-1.354+i*.713
        for j in range(12):
            m.span(cover(j,z,1.033),cover(j+1,z,1.033),.044,.048,'copper')
    if variant==0:
        m.lathe(0,.069,[(2.341,.169,'copper'),(2.489,.117,'gold'),
            (2.544,.063,'lead'),(2.782,.022,'iron')],8)
        halo(m,0,2.617,.105,.151,'gold')
    if variant in (0,2):
        for side in (-1,1):
            m.pipe((side*.276,1.064,1.446),(side*.302,.783,1.598),.023,'copper',6)
        def shroud(u,t):
            return ((u-.5)*.497-.044*sin(7*t),1.1-.991*t+.067*cos(t*12+u*5),
                    1.472+.329*t+.049*sin(u*15+t*2))
        cloth(m,shroud,12,10)
    return m


def detritus(seed):
    """Splintered rails and scattered chips. Half the footstones are below the mud."""
    m=Patina()
    rng=Random(471+seed)
    for i in range(90):
        x=rng.uniform(-1.973,1.847)
        z=rng.gauss(0,.388)
        w=rng.uniform(.076,.263) if i<22 else rng.uniform(.017,.113)
        h=w*rng.uniform(.279,.847)
        tone=rng.choice(('shadow','moss','black','stone','shadow'))
        n=rng.randrange(4,8)
        phase=rng.random()*tau
        top=[]
        mid=[]
        for j in range(n):
            angle=phase+tau*(j+rng.uniform(-.172,.163))/n
            radius=w*rng.uniform(.737,1.297)
            a,b=radius*sin(angle),.703*radius*cos(angle)
            mid.append((x+a,-.038,z+b))
            top.append((x+.716*a+.097*w,h*rng.uniform(.392,1.16),z+.649*b))
        crown=(x+.158*w,h*1.173,z-.063*w)
        for j in range(n):
            m.fold([mid[j-1],mid[j],top[j],top[j-1]],tone)
            m.face([crown,top[j-1],top[j]],'stone' if j==2 and i%3==0 else tone)
    for i in range(5):
        x=rng.uniform(-1.04,1.371)
        y=rng.uniform(.041,.183)
        z=rng.uniform(-.464,.302)
        length=rng.uniform(.523,1.687)
        with m.at(x,y,z,rng.uniform(-1.739,1.826)):
            m.span((0,-.013,-length*.5),(.011,.037,length*.5),.132,.081,'wood')
            for j in range(4):
                v=(j-1.5)*.027
                m.face([(v-.012,-.015,-length*.489),(v+.028,-.015,-length*.489),
                  (v+.029,-.014,-length*.512-rng.uniform(.031,.248))],'wood')
            m.box((.008,.027,length*.319),(.137,.101,.076),'iron')
    return m
