"""Old mooring rings, flood walls and the wet balustrade on the processional walk."""
from math import ceil, pi, tau
from random import Random

from keep_mesh import radial
from inundation_growth import iris, sill, weeds
from inundation_copper import Carver


def hawser(m,x,y,run,level,sag):
    """A rusted cable passes through the stone fenders below cap height."""
    def point(t):
        u=x+run*t
        return u,level(u)+y-4*t*(1-t)*sag,-.173
    prev=None
    for j in range(7):
        a,b,c=point(j/6)
        ring=[(a,b+v,c+w) for v,w in ((.035,0),(0,.038),(-.035,0),(0,-.038))]
        if prev:
            for i in range(4):
                m.face([prev[i-1],prev[i],ring[i],ring[i-1]],'iron' if i%2 else 'lead')
        prev=ring


def fender(m,rng,x,h,rail):
    """The cut stone posts are fitted with bronze collars below the high wharf."""
    m.lathe(x,-.25,[(h-.126,.446,'moss'),(h+.242,.456,'stone'),
            (h+.301,.424,'shadow'),(h+.412,.358,'ivory'),(h+.901,.313,'moss'),
            (h+.969,.376,'stone'),(h+1.069,.363,'shadow')],6,caps=False)
    if rail:
        m.lathe(x,-.25,[(h+1.029,.365,'ivory'),(h+1.169,.259,'stone'),
                (h+1.306,.137,'moss'),(h+1.49,.018,'gold')],6)
    else:
        m.lathe(x,-.25,[(h+1.061,.193,'iron'),(h+1.177,.194,'lead'),
                (h+1.247,.292,'iron'),(h+1.302,.277,'gold')],6)
        m.ring(x,h+.68,[(.095,.019,'iron'),(.095,.167,'lead'),
               (.153,.181,'iron'),(.164,.024,'lead')],8)
        if rng.random()<.533:
            m.box((x,h+.659,.053),(.263,.373,.049),'rust')


def shore(m,length,grade,rail):
    """The stone shoe descends well below the water on the two long ramps."""
    rng=Random(513+length+round(grade)*3)
    count=max(1,round(length/3.718))
    run=(length-.647)/count
    x0=-length*.5
    def level(x):
        return x*grade/length
    def block(a,b,w,d,y,h,bevel,mat):
        m.span((a,level(a)+y,w),(b,level(b)+y,w),d,h,mat)
        if bevel:
            m.span((a,level(a)+y+h*.5,w+.015),(b,level(b)+y+h*.5,w+.015),
                   d+.037,.057,'stone')
    stones=count*3
    for i in range(stones):
        a=x0+length*i/stones
        b=x0+length*(i+1)/stones
        y=rng.uniform(.058,.093)
        block(a,b,-.263,.746,-2.14,4.217,0,'shadow')
        block(a+.006,b-.014,-.259,.857,y,.31,1,rng.choice(('moss','shadow','stone')))
        if rng.random()<(.21 if rail else .291):
            sill(m,rng,(a+b)*.5,level((a+b)*.5)+y+.178,.184)
    for i in range(count+1):
        x=x0+.3235+i*run
        h=level(x)
        fender(m,rng,x,h,rail)
        if i==count:
            continue
        if rail:
            for t in range(1,5):
                u=x+run*t/5
                v=level(u)
                if i not in (0,count-1) and rng.random()<.199:
                    # On the collapsed baluster, a jagged break replaces the cap.
                    m.lathe(u,-.241,[(v+.19,.18,'shadow'),(v+.363,.161,'stone'),
                            (v+.493,.101,'moss')],5)
                    continue
                m.lathe(u,-.241,[(v+.19,.18,'shadow'),(v+.363,.161,'stone'),
                        (v+.68,.084,'moss'),(v+.854,.169,'stone')],5,caps=False)
            block(x,x+run,-.261,.348,.884,.164,1,'shadow')
        else:
            hawser(m,x,.883,run,level,rng.uniform(.126,.361))
        if rng.random()<(.34 if rail else .667):
            u=x+rng.uniform(.23,.77)*run
            for j in range(rng.randint(1,3)):
                ax=u+rng.uniform(-.347,.391)
                iris(m,rng,ax,level(ax)+.238,-.117,rng.uniform(.384,.928))
        if not rail and rng.random()<.276:
            u=x+rng.uniform(.26,.69)*run
            weeds(m,rng,u,.066,-1.056)
    return m


def beacon():
    """Cap a bollard with a lantern above the high water mark."""
    m=Carver()
    m.lathe(0,0,[(-.866,.174,'shadow'),(-.671,.118,'iron'),(-.448,.278,'gold'),
            (-.326,.31,'lead'),(-.25,.25,'iron'),(.174,.236,'ember'),
            (.231,.363,'gold'),(.277,.377,'iron'),(.579,.123,'lead'),
            (.673,.058,'gold'),(.918,.011,'iron')],6)
    for k in range(6):
        a=tau*(k+.5)/6
        m.span(radial(0,0,-.335,.267,a),radial(0,0,.224,.269,a),.043,.051,'iron')
    return m


def edges():
    """The quay follows the existing paving. Separate the grade at each landing."""
    yield 0,128,-1,-12,12,True
    for side in (-1,1):
        for z,normal,a,b in ((17,1,6,46),(34,-1,6,32),(50,1,6,32),
                             (67,-1,32,46),(76,-1,5,32),(98,1,5,12)):
            u,v=sorted((side*a,side*b))
            yield 0,z,normal,u,v,z in (17,98)
        for x,normal,a,b in ((5,-1,76,98),(6,-1,4,17),(6,-1,34,50),
                             (12,-1,98,128),(32,-1,67,76),(32,1,34,50),
                             (46,-1,17,67)):
            yield 1,side*x,normal*side,a,b,x in (5,12) or b==17


def lay(s,place):
    for axis,line,side,a,b,rail in edges():
        middle=(a+b)*.5
        length=b-a
        x,z=(line,middle) if axis else (middle,line)
        turn=side*pi/2 if axis else (0 if side>0 else pi)
        h=s.elevation(x,z)
        if axis:
            grade=side*(s.elevation(line,a)-s.elevation(line,b))
            cx,cz=x-side*.25,z
        else:
            grade=0
            cx,cz=x,z-side*.25
        style='rail' if rail else 'chain'
        name=f'{style}{length}_{round(grade)}'
        place(s,name,lambda:shore(Carver(),length,grade,rail),x,h,z,turn)
        # The blocker tracks the pitch in short spans, so a trailing camera can
        # still travel over the rail without hitting the next, higher landing.
        steps=ceil(abs(grade)/.43) or 1
        for k in range(steps):
            q=a+length*(k+.5)/steps
            if axis:
                ux,uz,w,d=cx,q,1.027,length/steps+.087
                height=s.elevation(line,q)
            else:
                ux,uz,w,d=q,cz,length/steps,1.027
                height=h
            s.exclude(ux,uz,w,d,1.791+abs(grade)*.5/steps,y=height-.292)
        count=max(1,round(length/3.718))
        if length>9:
            for i in range(1,count,3):
                q=a+.3235+i*(length-.647)/count
                ex,ez=(cx,q) if axis else (q,cz)
                height=s.elevation(line,q) if axis else h
                place(s,'beacon',beacon,ex,height+1.887,ez,glow=1.77,
                      light=(1,.474,.153,39800,8.271))
                s.exclude(ex,ez,.779,.779,2.821,y=height)
