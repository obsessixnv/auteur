"""Street furniture. The trades share iron stock, but have their own painted signs."""
from math import cos, floor, pi, sin, tau
from random import Random

from keep_foundry import link, bell
from keep_houses import window
from keep_ward_finish import Dyer
from keep_mesh import radial, fleche


def device(m,trade):
    """Raised ivory and brass on a lacquered field. Read from either approach."""
    if trade=='gear':
        for y in (-.193,.187):
            for i in range(12):
                def end(k):
                    return .189*cos(tau*k/12),y+.293*sin(tau*k/12),.132
                m.span(end(i),end(i+1),.072,.087,'ivory')
        m.box((0,0,.146),(.104,.279,.079),'gold')
    elif trade=='anvil':
        m.box((-.073,.139,.129),(.666,.214,.113),'ivory')
        m.pipe((.226,.112,.129),(.534,.246,.136),.133,'ivory',6,tip=.018)
        m.box((-.039,-.106,.133),(.226,.327,.099),'ivory')
        for side in (-1,1):
            m.span((-.039,-.103,.123),(-.036+side*.237,-.297,.14),.089,.116,'ivory')
        m.box((-.032,-.337,.131),(.714,.102,.107),'ivory')
    elif trade=='thorn':
        for side in (-1,1):
            for i in range(6):
                def end(k):
                    return .516*cos(pi*k/6),side*.235*sin(pi*k/6),.142
                m.span(end(i),end(i+1),.041,.079,'ivory')
            for x in (-1,0,1):
                m.span((x*.229,side*.198,.139),(x*.336,side*(.446-abs(x)*.066),.111),
                       .048,.053,'gold')
        m.disk(0,0,.121,.156,'ember',16)
        m.disk(0,0,.133,.079,'pitch',12)
    elif trade=='key':
        m.ring(0,.239,[(.123,.094,'gold'),(.127,.151,'gold'),(.214,.163,'ivory'),
                (.212,.114,'gold')],12)
        m.box((0,-.196,.128),(.094,.512,.073),'ivory')
        for h in (-.188,-.369):
            m.box((.13,h,.127),(.265,.079,.081),'ivory')
    else:
        for i in range(12):
            q=tau*i/12
            m.span((.25*cos(q),.25*sin(q),.132),(.457*cos(q),.457*sin(q),.121),.052,.049,'ivory')
        m.ring(0,0,[(.141,.088,'gold'),(.146,.148,'gold'),(.224,.164,'ivory'),
                (.239,.119,'gold')],16)


def sign(trade):
    """One wrought bracket with braces, twin short chains and two-sided emblem."""
    m=Dyer()
    # Hang the shield from the next rail up. At street height it swept over
    # the lens when circling a keeper in the two narrow foundry approaches.
    m.offset=(0,2.18,0)
    m.box((0,3.911,.267),(.183,1.317,.538),'iron')
    m.box((0,4.533,1.394),(.157,.176,2.964),'ash')
    m.span((0,3.313,.323),(0,4.532,1.214),.102,.122,'iron')
    m.span((0,4.577,1.473),(0,5.532,.415),.101,.106,'iron')
    for z in (.464,1.327,2.369,2.828):
        m.box((0,4.536,z),(.181,.202,.158),'gold' if z>2.42 else 'iron')
    m.lathe(0,2.833,[(4.176,.016,'gold'),(4.434,.099,'iron'),(4.676,.112,'iron'),
            (4.864,.022,'gold')],6)
    for z in (1.327,2.369):
        m.pipe((0,4.419,z),(0,4.169,z),.033,'iron',5)
        link(m,0,4.052,z,1.899,.089)
    tint={'gear':'blue','anvil':'cinnabar','thorn':'pitch','key':'ochre','sun':'grey'}[trade]
    for side in (-1,1):
        with m.at(0,3.413,1.847,side*pi*.5):
            m.disk(0,0,.066,.668,tint,16)
            m.ring(0,0,[(.572,.064,'pitch'),(.604,.093,'gold'),(.633,.098,'gold'),
                   (.646,.077,'pitch'),(.724,.113,'oak'),(.773,.102,'gold'),
                   (.797,.069,'iron'),(.796,0,'oak')],16)
            for k in range(8):
                x,y=cos(tau*k/8),sin(tau*k/8)
                m.disk(x*.683,y*.683,.117,.032,'gold',6)
            device(m,trade)
    return m


