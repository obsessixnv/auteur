"""Bell-yard buildings opposite the side chapels, built over the old watercourse."""
from math import cos,pi,sin,tau
from random import Random

from workshop import art
from keep_mesh import fleche,lancet
from keep_march_patina import Patina
from keep_march_ranges import vault,window,gable
from keep_march_stone import Ashlar
from keep_march_vigils import cloth,halo


def wing(keep,group):
    """Align the yawed building groups to the two edges of the ravine."""
    x,y,z,yaw=group
    side=-1 if x<0 else 1
    house=z>90
    name=('hospice' if house else 'mill')+('_west' if side<0 else '_east')
    # The stable stage anchors also carry the stone and trim above each story.
    # Place the workshops in world space while preserving those transforms.
    def part(label,h,as_stone,draw,glow=0):
        def model():
            m=Ashlar() if as_stone else Patina()
            dst=side*53.44,-2,108.92 if house else 85.
            offset=art.yaw(-yaw,art.sub(dst,(x,y+h,z)))
            with m.at(*offset,-yaw-side*pi*.5):
                draw(m,side,house)
            return m
        keep._emit(group,(0,h,0),'march_'+name+'_'+label,model,glow=glow)
    part('pier',0,True,lower)
    part('work',0,False,bearings,.517)
    part('upper',19.8,True,upper)
    part('lights',19.8,False,frames,.638)
    part('roof',27.2,False,roofs,.421)


def lower(m,side,house):
    top=6.364 if house else 7.981
    # The mouths of the old canals pass through the foundations.
    for j in range(3):
        x=(j-1)*7.976
        apex=(3.91 if house else 5.84) if j==1 else -.891
        vault(m,x,0,7.976,-29.916,apex-5.351,apex,8.81)
        h=top-apex+.041
        m.box((x,top-h*.5,0),(7.973,h,8.81))
        for s in (-1,1):
            m.box((x+3.546*s,.45*(top-25),4.661),
                  (.919,28.191+top,1.396))
    for x in (-11.118,-4.117,4.117,11.118):
        m.box((x,-8.843,4.468),(1.426,23.723,2.266))
        m.box((x,-4.796,4.446),(1.736,.391,2.643))
        m.box((x,1.356,4.693),(1.598,.274,2.052))
    for y in (top-.569,top-.109):
        m.box((0,y,.041),(24.342,.233,9.729))
    # A retaining wall runs into low shadow behind the canal openings.
    m.box((0,-15.521,-8.748),(24.391,41.436,2.641))
    if house:
        with m.at(0,0,-6.983):
            m.box((0,2.017,-.671),(23.944,10.384,2.111))
            m.box((0,5.463,-.117),(24.119,.599,2.913))


def nave_light(m,x,y,z,pane):
    """A barred lower light with a projecting half-open shutter."""
    window(m,x,y,z,.559,2.189,pane,1)
    for sign in (-1,1):
        turn=-sign*(.491+.39*sin(13*x+y+sign))
        with m.at(x+.592*sign,y,z+.215,turn):
            for j in range(3):
                m.box((sign*(.112+j*.177),.777,0),(.173,1.677,.063),'wood')
            for h in (.271,1.315):
                m.box((sign*.306,h,.042),(.567,.071,.036),'iron')
                m.box((0,h,.024),(.084,.119,.087),'copper')


def treadmill(m):
    """An oak hoisting wheel hung on forged gudgeons."""
    m.pipe((0,0,-1.421),(0,0,.837),.189,'copper',10)
    for z in (-.443,.444):
        m.ring(0,0,[(1.976,z-.123,'shadow'),(1.947,z+.12,'wood'),
                (2.116,z+.113,'wood'),(2.169,z+.147,'copper'),
                (2.243,z+.069,'iron'),(2.279,z-.121,'lead')],32)
        m.pipe((0,0,z-.127),(0,0,z+.135),.327,'wood',9,tip=.278)
        for j in range(14):
            a=tau*j/14
            s,c=sin(a),cos(a)
            m.span((s*.128,c*.128,z),(s*2.081,c*2.081,z),.122,.107,'wood')
            m.pipe((s*2.067,c*2.067,z+.114),(s*2.067,c*2.067,z+.165),.04,'copper',5)
    for j in range(40):
        a=tau*j/40
        s,c=sin(a),cos(a)
        m.span((2.113*s,2.113*c,-.421),(2.113*s,2.113*c,.453),.192,.243,'wood')
    for s in (-1,1):
        x=s*2.194
        m.pipe((x,.414,.13),(x,-7.236,.13),.04,'wood',5)
        m.lathe(x,.13,[(-7.431,.14,'iron'),(-6.657,.137,'copper'),
                (-6.618,.224,'lead'),(-6.613,.207,'shadow')],6)


