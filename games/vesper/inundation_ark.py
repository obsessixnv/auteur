"""The last barges bearing votives along the still-flooded processional route."""
from math import cos, pi, sin, tau

from inundation_copper import Carver
from inundation_swell import LEVEL


def hull(m):
    """Shallow draught with rising sheer at both ends and a run of copper strakes."""
    rows=[(-5.76,.046,1.128),(-5.119,.533,.637),(-3.944,1.246,.204),
          (-2.35,1.579,.051),(0,1.678,0),(2.34,1.549,.063),
          (3.917,1.22,.209),(5.192,.499,.679),(5.941,.031,1.174)]
    profile=((-1.096,.158,'black'),(-.614,.614,'black'),(.131,.826,'oak'),
             (.433,.943,'boards'),(.479,.957,'copper'),(.653,.987,'oak'),
             (.709,1,'gold'),(.927,1.019,'oak'),(.999,1.046,'copper'),
             (1.052,1.032,'gold'),(1.047,.968,'oak'),(.761,.929,'black'))
    for side in (-1,1):
        previous=None
        for x,w,lift in rows:
            pts=[(x,h+lift*(.41+.56*h),side*w*k) for h,k,_ in profile]
            if previous:
                for j,(_,_,mat) in enumerate(profile[1:]):
                    m.face([previous[j],pts[j],pts[j+1],previous[j+1]][::side],mat)
                m.face([previous[-1],pts[-1],(x,pts[-1][1],0),
                        (previous[-1][0],previous[-1][1],0)][::side],'boards')
            previous=pts
            m.span(pts[2],pts[8],.094,.109,'black')
        for s in (-1,1):
            x=s*5.767
            m.span((x*.951,.273,side*.125),(x,2.139,side*.124),.113,.161,'gold')
    for s in (-1,1):
        x=s*5.791
        m.lathe(x,0,[(.323,.104,'oak'),(1.411,.207,'black'),
                (2.246,.223,'gold'),(2.519,.094,'copper'),(2.634,.032,'gold')],6)
        for k in range(3):
            m.span((x,1.926,.002),(x+s*(.729-.164*k),2.404+.312*k,.002),.079,.138,
                   'gold' if k%2 else 'copper')
    for i in range(-4,5):
        h=.794+.236*(i/4)**4
        width=2.884-.807*(i/4)**4
        m.box((.842*i,h,0),(.815,.096,width),'boards')
    for s in (-1,1):
        m.box((0,.776,s*1.249),(5.279,.148,.181),'oak')
        for i in range(-3,4):
            x=i*.861
            m.span((x,.882,s*1.23),(x,1.169,s*1.611),.087,.122,'copper')
        m.box((0,1.212,s*1.612),(5.749,.113,.132),'oak')
        m.box((0,1.294,s*1.611),(5.801,.058,.157),'gold')


def canopy(m):
    """Two canvas halves stitched over shaped ribs. A silk fringe in their lee."""
    for side in (-1,1):
        for x in (-2.324,2.324):
            m.lathe(x,side*1.103,[(.73,.131,'oak'),(1.217,.127,'gold'),
                    (1.318,.074,'copper'),(3.128,.074,'oak'),(3.227,.133,'gold'),
                    (3.479,.168,'oak'),(3.616,.086,'gold')],6)
            m.span((x,2.66,side*1.102),(x*.728,3.349,side*1.106),.087,.109,'gold')
            m.span((x,2.771,side*1.09),(x,3.301,side*.611),.085,.087,'copper')
        m.box((0,3.351,side*1.111),(5.481,.166,.193),'oak')
        m.box((0,3.468,side*1.133),(5.493,.071,.172),'gold')
        def press(u,v):
            x=5.694*(u-.5)
            y=4.905-1.621*v+.226*v*v+.334*(2*u-1)**2+.057*cos(tau*8*u)
            return x,y,side*1.552*v
        for i in range(16):
            u,v=i/16,(i+1)/16
            for j in range(4):
                t,w=j/4,(j+1)/4
                quad=[press(u,t),press(u,w),press(v,w),press(v,t)][::side]
                uv=[(i%4*.25,t),(i%4*.25,w),((i%4+1)*.25,w),((i%4+1)*.25,t)][::side]
                m.face(quad,'silk',uvs=uv)
                m.face(quad[::-1],'boards')
            a,b=press(u,1),press(v,1)
            c,d=((x,h-.234+.087*cos(i),z) for x,h,z in (a,b))
            m.face([c,d,b,a][::side],'crimson')
            m.span(a,b,.072,.077,'gold')
            if i%2==0:
                x,h,z=c
                m.lathe(x,z,[(h-.237,.02,'gold'),(h-.076,.065,'copper'),
                        (h+.031,.026,'gold')],5)
        for i in (0,4,8,12,16):
            for j in range(4):
                a,b=press(i/16,j*.25),press(i/16,(j+1)*.25)
                m.span(a,b,.058,.072,'copper')
        x=side*2.347
        m.lathe(x,0,[(4.68,.083,'iron'),(5.233,.166,'gold'),
                (5.412,.123,'copper'),(6.191,.019,'gold')],6)
        m.box((x,3.36,0),(.19,.132,2.686),'oak')
        m.box((x,4.157,0),(.096,1.577,.093),'copper')


