"""Brass racks and pinions on a portcullis that retracts below the water."""
from math import cos, pi, sin, tau

from inundation_copper import bezel
from keep_mesh import fleche
from inundation_arch import rib


def hub(m,x,h,z,radius,teeth):
    """Housed bearings, iron spokes and a worn replaceable outer gear."""
    bezel(m,x,h,[(1.026*radius,z-.228,'lead'),(1.026*radius,z+.154,'iron'),
           (.971*radius,z+.246,'copper'),(.914*radius,z+.222,'lead'),
           (.844*radius,z+.256,'gold'),(.801*radius,z+.113,'copper'),
           (.792*radius,z-.162,'wood'),(.964*radius,z-.236,'iron')],2*teeth)
    for i in range(teeth):
        a=tau*i/teeth
        def p(r,d=0):
            return x+radius*r*cos(a),h+radius*r*sin(a),z+d
        m.span(p(.98),p(1.124),.216,.137,'copper' if i%3 else 'iron')
        if i%2==0:
            m.span(p(.103),p(.874),.143,.164,'copper')
            m.disk(*p(.914,.229),.061,'gold',6)
    m.pipe((x,h,z-.734),(x,h,z+.292),.292,'lead',10)
    m.pipe((x,h,z+.24),(x,h,z+.407),.219,'gold',10)
    m.pipe((x,h,z+.347),(x,h,z+.53),.14,'black',6)


def channel(m,sign):
    """A slotted guide captures the raised gate. Rivets mark older tide levels."""
    s=sign
    for z in (-.141,.186):
        m.box((s*6.124,2.669,z),(.493,6.432,.139),'iron')
        m.box((s*5.973,2.738,z+.087),(.063,6.087,.072),'gold')
    m.box((s*6.164,2.267,.034),(.281,5.641,.329),'wood')
    m.box((s*6.479,2.961,.031),(.417,6.928,1.311),'stone')
    m.box((s*6.481,.326,.047),(.844,.637,1.813),'moss')
    m.box((s*6.471,.727,.048),(.719,.261,1.624),'shadow')
    m.box((s*6.507,3.151,.73),(.177,4.633,.271),'iron')
    for j in range(17):
        h=.391+j*.271
        m.box((s*6.127,h,.266),(.147 if j%5 else .251,.037,.064),'ivory')
        if j%5==0:
            m.disk(s*6.294,h,.34,.067,'gold',7)
    for j in range(5):
        h=1.334+j*.739
        m.box((s*6.503,h,.771),(.417,.157,.352),'copper')
        m.disk(s*6.503,h,.973,.067,'gold',6)
    for h in (4.791,5.187,5.636,7.929):
        m.box((s*6.478,h,.026),(.716,.212,1.571),'lead')
    for j in range(2):
        m.span((s*6.411,4.413,.669-.96*j),(s*4.714,5.121,.563-.861*j),
               .14,.184,'iron')
    m.box((s*6.389,6.649,.042),(.615,2.729,1.342),'moss')
    m.box((s*6.448,8.094,.038),(.861,.429,1.644),'stone')
    fleche(m,s*6.437,8.23,.023,.646,3.11,'slate',6)


def gallery(m):
    """The bridge was built for the keepers, with the mechanism at eye level."""
    m.box((0,5.047,-.021),(13.091,.382,1.628),'wood')
    for z in (-.824,.846):
        m.box((0,4.89,z),(12.817,.149,.153),'lead')
        m.box((0,5.219,z),(12.871,.179,.147),'copper')
        m.box((0,5.179,z+.036),(12.646,.034,.196),'gold')
        for j in range(-9,10):
            x=.636*j
            m.box((x,5.023,z),(.091,.407,.194),'iron')
            m.disk(x,5.042,z+.107,.044,'gold',6)
    for j in range(-8,9):
        x=j*.684
        m.box((x,5.839,-.774),(.081,1.198,.116),'iron')
        m.box((x,6.42,-.776),(.147,.106,.166),'gold')
        if j<8:
            m.span((x,5.476,-.758),(x+.684,6.319,-.75),.057,.069,'lead')
    m.box((0,6.353,-.775),(12.912,.117,.18),'copper')
    for s in (-1,1):
        m.span((s*5.97,5.233,-.024),(s*1.41,10.884,-.04),.514,.527,'wood')
        m.span((s*5.661,5.271,-.707),(s*.356,9.246,-.77),.219,.337,'lead')
        m.span((s*5.347,5.281,.577),(s*1.391,8.101,.533),.191,.323,'copper')
        m.box((s*4.936,6.123,.232),(.371,1.886,.493),'wood')
        for z in (-.443,.476):
            m.span((s*6.409,7.534,z),(s*4.822,6.718,z),.326,.241,'lead')
        hub(m,s*4.936,6.788,1.166,1.211,18)
        hub(m,s*3.509,5.991,1.539,.611,12)
        for t in (0,1):
            m.span((s*(4.063+t*.078),7.69,1.166),
                   (s*(1.391+t*.078),12.073,.441),.041,.071,'iron')
        # A pawl drops down onto the outer drum.
        m.span((s*6.21,8.457,1.492),(s*5.947,7.423,1.377),.131,.162,'gold')
    m.box((0,5.954,.128),(5.117,.681,.681),'wood')
    for h in (5.616,6.218):
        m.box((0,h,.174),(5.316,.149,.766),'copper')
    for j in range(-3,4):
        x=j*.701
        m.pane(x,.476,5.663,.244,5.894,6.142,'black',3)
        m.arch(x,5.664,.237,5.899,6.131,[(0,.46,'lead'),(0,.511,'lead'),
               (.061,.547,'gold'),(.11,.461,'iron')],3)