def gallery(m,x,y,z,n):
    """Wood brackets and a walkway with several collapsed boards."""
    with m.at(x,y,z):
        for i in range(-n,n+1):
            u=i*1.042
            m.span((u,-1.851,-.241),(u,.058,1.816),.154,.17,'wood')
            m.box((u,.046,.832),(.179,.266,2.083),'wood')
            if i%7 not in (3,4):
                m.box((u,.673,1.621),(.116,1.17,.142),'wood')
            for j in range(3):
                if i%7==3 and j==2:continue
                dx=u+(j-1)*.349
                m.span((dx,.192,-.124),(dx,.201-.24*(i%7==4)*j,1.961),
                       .317,.062,'wood')
        for s in (-1,1):
            x=s*(n-.91)*.628
            m.box((x,1.264,1.614),((n+.358)*.84,.086,.102),'wood')
        m.box((0,.673,1.616),(2.0*n+.382,.069,.061),'iron')


def bearings(m,side,house):
    top=6.364 if house else 7.981
    for j in range(3):
        x=(j-1)*7.976
        apex=(3.91 if house else 5.84) if j==1 else -.891
        m.arch(x,-13.513,3.158,apex-5.351,apex,
               [(0,3.862,'shadow'),(.121,4.611,'stone'),(.261,4.642,'ivory'),
                (.404,4.707,'moss'),(.577,4.642,'stone'),(.739,4.241,'shadow')],7)
        if j==1:
            for k in range(-2,3):
                window(m,1.211*k,.55,-6.74,.361,2.768,'amber' if k%3 else 'black',0)
            for k in range(17):
                xx=(k-8)*.341
                m.pipe((xx,-4.817,1.588),(xx,apex-.267*abs(xx),1.588),.042,'iron',5)
            for h in (1.184,2.761):
                m.box((0,h,1.579),(6.612,.144,.179),'iron')
            if not house:
                with m.at(0,1.972,4.821):
                    treadmill(m)
                m.box((0,1.962,3.633),(6.607,.384,.52),'wood')
                for s in (-1,1):
                    m.span((s*1.712,1.852,3.643),(s*3.43,-1.113,4.436),.228,.294,'wood')
        else:
            for sign in (-1,1):
                u=x+sign*1.423
                if u*side<0:
                    nave_light(m,u,.861,4.413,'amber' if x<0 else 'black')
                    window(m,u,3.672,4.414,.637,1.717,'black',0)
                else:
                    window(m,u,.147,4.412,.759,4.897,
                           'moon' if sign<0 and house else 'amber' if sign>0 else 'black',2)
                    for i in (-1,0,1):
                        m.pipe((u+i*.452,.08,4.742),(u+i*.452,4.468,4.739),.051,'iron',5)
            if x*side<0:
                gallery(m,x,-.116,4.315,2)
            else:
                for i in range(6):
                    a=x+(i-2.5)*.873
                    m.box((a,-.031,4.741),(.381,.651,.835),'stone')
        for sign in (-1,1):
            u=x+3.425*sign
            m.box((u,1.719,4.763),(1.052,.387,1.687),'stone')
            m.box((u,1.953,4.726),(1.156,.116,1.751),'ivory')
            m.pipe((u-.246,-8.884,5.518),(u-.246,top,5.518),.117,'copper',7)
            for y in (-7.16,-3.84,.382,1.863,4.371,top-.713):
                m.pipe((u-.246,y,5.518),(u-.246,y+.093,5.518),.143,'iron',6)
        for i in range(8):
            m.span((x+(i-3.5)*.863,top-1.144,4.396),
                   (x+(i-3.5)*.863,top-.142,4.951),.234,.261,'shadow')
    for y,d,k in ((top-.421,.531,'stone'),(top-.127,.641,'ivory'),(top+.089,.696,'lead')):
        m.box((0,y,4.581),(24.762,.176,d),k)


def upper(m,side,house):
    top=6.364 if house else 7.981
    h=6.371 if house else 4.941
    m.box((0,top+.5*h-.057,0),(23.927,h+.117,8.362))
    m.box((0,top+.291,0),(24.096,.263,8.629))
    for x in (-11.536,-7.924,-4.226,4.226,7.924,11.536):
        m.box((x,top+.5*h,4.171),(.559,h+.173,.827))
    for s in (-1,1):
        m.box((11.531*s,top+2.172,0),(.967,4.813,8.674))
    if house:
        m.box((0,top+3.217,4.127),(6.041,6.553,2.511))
        # Buttresses underneath the projecting infirmary.
        for x in (-2.586,0,2.586):
            m.span((x,top-2.269,4.287),(x,top+.136,5.17),.573,.653)
    else:
        for i in range(3):
            x=(i-1)*8.321
            w=3.951
            for z in (-4.181,4.181):
                m.face([(x-w,top+h,z),(x+w,top+h,z),(x,top+h+6.716,z)][::1 if z>0 else -1])
    for s in (-1,1):
        x=9.418*s
        m.box((x,top+5.681,-.67),(1.641,11.575,2.143))
        for y in (top+7.13,top+10.41,top+11.344):
            m.box((x,y,-.671),(1.929,.267,2.456))


