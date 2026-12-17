"""Stepped palace roofs, guardhouses, old retaining walls and the outer barbican."""
from math import cos,pi,sin,sqrt,tau
from random import Random

from workshop import art
from keep_mesh import fleche,lancet
from keep_march_patina import Patina
from keep_march_ranges import vault,window,gable
from keep_march_stone import Ashlar
from keep_march_vigils import halo,cloth


def parapet(m,w,y,z,broken=False):
    """Individual coping blocks and a damaged run of merlons."""
    n=round(w/1.316)
    step=w/n
    m.box((0,y,z),(w,.327,.696),'shadow')
    m.box((0,y+.213,z),(w+.072,.103,.773),'ivory')
    for i in range(n):
        x=(i+.5-n*.5)*step
        if broken and i%5 in (2,3):
            m.box((x,y+.311,z),(.676,.33,.514),'moss')
            continue
        m.box((x,y+.677,z),(.813,.938,.597),'stone')
        m.box((x,y+1.189,z),(.896,.149,.654),'moss')
        m.box((x,y+1.263,z),(.953,.118,.673),'stone')
        m.box((x,y+.741,z+.298),(.092,.501,.061),'black')


def base(m):
    m.box((0,-7.176,0),(9.312,53.843,8.474))
    for j in range(4):
        with m.at(0,0,0,pi*j/2):
            z=4.337 if j%2==0 else 4.742
            for sign in (-1,1):
                m.box((sign*3.976,3.575,z),(.771,31.733,.936))
            for y in (8.711,17.893):
                m.box((0,y,z),(8.798,.318,.476))
    m.box((0,19.388,0),(10.193,.868,9.532))
    # Contiguous foundations. Where the ground drops away these carry a narrow
    # gallery tying the otherwise separate palaces together.
    m.box((0,-13.968,-4.311),(18.316,35.791,3.294))
    m.box((0,3.956,-4.323),(18.516,.532,3.693))


def walls(m):
    for j in range(4):
        with m.at(0,0,0,pi*j/2):
            z=4.244 if j%2==0 else 4.662
            for i in (-1,0,1):
                window(m,2.407*i,10.631,z,.646,5.627,'black' if i%2 else 'red',1)
                window(m,2.407*i,5.264,z,.447,2.481,'amber' if i==1 else 'black',0)
            for i in range(8):
                x=(i-3.5)*1.096
                m.span((x,18.271,z-.083),(x,19.286,z+.514),.294,.317,'shadow')
            for sign in (-1,1):
                x=sign*3.936
                m.box((x,9.566,z+.161),(1.338,.43,1.228),'stone')
            m.box((0,17.864,z+.169),(8.794,.127,.483),'lead')
            m.box((0,18.034,z+.169),(8.794,.226,.503),'stone')
    parapet(m,17.849,4.031,-5.994,True)


def annex(m):
    m.box((0,3.681,0),(8.482,7.441,7.561))
    m.box((0,7.038,0),(9.251,.784,8.479))
    for j in range(4):
        with m.at(0,0,0,pi*j/2):
            for x in (-3.937,3.937):
                m.box((x,3.527,3.676),(.676,7.376,1.453))


def bays(m,offset):
    rng=Random(586+offset)
    for j in range(4):
        with m.at(0,0,0,pi*j/2):
            z=3.784 if j%2==0 else 4.246
            for i in range(-2,3):
                x=i*1.415
                window(m,x,1.191,z,.514,4.328,rng.choice(('amber','black','black','red')),0)
            for y in (.63,6.12):
                m.box((0,y,z+.168),(7.837,.137,.529),'stone')
            for x in (-2.694,0,2.694):
                m.box((x,6.544,z+.263),(.567,.447,.64),'shadow')


def dome(m):
    m.lathe(0,0,[(-.126,4.621,'shadow'),(.681,4.48,'stone'),
            (1.069,4.857,'lead'),(3.683,3.876,'copper'),(4.516,3.351,'copper'),
            (5.358,2.504,'slate'),(5.916,1.473,'copper'),(6.521,1.611,'gold'),
            (6.733,1.346,'stone'),(8.691,1.144,'shadow'),(8.892,1.344,'ivory')],12)
    for i in range(12):
        with m.at(0,0,0,tau*(i+.5)/12):
            m.span((0,1.141,4.88),(0,3.717,3.918),.102,.139,'lead')
            m.span((0,3.717,3.918),(0,5.986,1.623),.103,.137,'lead')
        if i%2==0:
            with m.at(0,0,0,tau*i/12):
                m.box((0,7.731,1.246),(.281,2.176,.287),'stone')
    fleche(m,0,8.879,0,1.693,6.152,'copper',8)