def rear(m):
    """An exposed drum and tensioning arms are visible from the far bank."""
    with m.at(0,9.331,-.674,pi):
        bezel(m,0,0,[(3.241,-.213,'lead'),(3.191,.367,'iron'),
               (2.957,.477,'gold'),(2.84,.446,'copper'),(2.657,-.073,'black')],40)
        m.disk(0,0,.137,2.916,'wood',32)
        hub(m,0,0,.457,2.342,24)
        for i in range(16):
            a=tau*i/16
            m.disk(3.046*cos(a),3.046*sin(a),.502,.092,'gold',6)
        for s in (-1,1):
            m.span((s*5.404,-2.047,.209),(s*4.881,1.427,.161),.348,.361,'wood')
            m.span((s*4.881,1.427,.161),(s*.774,2.391,.26),.226,.236,'lead')


def balances(m):
    """The weights hang freely between two long iron guide rods."""
    for side in (-1,1):
        x=side*5.069
        y=9.514+side*.619
        reach=13.89-y
        for h in (8.369,13.114,13.659):
            m.box((x,h,.144),(.896,.179,.517),'lead')
            m.box((x,h+.044,.442),(.639,.127,.144),'copper')
        for s in (-1,1):
            m.box((x+s*.349,11.136,.247),(.106,5.561,.187),'iron')
        m.lathe(x,.254,[(y-.73,.091,'gold'),(y-.591,.263,'lead'),
                (y-.429,.293,'copper'),(y+.479,.292,'iron'),
                (y+.593,.331,'gold'),(y+.671,.265,'copper'),
                (y+.761,.177,'lead')],8)
        m.box((x,y+.5*reach,.26),(.057,reach,.061),'lead')
        m.span((x,13.681,.224),(side*2.761,15.047,.118),.061,.071,'iron')
        m.span((x,13.111,.27),(side*7.319,12.443,.138),.216,.291,'wood')
        m.span((x,13.663,.27),(side*7.311,13.149,.141),.081,.144,'copper')
        m.pipe((x,13.631,-.441),(x,13.631,.601),.236,'iron',10)
        m.pipe((x,13.631,.571),(x,13.631,.698),.121,'gold',8)
        m.span((side*6.118,8.448,.914),(side*6.118,11.98,.517),.183,.243,'lead')
        for i in range(7):
            h=8.674+.321*i
            m.box((side*6.116,h,.91-.036*i),(.287,.104,.267),'copper')
        for i in range(12):
            # A tapering leather strap on the lifting pawl.
            a,b=i*tau/12,(i+1)*tau/12
            m.span((x+.277*cos(a),13.619+.277*sin(a),.734),
                   (x+.277*cos(b),13.619+.277*sin(b),.734),.071,.079,'gold')


def bridge(half):
    m=rib(half)
    for side in (-1,1):
        channel(m,side)
    gallery(m)
    balances(m)
    rear(m)
    # Both suspension rods bear on the upper arch.
    for s in (-1,1):
        x=s*2.763
        m.box((x,13.139,.112),(.163,7.741,.16),'iron')
        m.box((x,16.151,.091),(.328,.571,.263),'copper')
        for j in range(3):
            m.box((x,12.363+j*1.541,.119),(.226,.167,.214),'gold')
    return m