def frames(m,side,house):
    top=6.364 if house else 7.981
    h=6.371 if house else 4.941
    rng=Random((5114 if house else 2413)+side)
    for j in range(-5,6):
        x=j*1.866
        z=5.388 if house and abs(j)<2 else 4.189
        pane=rng.choice(('black','amber','black','moon','amber' if house else 'red'))
        if j and j%2 and house:
            nave_light(m,x,top+.892,z,pane)
            window(m,x,top+3.593,z,.382,1.734,'black' if j>0 else 'amber',0)
        else:
            window(m,x,top+.843,z,.611,h-1.423,pane,1)
        if abs(j)==2:
            m.box((x,top+.866,z+.118),(.78,.117,.436),'lead')
    for s in (-1,1):
        with m.at(0,0,0,s*pi*.5):
            for j in range(-1,2):
                window(m,j*2.476,top+.876,12.027,.61,h-1.833,'amber' if j==0 else 'black',1)
        for i in range(5):
            x=(i+.5)*2.275*s
            m.span((x,top+h-.927,4.137),(x,top+h,4.921),.197,.242,'wood')
    if house:
        gallery(m,0,top+.098,5.214,3)
        for i in range(5):
            x=(i-2)*1.341
            m.box((x,top+h-.118,5.427),(.283,.476,.569),'shadow')
    else:
        for i in range(3):
            x=(i-1)*8.321
            if i==1 and side<0:
                window(m,x,top+h+.162,4.198,.927,4.251,'black',2)
            else:
                window(m,x,top+h+.171,4.192,.927,4.051,'amber' if i==1 else 'black')
            for s in (-1,1):
                m.span((x+s*4.128,top+h-.184,4.249),(x,top+h+6.761,4.249),.273,.347,'stone')
                for j in range(5):
                    a=(j+.484)/5
                    m.box((x+s*4.119*(1-a),top+h+6.811*a,4.368),(.598,.241,.518),'stone')
            fleche(m,x,top+h+6.433,4.232,.482,2.682,'stone',7)
    for y in (top+.116,top+h-.228,top+h):
        m.box((0,y,4.319),(24.162,.172,.536),'stone')
    # Piers of the covered line where wet winding cloths were once hung.
    if not house and side>0:
        for s in (-1,1):
            m.span((1.56*s,top+.641,4.293),(1.56*s,top+.743,6.82),.163,.181,'wood')
            m.span((1.56*s,top-.381,4.287),(1.56*s,top+.654,6.138),.17,.171,'wood')
        m.pipe((-1.825,top+.633,6.635),(1.825,top+.728,6.635),.065,'iron',7)
        def panel(u,t):
            return ((u-.5)*2.761+.154*t*t,top+.594-2.136*t+.199*t*sin(u*7.614),
                    6.634+.147*sin(u*24.613)+.722*t*t)
        cloth(m,panel,16,12)


def roofs(m,side,house):
    top=6.364 if house else 7.981
    h=6.371 if house else 4.941
    y=top+h
    if house:
        gable(m,12.276,4.832,7.174,y)
        with m.at(0,y,3.577,-pi/2):
            gable(m,2.126,3.374,5.541,0)
            with m.at(0,0,0,pi/2):
                window(m,0,.366,2.129,.91,3.748,'amber',2)
        for s in (-1,1):
            for j in range(3):
                x=(4.774+2.618*j)*s
                with m.at(x,y+.098,3.586,-pi/2):
                    gable(m,1.404,1.061,2.761,0)
                    with m.at(0,0,0,pi/2):
                        window(m,0,.187,1.409,.406,1.456,'black' if j%2 else 'amber',1)
    else:
        for i in range(3):
            x=(i-1)*8.321
            with m.at(x,y,0,-pi/2):
                if i==1 and side<0:
                    # Only the rafters of the central roof remain.
                    for j in range(8):
                        u=4.107-j*1.129
                        for s in (-1,1):
                            v=.91 if j==2 and s>0 else -.616 if j==4 else 0
                            m.span((u,-.191,3.983*s),(u,6.712-2*abs(v),v),.209,.21,'wood')
                            if j%2:
                                m.span((u,.318,3.014*s),(u,2.998,.084),.116,.123,'wood')
                    for j in range(9):
                        a=j/8
                        m.span((-4.217,6.549*a,-3.899*(1-a)),(-1.718+sin(j),6.549*a,-3.899*(1-a)),
                               .249,.116,'lead' if j%3 else 'wood')
                else:
                    gable(m,4.379,4.186,6.844,-.074)
    for s in (-1,1):
        x=9.418*s
        for j in range(3):
            z=-1.263+j*.623
            lo=top+11.312
            mid=top+12.676+j*.497
            m.lathe(x,z,[(lo,.241,'stone'),(mid,.233,'copper'),
                    (mid+.124,.293,'moss'),(mid+.171,.286,'lead'),(mid+.211,.191,'black')],7)