def cask(m,x,y,z,r,h,opened=False):
    """Oak staves held by two pairs of iron hoops."""
    def width(t):
        return r*(.863+.518*t*(1-t))
    profile=[(y+h*t,width(t),'oak' if 0<t<1 else 'ash') for t in (0,.16,.49,.79,1)]
    m.lathe(x,z,profile,10,caps=False)
    m.lathe(x,z,[(y+h*.926,r*.816,'iron'),(y+h*.966,r*.864,
            'black' if opened else 'boards')],10)
    for t in (.037,.219,.751,.952):
        m.lathe(x,z,[(y+h*(t-.018),width(t),'iron'),(y+h*t,width(t)+.018,'lead'),
                (y+h*(t+.044),width(t)+.014,'iron')],10,caps=False)
    for k in range(10):
        a=(k+.5)*tau/10
        for p,q in ((.046,.493),(.491,.966)):
            m.face([radial(x,z,y+h*t,width(t)+.006,a+u) for t,u in
                    ((p,-.024),(p,.024),(q,.024),(q,-.024))],'pitch')
    if not opened:
        m.pipe((x+.317*r,y+.955*h,z),(x+.317*r,y+.992*h,z),.061,'oak',7)


def coffers(m,x,y,z,w,h,d):
    with m.at(x,y,z):
        m.box((0,h/2,0),(w,h,d),'boards')
        for s in (-1,1):
            for k in (-1,1):
                m.box((s*(w*.5-.034),h*.5,k*d*.5),(.103,h,.081),'oak')
            for v in (.04,h-.041):
                m.box((0,v,s*d*.5),(w+.046,.098,.093),'ash')
                m.box((s*w*.5,v,0),(.081,.096,d+.077),'oak')
            m.span((-.43*w,.091,s*.51*d),(.43*w,h-.073,s*.528*d),.064,.099,'ash')
            m.box((s*.312*w,h+.011,0),(.064,.046,d+.039),'iron')


def stack():
    m=Dyer()
    with m.at(-.798,0,-.147,.096):
        coffers(m,0,.004,0,.968,.659,.864)
        coffers(m,-.022,.699,0,.902,.537,.651)
    cask(m,.155,0,-.141,.413,1.071)
    cask(m,1.028,0,-.202,.364,.87,True)
    with m.at(.794,.003,.417,-.159):
        coffers(m,0,0,0,.793,.442,.422)
    # A bent copper tube left on the cobbles.
    m.pipe((-.511,.055,.544),(.353,.061,.419),.068,'rust',8)
    m.pipe((-.768,.067,.41),(-.475,.055,.543),.071,'gold',8)
    return m


