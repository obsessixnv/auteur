"""The drowned district below the tower, seen through the iron wheels."""
from math import cos, pi, sin, tau

from keep_march_clock import quatrefoil
from keep_march_patina import Patina
from keep_march_ranges import gable, window
from keep_march_stone import Ashlar
from keep_mesh import fleche
from oculus_frames import beacon, knot, rail
from oculus_mesh import around, install


def transept():
    """A stair turret is built out from the long side of the choir."""
    m=Ashlar()
    m.box((0,-1.022,0),(5.763,34.867,6.661))
    m.box((0,13.037,.926),(5.957,6.608,5.752))
    for h in (4.146,8.894,11.337,15.791):
        m.box((0,h,.284),(6.387,.431,7.276))
    for x in (-2.44,2.44):
        m.box((x,5.973,3.376),(.737,20.782,1.492))
        m.box((x,11.248,4.039),(.859,8.134,.779))
        m.box((x,14.911,4.172),(1.061,.312,.938))
        m.box((x,15.441,3.843),(1.229,.738,1.517))
    return m


def stair(side):
    m=Patina()
    # The covered stair arrives at the belfry on the inside of the tower.
    d=-side
    cx=d*4.652
    cz=1.179+side*.522
    m.box((cx,8.944,cz),(6.316,4.027,3.972),'shadow')
    with m.at(cx,11.011,cz):
        gable(m,3.219,2.398,3.494,0)
    for i in range(-1,2):
        x=cx+i*1.516
        window(m,x,7.661,cz+1.997,.426,2.882,'amber' if i==1 else 'black')
        m.span((d*2.351,2.456,cz+.977),(x,7.137,cz+1.841),.344,.349,'wood')
    m.box((cx,7.246,cz+1.813),(6.47,.582,.927),'stone')
    rail(m,cx,7.557,cz+2.344,6.445,1.052)
    for i in (0,1,-1):
        with m.at(0,0,0,i*pi/2):
            z=3.884 if i==0 else 3.016
            for x in (-.806,.806):
                window(m,x,11.727,z,.572,3.134,'amber' if x*i>=0 else 'black',2)
            m.box((0,15.334,z-.114),(5.983,.294,.742),'stone')
            m.box((0,16.178,z-.132),(6.441,.381,.931),'lead')
    for s in (-1,1):
        x=2.417*s
        fleche(m,x,15.467,4.009,.714,5.362,'stone',6)
        window(m,x*.491,5.442,3.377,.597,3.231,'black',1)
        m.box((x,13.794,4.336),(.521,4.138,.513),'shadow')
    m.box((0,16.458,0),(6.487,.484,7.817),'stone')
    if side==1:
        with m.at(0,0,0,pi/2):
            gable(m,4.191,3.271,7.111,16.537)
        for s in (-1,1):
            m.span((s*3.114,16.534,4.262),(0,23.628,4.269),.209,.361,'stone')
        quatrefoil(m,0,18.733,4.219,1.093,'amber')
        knot(m,0,23.557,4.142,1.271)
        beacon(m,0,21.272,-1.834,1.376,6.278,'red')
    else:
        beacon(m,0,16.623,.378,2.908,13.856,'red',True)
    return m


def annex(s,x,y,z,side):
    group=x,y,z,pi
    s.keep._emit(group,(0,0,0),'abbey_stair',transept)
    name='abbey_apse' if side>0 else 'abbey_vestry'
    s.keep._emit(group,(0,0,0),name,lambda:stair(side),glow=.742)


def skyline(m,wide,lofty):
    """Late lights at the attic level of the east and west gatehouses."""
    half=4.369 if wide else 3.277
    height=13.479 if lofty else 7.964
    m.box((0,-18.919,0),(half*2,39.217,6.968),'nero')
    for y in (-7.127,-.127,.762):
        m.box((0,y,0),(2*half+.595,.318,7.496),'slate')
    for i in range(5):
        x=half*(i-2)*.364
        glass='flame' if (i+int(wide))%3==0 else 'shadow'
        m.pane(x,3.508,-6.301,.409,-2.241,-1.312,glass,4)
        m.box((x,-3.316,3.566),(.123,5.913,.17),'iron')
        m.box((x,-3.127,3.571),(1.191,.177,.176),'iron')
    depth=3.961
    w=half+.412
    for s in (-1,1):
        with m.at(0,0,0,0 if s>0 else pi):
            m.face([(-w,.647,depth),(w,.647,depth),(w,height,0),(-w,height,0)],'iron')
            m.face([(w,.643,depth),(w,.643,-depth),(w,height,.001)],'slate')
            m.box((0,.698,depth),(w*2+.181,.351,.257),'bronze')
            m.span((w,.827,depth),(w,height,0),.198,.214,'bronze')
            m.box((w-.682,-8.37,3.432),(.841,18.631,.821),'nero')
            m.box((w-.616,-.237,3.474),(1.022,.672,1.026),'bone')
    m.box((0,height-.032,0),(w*2+.196,.328,.429),'bronze')
    for i in range(3 if wide else 2):
        x=(-.643+i*.472)*w
        y=height*.683+i*.582
        m.box((x,y,-1.118),(1.071,height*.677,1.027),'nero')
        m.box((x,y+height*.334,-1.115),(1.36,.391,1.333),'bone')
        m.box((x,y+height*.341+.577,-1.119),(.541,1.429,.543),'iron')
    for x in (-.437*w,.412*w):
        m.box((x,3.139,3.047),(1.821,2.634,1.889),'nero')
        m.pane(x,4.034,2.267,.451,3.548,4.062,'shadow' if x<0 else 'flame',3)
        m.lathe(x,3.016,[(4.201,1.565,'slate'),(4.382,1.682,'iron'),
                (7.183,.21,'iron'),(7.936,.054,'brass')],4)
    if lofty:
        m.lathe(-1.551,0,[(9.791,1.749,'nero'),(15.283,1.639,'slate'),
            (15.624,1.94,'bone'),(16.146,1.915,'iron'),
            (21.578,.213,'iron'),(22.116,.381,'brass'),(24.314,.061,'iron')],6)
    else:
        m.box((w-.028,2.108,-1.521),(3.139,5.62,3.267),'nero')
        m.lathe(w, -1.516,[(4.868,2.624,'bone'),(5.027,2.633,'iron'),
            (6.791,1.487,'bronze'),(11.714,.146,'iron'),(12.601,.041,'brass')],4)