def attic(m,kind):
    if kind==0:
        gable(m,5.066,4.821,9.762,0)
        for side in (-1,1):
            with m.at(0,0,0,side*pi/2):
                window(m,0,.643,5.072,.869,4.714,'amber' if side>0 else 'black',1)
                for s in (-1,1):
                    m.span((s*4.841,-.156,5.117),(0,9.881,5.117),.166,.216,'stone')
                fleche(m,0,9.629,5.184,.553,3.732,'lead',6)
        for j in (-1,0,1):
            with m.at(j*3.481,.274,3.373,-pi/2):
                gable(m,1.461,1.024,2.971,0)
                with m.at(0,0,0,pi/2):
                    window(m,0,.047,1.464,.417,1.781,'red' if j==0 else 'black',0)
    elif kind==1:
        for i in range(4):
            with m.at(0,0,0,pi*i/2):
                parapet(m,8.862,0,3.819 if i%2==0 else 4.34,i%2==1)
                m.lathe(4.093,3.823,[(-1.861,.147,'shadow'),(-.147,.978,'stone'),
                    (2.483,.826,'stone'),(2.694,.937,'ivory')],6)
                if i!=1:
                    fleche(m,4.093,2.637,3.823,1.132,7.674,'slate',6)
        m.box((0,1.251,0),(4.492,2.638,4.249),'stone')
        gable(m,2.687,2.381,4.027,2.443)
    elif kind==2:
        dome(m)
        for x in (-4.051,4.051):
            for z in (-3.831,3.831):
                fleche(m,x,-.247,z,.973,5.984,'stone',7)
    else:
        # Copper lantern above a steep tower with a slender weather vane.
        m.lathe(0,0,[(-.08,4.801,'stone'),(.514,5.061,'lead'),(2.711,3.524,'slate'),
            (7.994,1.694,'slate'),(8.043,1.862,'copper'),(10.633,1.473,'shadow'),
            (10.843,1.552,'gold')])
        for i in range(8):
            with m.at(0,0,0,tau*i/8):
                window(m,0,8.294,1.619,.317,1.974,'amber' if i%2 else 'black',0)
                m.span((0,.471,4.671),(0,7.931,1.588),.114,.119,'lead')
        fleche(m,0,10.804,0,2.076,10.684,'slate',8)
        m.pipe((0,19.411,0),(3.134,19.811,0),.073,'iron',6)
        m.face([(0,17.493,0),(2.941,19.717,0),(.05,19.473,0)],'cloth')