def cart(loaded):
    m=Dyer()
    # The wheels are tire-bound with oak spokes and a protruding axle pin.
    for side in (-1,1):
        with m.at(-.441,.705,side*.772,0 if side>0 else pi):
            m.ring(0,0,[(.548,-.076,'oak'),(.549,.077,'oak'),(.663,.079,'ash'),
                    (.681,.093,'iron'),(.719,.081,'lead'),(.717,-.091,'iron'),
                    (.667,-.092,'iron'),(.548,-.073,'ash')],24)
            for i in range(12):
                a=tau*i/12
                m.span((0,0,.014),(.619*cos(a),.619*sin(a),.009),.091,.066,
                       'ash' if i%2 else 'oak')
            m.pipe((0,0,-.182),(0,0,.156),.153,'oak',10)
            m.pipe((0,0,.125),(0,0,.163),.163,'iron',10)
            m.pipe((0,0,.148),(0,0,.233),.088,'gold',8)
    m.pipe((-.44,.699,-.894),(-.44,.699,.899),.108,'iron',8)
    m.box((-.214,.846,0),(2.391,.173,1.279),'oak')
    for s in (-1,1):
        m.span((.031,.758,s*.471),(1.898,.087,s*.613),.124,.137,'ash')
        m.span((1.631,.181,s*.592),(1.857,.101,s*.611),.142,.166,'iron')
        for h in (1.017,1.273):
            m.box((-.26,h,s*.613),(2.421,.19,.076),'boards')
            if s>0:
                m.box((-1.441,h,0),(.084,.19,1.265),'boards')
        for x in (-1.396,-.692,.376,.893):
            m.box((x,1.104,s*.653),(.103,.746,.079),'oak')
            m.box((x,1.408,s*.648),(.119,.074,.094),'iron')
            if s>0:
                m.disk(x,1.282,.698,.03,'gold',6)
    if loaded:
        # The test casting bears the same pointed ribs as the big bell.
        bell(m,-.567,.897,0,.596)
        for k in range(10):
            with m.at(-.567,.897,0,k*tau/10):
                for sign in (-1,1):
                    edge=(sign*.063,.551,.401)
                    m.span((0,.749,.363),edge,.026,.032,'brass')
                    m.span(edge,(0,.339,.469),.024,.033,'bronze')
                m.disk(0,.554,.408,.033,'gold',6)
        for sign in (-1,1):
            m.box((-.559,.976,.414*sign),(1.286,.124,.188),'ash')
            m.span((-1.039,1.128,.656*sign),(-.594,1.863,.211*sign),.04,.046,'pitch')
            m.span((-.021,1.118,.657*sign),(-.487,1.811,.235*sign),.039,.042,'oak')
        cask(m,.416,.937,.032,.285,.812)
    else:
        coffers(m,-.899,.945,0,.833,.726,.814)
        coffers(m,.061,.948,.088,.662,.557,.817)
        for k in range(5):
            h=1.493+.032*k
            m.span((-1.427,h+.136,.123*k-.424),(1.389,h-.149,.133*k-.298),.113,.092,
                   'ash' if k%3 else 'oak')
    return m


def stall(dyed):
    m=Dyer()
    # A rushlight under the canopy picks out the wares.
    m.offset=(0,-1.926,-.575)
    m.lathe(0,.575,[(1.679,.071,'iron'),(1.743,.146,'gold'),(1.808,.127,'rust'),
            (2.071,.11,'ember'),(2.117,.138,'iron'),(2.231,.043,'lead')],6)
    for x in (-.116,.116):
        m.box((x,1.962,.584),(.038,.366,.04),'iron')
    m.pipe((0,2.178,.578),(0,2.646,.721),.027,'iron',5)
    # The upper sheet is sewn from bowed strips and cut ragged along the apron.
    for s in (-1,1):
        for z in (-.611,.716):
            h=3.401 if z<0 else 2.67
            m.box((1.749*s,h*.5,z),(.119,h+.134,.135),'oak')
            m.box((1.749*s,.14,z),(.182,.335,.164),'iron')
            m.span((1.749*s,h-.612,z),(1.196*s,h,z),.096,.118,'oak')
        m.span((1.749*s,3.406,-.719),(1.749*s,2.675,.72),.139,.137,'ash')
    m.box((0,2.658,.737),(3.923,.142,.133),'oak')
    m.box((0,3.403,-.667),(3.899,.128,.142),'ash')
    for i in range(11):
        x=(i-5)*.352
        tone='cinnabar' if dyed else 'blue'
        mat=tone if i%4!=3 else 'ochre'
        def p(j,v):
            y=3.555-.724*v+.066*sin(tau*v)+.048*abs(j)
            return x+j*.181,y,-.747+v*1.584
        for j in (-1,0):
            for k in range(4):
                v=k*.25
                patch=[p(j,v),p(j,v+.25),p(j+1,v+.25),p(j+1,v)]
                m.face(patch,mat)
                m.face(patch[::-1],'boards')
            low=2.455+.075*sin(i*3.149+j)
            m.face([(x+j*.181,low,.852),(x+(j+1)*.181,low,.852),
                    p(j+1,1),p(j,1)],mat)
    m.box((0,.802,0),(3.577,.194,1.114),'boards')
    for x in (-1.396,1.396):
        m.span((x,.071,-.581),(x,.713,.371),.123,.13,'oak')
        m.span((x,.071,.58),(x,.721,-.363),.118,.128,'oak')
    coffers(m,-1.147,.906,0,.807,.454,.762)
    if dyed:
        for i in range(4):
            bell(m,-.427+.539*i,.892,-.038,.246-.028*(i%2))
    else:
        cask(m,-.164,.901,-.037,.341,.756,True)
        cask(m,.703,.901,.011,.323,.59)
    for x in (-.917,-.429,.163,.816):
        m.pipe((x,.023,.329),(.309+x,.046,.541),.046,'rust',6)
    return m