def candle(m,x,y,z,h):
    m.lathe(x,z,[(y,.056,'ivory'),(y+h,.054,'ivory'),(y+h+.029,.023,'gold'),
            (y+h+.139,.009,'ember')],5)


def boat(mantled):
    m=Carver()
    m.offset=(0,-1.934,0)
    hull(m)
    if mantled:
        canopy(m)
        # A narrow reliquary and two brass handles on each side.
        m.box((0,1.041,0),(3.778,.452,1.863),'oak')
        m.box((0,1.329,0),(3.974,.169,2.017),'gold')
        m.box((0,1.617,0),(3.398,.526,1.092),'crimson')
        m.box((0,1.951,0),(3.481,.185,1.172),'copper')
        m.box((0,2.087,0),(3.202,.119,.989),'gold')
        m.lathe(0,0,[(2.064,.307,'gold'),(2.264,.133,'iron'),(2.517,.255,'moon'),
                (2.671,.176,'gold'),(2.791,.028,'copper')],8)
        for x in (-1.418,1.418):
            for s in (-1,1):
                m.ring(x,1.663,[(.083,s*.551,'gold'),(.086,s*.657,'gold'),
                       (.141,s*.684,'gold'),(.158,s*.549,'copper')],10)
        for s in (-1,1):
            for i in range(-7,8):
                candle(m,i*.257,1.382,s*.824,.204+.113*sin(i*1.581+s))
    else:
        for i in range(-3,4):
            x=.733*i
            m.box((x,.981,0),(.352,.186,2.873),'oak')
            m.box((x,1.113,0),(.384,.132,1.741),'stone')
            m.box((x,1.233,0),(.306,.133,1.626),'moss')
            m.box((x,1.327,0),(.182,.054,1.117),'gold')
        for x in (-1.821,.96):
            for k in (-1,0,1):
                candle(m,x,.878,.167*k,.237+k*.075)
        m.span((-3.68,1.296,.431),(3.616,1.352,-.29),.174,.178,'oak')
        m.span((-4.492,1.479,-.453),(2.77,1.409,.983),.135,.121,'copper')
    for s in (-1,1):
        m.lathe(s*3.411,0,[(.863,.314,'oak'),(1.013,.216,'gold'),(1.701,.099,'iron'),
                (1.813,.338,'copper'),(2.19,.224,'ember'),(2.239,.358,'gold'),
                (2.461,.062,'copper')],6)
        for x in (-.211,.211):
            m.box((s*3.411+x,2.011,.123),(.046,.481,.062),'iron')
        for k in range(2):
            x=s*(2.271+.594*k)
            m.span((x-.394*s,1.127,-.838),(x+.359*s,.111,-3.277),.076,.079,'oak')
            m.span((x+.297*s,.234,-2.974),(x+.47*s,-.067,-3.781),.257,.082,'boards')
    return m


def tethers(mantled):
    """Both ends are made fast to the next two mooring rings."""
    m=Carver()
    for s in (-1,1):
        def p(t):
            return s*(4.318+t*2.93),1.031-.421*t-1.137*t*(1-t),.863+t*4.273
        for i in range(7):
            m.span(p(i/7),p((i+1)/7),.052,.058,'cord')
    return m


def fleet(s,place):
    for side in (-1,1):
        x=19*side
        z=44.627
        tall=side<0
        place(s,'ark' if tall else 'skiff',lambda:boat(tall),x,LEVEL+1.934,z,
              glow=1.727,light=(1,.483,.14,66300,8.981))
        place(s,'hawser',lambda:tethers(tall),x,LEVEL,z)