def palace(keep,group,floors):
    x,y,z,yaw=group
    # Offset the inner palaces so the eclipse remains visible over the gable.
    offset=18.41 if abs(x)<15 else 9.18 if -48<x<-41 or -60<x<-58 else 0
    position='_rise' if offset>10 else '_rampart' if offset else ''
    def part(label,h,as_stone,draw,*args,spin=0,glow=0):
        def model():
            m=Ashlar() if as_stone else Patina()
            with m.at(0,0,0,-spin):
                with m.at(offset,0,0):
                    draw(m,*args)
            return m
        keep._emit(group,(0,h,0),'march_'+label+position,model,spin,glow)
    part('manor',0,True,base)
    part('manor_lights',0,False,walls,glow=.46)
    h=19.8
    for i in range(floors):
        part('annex',h,True,annex)
        part('annex_'+str(i),h,False,bays,i,spin=i*pi/4,glow=.46)
        h+=7.4
    if z==-6:kind=3 if x<0 else 1
    else:kind=(floors+round(abs(z))//4)%4
    part('lantern'+str(kind),h,False,attic,kind,glow=.454)


def thalweg(index):
    """The deeply terraced mass below the south rail, falling to a lower city."""
    m=Ashlar()
    h=(16.722,12.611,17.376,10.11)[index]
    m.box((0,(h-33)/2,0),(14.128,33+h,9.736))
    for x in (-6.488,-2.131,2.131,6.488):
        m.box((x,-8.93,4.781),(.873,46.552,1.217))
    for y in (-7.672,1.26,h-1.771,h-.116):
        m.box((0,y,0),(14.36,.282,10.141))
    # A second receding tier descending toward the edge of the city.
    m.box((0,-11.27,-8.91),(14.317,33.781,9.371))
    for i in range(3):
        m.box(((i-1)*4.283,-3.216,-13.829),(.75,16.676,1.617))
    if index<3:
        for j in (-1,1):
            m.box((j*4.731,h+1.576,-1.471),(1.074,8.811,1.036))
    return m


def rafters(index):
    m=Patina()
    h=(16.722,12.611,17.376,10.11)[index]
    for sign in (-1,1):
        with m.at(0,0,0,0 if sign>0 else pi):
            z=4.881 if sign>0 else 4.873
            for i in range(6):
                x=(i-2.5)*2.141
                pane='black' if i%3==index%3 else 'amber' if (i+index)%2 else 'red'
                window(m,x,h-5.071,z,.479,2.952,pane,0)
                window(m,x,h-9.161,z,.367,2.512,'black',0)
            for y in (h-.31,h-5.67,h-9.726):
                m.box((0,y,z+.116),(14.424,.247,.473),'shadow')
            parapet(m,13.921,h,z-.021,sign<0)
    if index<3:
        gable(m,7.36,5.431,5.883 if index else 8.171,.01+h)
        for i in range(4):
            with m.at((i-1.5)*3.117,h+.611,4.281,-pi/2):
                gable(m,1.328,.931,2.31,0)
                with m.at(0,0,0,pi/2):
                    window(m,0,.063,1.333,.426,1.376,'amber' if i==index else 'black',0)
        for x in (-4.731,4.731):
            m.box((x,h+7.771,-1.471),(1.076,6.191,1.094),'stone')
            m.box((x,h+10.997,-1.471),(1.346,.361,1.36),'moss')
    else:
        m.lathe(0,0,[(h,4.443,'stone'),(h+3.42,4.492,'stone'),(h+3.62,4.809,'ivory'),
                (h+5.33,4.653,'stone')])
        with m.at(0,h+5.291,0):dome(m)
    with m.at(0,0,-8.936):
        gable(m,7.231,5.087,6.991,5.43)
    if index==0:
        # The two squint windows overlook the bridge. The lower roof runs
        # along the face of its own building, one tier below and behind it.
        for s in (-1,1):
            with m.at(7.067*s,0,0,s*pi/2):
                for i in (-1,0,1):
                    window(m,i*1.396,h-6.377,.003,.538,4.141,
                           'amber' if i==s else 'black',2)
                    window(m,i*1.396,h-11.932,.002,.421,3.546,
                           'moon' if i==-s else 'black',0)
                for x in (-3.81,3.81):
                    m.pipe((x,h-17.8,.294),(x,h,.294),.157,'copper',6)
                    for i in range(6):
                        y=h-.61-i*2.983
                        m.box((x,y,.218),(.477,.139,.534),'lead')
                for i in range(7):
                    x=(i-3)*1.163
                    m.span((x,h-1.947,.035),(x,h-.305,.468),.278,.218,'shadow')
                    m.box((x,h-.532,.399),(.421,.261,.481),'ivory')
                for y in (h-.029,h-7.071,h-12.874):
                    m.box((0,y,.173),(9.773,.186,.521),'ivory')
                    m.box((0,y-.139,.141),(9.771,.114,.472),'stone')
                for x in (-2.176,2.176):
                    window(m,x,h+1.231,.319,.347,1.968,'black',0)
    return m


def city_gate(keep,group):
    x,y,z,yaw=group
    def part(label,h,as_stone,draw,glow=0):
        def model():
            m=Ashlar() if as_stone else Patina()
            dst=art.yaw(-yaw,(-x,-5-y-h,187-z))
            with m.at(*dst,pi-yaw):
                draw(m)
            return m
        keep._emit(group,(0,h,0),'march_rear_'+label,model,glow=glow)
    part('mass',0,True,barbican)
    part('screen',0,False,back_gate,.511)
    part('roof',19.8,False,ward_roof,.371)


def barbican(m):
    vault(m,0,0,11.488,-25.436,3.146,9.989,8.613)
    m.box((0,11.019,0),(12.47,2.22,8.611))
    for s in (-1,1):
        x=s*7.128
        m.lathe(x,1.629,[(-29.817,3.71,''),(-.132,3.189,''),
                (2.337,2.889,''),(15.27,2.873,''),(16.287,3.229,'')],8)
        m.box((20.171*s,-11.13,-1.673),(25.211,35.537,5.073))
        for i in range(6):
            m.box(((9.883+i*4.126)*s,-4.193,.866),(1.177,22.352,1.597))
    m.box((0,-2.331,4.062),(14.26,3.911,11.716))


def back_gate(m):
    m.arch(0,-7.627,4.914,3.146,9.989,
        [(0,3.981,'shadow'),(.183,4.542,'ivory'),(.442,4.709,'stone'),
         (.611,4.431,'moss')],8)
    m.pane(0,2.19,-.975,4.973,3.146,10.041,'black',8)
    # The timber doors are fitted to the arch. Their iron straps end in
    # split, tapered hinges. A little wicket still opens behind the chain.
    half=4.903
    rise=6.811
    centre=(rise*rise-half*half)/(2*half)
    def roof(x):
        return 3.147+sqrt(max(0,(centre+half)**2-(centre+abs(x))**2))
    for j in range(28):
        x=(j-13.5)*.349
        left,right=x-.167,x+.167
        h0,h1=roof(left),roof(right)
        z=2.444+.021*sin(j*12.459)
        end=(right,h1,z)
        start=(left,h0,z)
        m.face([(left,-.519,z),(right,-.519,z),end,start],'wood',uvs=[(1,1),(1,0),(0,0),(0,1)])
        for a,b in (((left,-.519,z),start),(start,end),(end,(right,-.519,z))):
            m.face([a,b,(*b[:2],2.273),(*a[:2],2.273)],'black')
    for s in (-1,1):
        m.span((s*.106,.047,2.489),(s*.106,9.725,2.491),.081,.115,'lead')
        for h,w in ((.837,4.647),(3.042,4.644),(4.857,4.056),(6.824,2.851)):
            mat='iron' if h<5 else 'copper'
            m.box((s*(.232+w*.5),h,2.538),(w,.158,.104),mat)
            m.box((s*(.232+w*.5),h+.053,2.596),(w,.034,.028),'lead')
            x=(w+.123)*s
            m.pipe((x,h-.281,2.564),(x,h+.281,2.564),.098,'copper',6)
            for sign in (-1,1):
                m.pipe((s*(w*.631),h,2.537),(s*.498,h+.456*sign,2.538),.067,mat,6,tip=.038)
                halo(m,s*.598,h+.456*sign,2.584,.104,'copper',7)
            for i in range(5):
                m.disk(s*(.313+i*w*.236),h,2.603,.063,'gold',6)
    m.arch(-1.36,-.186,.782,1.879,2.731,[(0,2.509,'black'),(.131,2.605,'copper'),
       (.179,2.536,'lead'),(.211,2.503,'black')],6)
    m.box((-1.37,1.64,2.542),(.733,.418,.083),'black')
    for j in range(5):
        m.box((-1.37+(j-2)*.133,1.639,2.601),(.037,.456,.063),'lead')
    for s in (-1,1):
        x=.867*s
        m.disk(x,3.892,2.529,.412,'lead',12)
        m.disk(x,3.893,2.573,.332,'black',12)
        m.pipe((x,3.961,2.575),(x,3.961,2.887),.106,'gold',8)
        halo(m,x,3.672,2.852,.329,'copper')
        for j in range(7):
            a=s*(.084+j*.127)
            with m.at(a,3.499+.202*a*a,2.843):
                halo(m,0,0,0,.146,'iron' if j%2 else 'lead',7)
    m.arch(0,-.631,4.868,3.09,9.889,[(0,2.434,'iron'),(.06,2.54,'lead'),
        (.137,2.456,'black')],10)
    for s in (-1,1):
        x=s*7.128
        for j in range(8):
            with m.at(x,0,1.629,tau*j/8):
                window(m,0,4.198,2.69,.559,4.629,'black' if j%3 else 'red',1)
                window(m,0,10.331,2.689,.377,2.938,'amber',0)
                m.box((0,14.654,2.711),(.582,1.033,.879),'shadow')
        for y in (1.963,9.728,15.636):
            m.lathe(x,1.629,[(y,2.863,'shadow'),(y+.186,3.307,'ivory'),
                (y+.371,3.299,'stone')],caps=False)
        with m.at(20.171*s,0,1.129):
            parapet(m,25.81,6.38,0,True)
            for j in range(9):
                window(m,(j-4)*2.363,1.723,-.249,.476,2.451,'black' if j%2 else 'amber',0)


def ward_roof(m):
    gable(m,6.621,4.932,7.184,12.116)
    for s in (-1,1):
        fleche(m,7.128*s,16.217,1.629,3.812,11.582 if s>0 else 16.117)
        with m.at(20.183*s,6.388,-1.851):
            gable(m,12.773,3.184,4.699,0)