def crossing(warm):
    """A covered gallery tying two rows of houses above the lane."""
    m=Dyer()
    tint='ochre' if warm else 'grey'
    m.box((0,.171,0),(12.343,.273,2.666),'boards')
    m.box((0,1.641,0),(12.539,2.771,2.327),tint)
    for x in (-5.891,-3.925,-1.943,0,1.961,3.934,5.898):
        m.box((x,-.037,0),(.191,.225,3.244),'oak')
    for side in (-1,1):
        with m.at(0,0,0,0 if side>0 else pi):
            m.box((0,.121,1.293),(12.462,.328,.333),'pitch')
            m.box((0,2.809,1.229),(12.361,.237,.282),'oak')
            for i in range(-3,4):
                x=i*1.956
                m.box((x,1.428,1.236),(.185,2.847,.177),'oak')
                if i<3:
                    window(m,x+.978,.925,1.188,.866,1.397,
                           ('amber' if warm else 'moon') if i%3 else 'black','pitch')
            for s in (-1,1):
                m.span((s*5.77,-1.869,1.265),(s*2.636,.159,1.241),.237,.261,'oak')
                m.span((s*4.534,-1.037,1.271),(s*4.385,.106,1.268),.149,.161,'pitch')
                m.span((s*5.447,-.702,1.271),(s*3.634,-.596,1.251),.124,.133,'pitch')
            m.face([(-6.19,2.891,1.59),(6.19,2.891,1.59),(6.19,4.69,0),(-6.19,4.69,0)],
                   'tiles' if warm else 'slate')
            m.box((0,2.879,1.583),(12.452,.127,.146),'lead')
    m.box((0,4.685,0),(12.544,.223,.181),'lead')
    return m


def bunting(warm):
    """Under sagging house lines the dyer's marks are ragged at the hem."""
    m=Dyer()
    def point(u):
        return 12.481*u,.396*u+3.173*u*u,.726*u+.139*cos(u*5)
    for i in range(-12,12):
        m.span(point(i/24),point((i+1)/24),.036,.037,'pitch')
    for i in range(-6,7):
        if i in (-4,3):
            continue
        colour='cinnabar' if warm else 'blue'
        shade=colour if i%3 else 'ochre'
        u=i/16
        h=.488+.511*(.5+.5*cos(i*3.916))
        def p(k,j):
            x,y,z=point(u+.021*k)
            return x-.17*j,y-h*j*(1-.46*abs(k)),z+.281*j+.038*cos(2*i+6*k+5*j)
        for a,b in ((-1,-.38),(-.38,.21),(.21,.56),(.56,1)):
            for j in (0,.5):
                quad=[p(a,j),p(a,j+.5),p(b,j+.5),p(b,j)]
                for tri in (quad[:3],[quad[0],quad[2],quad[3]]):
                    m.face(tri,shade)
                    m.face(tri[::-1],shade)
        x,y,z=p(0,.027)
        m.box((x,y,z),(.404,.093,.044),'gold')
    return m