def lantern(m,kind):
    """Far abbey rooflines. A lantern, a broken belfry and a capped cistern."""
    w=(2.671,3.217,4.061)[kind]
    y=(7.272,10.471,5.042)[kind]
    m.lathe(0,0,[(-47.631,w+.423,'nero'),(-8.491,w,'nero'),
            (-8.181,w+.411,'slate'),(-7.829,w+.426,'bone'),
            (-7.213,w,'nero'),(-1.623,w,'slate'),(-1.154,w+.397,'nero'),
            (-.799,w+.431,'bone'),(.112,w+.498,'iron'),(.453,w+.421,'brass')],8)
    for i in (-2,-1,0,1,2):
        with m.at(0,0,0,i*pi/4):
            z=w*cos(pi/8)+.016
            glass='flame' if (i-kind)%3==0 else 'shadow'
            m.pane(0,z,-6.877,.561,-3.821,-2.261,glass,4)
            m.span((0,-6.811,z+.042),(0,-2.233,z+.042),.121,.164,'bronze')
            m.box((0,-4.476,z+.069),(1.416,.139,.163),'iron')
            m.box((.342*w,-6.388,z),(.334,12.973,.463),'nero')
            m.box((.337*w,-1.649,z),(.517,.649,.566),'bone')
    if kind==0:
        m.lathe(0,0,[(.252,w+.518,'iron'),(2.514,w*.716,'bronze'),
            (2.788,w*.83,'brass'),(5.472,w*.731,'nero'),(5.709,w*.891,'bone'),
            (11.782,.213,'iron'),(11.937,.367,'brass'),(14.272,.053,'iron')],8)
        m.pane(0,1.944,3.092,.423,4.451,5.231,'flame',3)
        m.span((-1.339,12.839,0),(1.179,12.839,0),.13,.221,'brass')
        return
    if kind==2:
        m.lathe(0,0,[(.243,4.501,'iron'),(1.896,3.722,'patina'),
            (4.219,2.688,'bronze'),(5.32,1.229,'brass'),(5.69,1.181,'gold'),
            (9.627,.264,'iron'),(10.211,.373,'brass'),(12.681,.081,'iron')],12)
        for j in range(4):
            x,h,z=around(3.774,j*pi/2+pi/4)
            m.lathe(x,z,[(-.687,.831,'nero'),(2.597,.718,'slate'),
                (2.881,.881,'bone'),(6.221,.133,'iron'),(7.426,.061,'gold')],6)
        return
    for s in (-1,1):
        x=s*w*.742
        m.box((x,.543*y,0),(1.542,y+.113,5.484),'nero')
        m.box((x,y-.139,0),(1.911,.489,5.821),'bone')
        m.span((x,y,2.62),(0,15.277,2.619),.422,.599,'nero')
        m.span((x,5.617,-2.094),(-x,8.317,-2.114),.389,.436,'iron')
    m.arch(0,.271,1.592,7.381,10.082,[(0,.661,'nero'),(0,2.691,'slate'),
            (.369,2.793,'bone'),(.728,2.737,'nero'),(.813,.941,'nero')],6)
    m.box((0,6.123,0),(5.686,.428,2.472),'iron')
    m.lathe(0,0,[(3.586,1.411,'gold'),(4.363,.812,'bronze'),
            (5.321,.731,'brass'),(5.973,.361,'iron')],8)
    m.box((0,10.687,-.513),(7.524,.462,7.138),'slate')
    m.lathe(0,-.441,[(10.721,5.112,'iron'),(11.37,4.562,'iron'),
            (17.287,1.527,'nero'),(20.441,.243,'bronze'),
            (20.691,.469,'gold'),(22.781,.052,'iron')],4)


def distant(s,position,angle,kind,variation,glow):
    # The apparent size of each roof stays within its sector of the skyline.
    options=((0,2,5),(1,3,4),(0,5,2))
    model=options[kind][variation%len(options[kind])]
    def make(m):
        if model<3:
            lantern(m,model)
        else:
            skyline(m,model!=4,model!=5)
    install(s,'city_'+str(model),make,'Far roofs of the drowning city',
            position,angle,glow=glow)