def skyline(fort):
    """Beyond the street roofs, high stacks punctuate the ridge of the city."""
    m=Dyer()
    for i,(x,z,h,r) in enumerate(((-8.97,-4.01,23.64,4.52),(0,0,35.81,5.396),
                                  (7.148,1.839,19.156,3.911))):
        with m.at(x,0,z):
            drum=[(h*.1*j,r,'ashlar' if j%3 else 'soot') for j in range(2,10)]
            m.lathe(0,0,[(-6,r,'soot'),*drum,(h-1.339,r,'ashlar'),(h-.723,r+.731,'soot'),
                    (h-.401,r+.87,'stone'),(h,r+.688,'ashlar')],8)
            for k in range(8):
                with m.at(0,0,0,k*pi/4):
                    for u in (-.622,.622):
                        m.box((u,h-5.01,.921*r),(.642,4.324,.257),
                              'amber' if (i+k)%3 else 'black')
                    m.box((1.418,h-9.73,.901*r),(.266,18.783,.484),'soot')
                    if fort or i==0:
                        m.box((0,h+.533,.984*r),(1.279,1.231,.618),'ashlar')
                        m.box((0,h+1.141,.984*r),(1.498,.144,.753),'stone')
            if not fort or i==1:
                fleche(m,0,h-.19,0,r+.993,13.881 if i==2 else 22.381,'slate')
                for t in range(4):
                    a=tau*t/4+pi/4
                    u,v=r*sin(a),r*cos(a)
                    m.lathe(u,v,[(h-2.993,.672,'soot'),(h+1.869,.711,'ashlar')],6)
                    fleche(m,u,h+1.806,v,1.025,6.672 if i==1 else 4.197,'slate',6)
    return m


def gutters(s,edges):
    """Thin gutter stones, drain grilles and iron edging along each changing grade."""
    rng=Random(882)
    parts={}
    for axis,line,side,a,b in edges:
        if not axis and line<0:
            continue
        start,end=a+.513,b-.513
        if axis and abs(line)==10:
            start=3.15
        if end-start<1:
            continue
        count=round((end-start)/.873)
        step=(end-start)/count
        for i in range(count):
            u,v=start+i*step,start+(i+1)*step
            x,z=(line,u) if axis else (u,line)
            key=(floor(x/39),floor(z/39))
            if key not in parts:
                parts[key]=Dyer()
            m=parts[key]
            ox,oz=key[0]*39+19.5,key[1]*39+19.5
            m.offset=(-ox,0,-oz)
            order=side if axis else -side
            def p(t,d,h):
                a,b=(line+side*d,t) if axis else (t,line+side*d)
                return a,s.elevation(a,b)+h,b
            def strip(w,d,h,start=u,end=v,mat='iron'):
                m.face([p(start,w,h),p(end,w,h),p(end,d,h),p(start,d,h)][::order],mat)
            # The channel is dark with runoff, broken by repeating iron gratings.
            strip(.226,.788,.016,mat='soot')
            strip(.747,.791,.028,mat='lead')
            left=.259+rng.uniform(-.041,.051)
            right=.544+rng.uniform(-.029,.026)
            h=rng.uniform(.058,.096)
            mat=rng.choice(('stone','ashlar','ashlar','grey','soot'))
            strip(left,right,h,u+.013,v-.002,mat)
            m.face([p(u+.013,right,h),p(v-.002,right,h),p(v-.002,right,.015),
                    p(u+.013,right,.015)][::order],mat)
            if (i+int(abs(line)))%7==1:
                for k in range(9):
                    grate=u+.104*k*step
                    strip(.573,.774,.051,grate,grate+.051,'lead' if k%4 else 'iron')
                for d in (.571,.754):
                    strip(d,d+.029,.054,u,v-.044,'iron')
    return parts
