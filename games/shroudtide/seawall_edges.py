"""Find exposed edges of the survey and keep the gaps free of fittings."""
from math import ceil, pi, sin
from random import Random

from seawall_catalogue import sea_batches
from seawall_ships import sea_chain, sea_line


def sea_outside(a,b,clips):
    for start,stop in sorted(clips):
        if a>=b:
            return
        if start>a:
            yield a,min(b,start)
        a=max(a,stop)
    if a<b:
        yield a,b


def sea_edges(layout):
    """Emit short local sections. Local Z points over the water."""
    floors=layout['floors']
    for i,floor in enumerate(floors):
        if floor['style']=='arena':
            continue
        if layout['level']=='wreck' and i<2:
            continue
        slope=(floor['y1']-floor['y0'])/(floor['z1']-floor['z0'])
        def grade(z):
            return floor['y0']+slope*(z-floor['z0'])
        for axis,edge,yaw in (('x',0,-pi/2),('x',1,pi/2),('z',0,pi),('z',1,0)):
            cross='z' if axis=='x' else 'x'
            fixed=floor[axis+str(edge)]
            lo=floor[cross+'0']
            hi=floor[cross+'1']
            cuts=[]
            for other in floors:
                if abs(other[axis+str(1-edge)]-fixed)<.0001:
                    cuts.append((other[cross+'0'],other[cross+'1']))
            def exempt(pair,radius,reach):
                a,b=(pair if axis=='x' else pair[::-1])
                if abs(a-fixed)<reach:
                    cuts.append((b-radius,b+radius))
            for link in layout['links']:
                for endpoint in link.values():
                    exempt(endpoint,3.8,3.72)
            if layout['level']!='crown':
                exempt(layout['exit'],6,4.35)
            # Leave the first approach open behind the arrival camera.
            exempt(layout['spawn'],7.15,7.36)
            for a,b in sea_outside(lo,hi,cuts):
                if b-a<.56:
                    continue
                count=ceil((b-a)/13.6)
                length=(b-a)/count
                for j in range(count):
                    middle=a+length*(j+.5)
                    x,z=((fixed,middle) if axis=='x' else (middle,fixed))
                    p=(x,grade(z),z)
                    key=876+2107*i+int(103*middle)+37*edge+(703 if axis=='x' else 0)
                    style=floor['style']
                    if layout['level']=='crown' and i==0 and axis=='x' and edge==0:
                        style='sill'
                    # A high railing on a short return at the mouth of a
                    # gangway blocks the camera around the inside corner.
                    if style=='flag' and length<=5.2 and slope==0 and any(
                        f['style']=='deck' and f[axis+str(1-edge)]==fixed and
                        (f[cross+'0']==b or f[cross+'1']==a) for f in floors
                    ):
                        style='return'
                    yield p,yaw,(length,-slope*sin(yaw),style,key)


def sea_plinth(m,length,grade,style,key):
    """Algae-worn cills and vault feet. Even the broken bays have a lip."""
    dice=Random(11277+key)
    n=max(1,round(length/3))
    step=length/n
    piers=style=='steps'
    for i in range(n):
        x=-length*.5+i*step
        a=x+.013
        b=x+step-.013
        # The cap sits directly outside the walkable paving.
        def courses(u):
            y=u*grade
            return [(u,y+h,z) for z,h in ((.034,-.334),(.386,-.334),(.393,-.044),
                                          (.356,.084),(.121,.126),(.034,.079))]
        m.hull(courses(a)[::-1],courses(b)[::-1])
        if style in ('sill','deck','return'):
            continue
        if i%2==0 and step>1.3:
            u=x+.19
            top=u*grade-.61
            m.block((u,top-2.95,.36),(.68,6.43,1.08),taper=.621,shift=(0,-.142))
            m.block((u,top-4.75,.814),(.726,3.09,1.336),taper=.643,shift=(0,-.539))
            m.block((u,top-1.046,.438),(.721,.171,.881),taper=1.1)
        if dice.random()<(.51 if piers else .22):
            top=.586 if piers else .41
            def parapet(u):
                y=u*grade
                return [(u,y+h,z) for z,h in ((.059,.097),(.314,.097),(.318,top),
                       (.381,top+.011),(.331,top+.077),(.082,top+.077),(.013,top+.011),(.059,top))]
            m.hull(parapet(a+.021)[::-1],parapet(b-.027)[::-1])
    if style in ('sill','return'):
        return
    for j in range(n+1):
        x=-length*.5+.183+j*(length-.366)/n
        t=x*grade
        if step<1.46 or dice.random()<.334:
            continue
        h=dice.uniform(.63,.891)
        m.block((x,t+.46*h,.21),(.37,h,.417),taper=.83)
        m.block((x,t+h-.032,.21),(.418,.105,.438),taper=1.07)
        m.block((x,t+h+.054,.21),(.42,.095,.447),taper=.77)


def sea_irons(m,length,grade,style,key):
    """Belaying pins, warped rails and intervals without a handrail."""
    dice=Random(21781+key)
    timber=style=='deck'
    n=max(1,round(length/3))
    step=length/n
    if style=='return':
        m.bar((-.48*length,.165,.213),(.48*length,.165,.213),.092,.106,'iron')
        for side in (-1,1):
            m.drum((side*.437*length,.074,.213),[(0,.102),(.195,.109),(.221,.076)],6,'iron')
        return
    if step<1.13:
        m.bar((-.42*length,-.42*length*grade+.15,.212),
              (.42*length,.42*length*grade+.15,.212),.17,.145,'iron')
        return
    last=None
    linked=False
    for j in range(n+1):
        x=-length*.5+.173+j*(length-.346)/n
        t=x*grade
        h=dice.uniform(.816,1.009)
        # One out of each few bays has sheared away entirely.
        intact=dice.random()>.193
        if not intact:
            h*=.457
        p=(x,t+h,.216)
        if timber:
            m.bar((x+.073,t-2.31,.148),p,.209,.204,'rib')
            m.block((x,t+h-.078,.211),(.241,.094,.238),'iron')
            m.bar((x,t-.041,.161),(x,-1.367+t,-1.37),.19,.224,'keel')
        else:
            m.drum((x,t,.216),[(.089,.112),(.184,.131),(.237,.081),
                   (h-.106,.073),(h-.093,.114),(h,.083)],6,'iron')
        if last and prior and intact:
            a,b,c=last
            q=(a,b-.102,c)
            r=(x,t+h-.102,.216)
            if not linked and dice.random()<.184:
                sea_chain(m,q,r,.277,max(8,round(step/.161)),sides=3)
                linked=True
            elif timber:
                sea_line(m,q,r,.074,dice.uniform(.157,.349))
            else:
                m.bar(q,r,.062,.07,'iron')
                if dice.random()<.521:
                    m.bar((a,b-.293,c),(x,t+h-.293,.216),.042,.042,'verdigris')
        last=p
        prior=intact


def sea_shores(yard,layout):
    stones=[]
    irons=[]
    for p,yaw,params in sea_edges(layout):
        if params[2]!='deck':
            stones.append((p,yaw,sea_plinth,params))
        if params[2]!='sill':
            irons.append((p,yaw,sea_irons,params))
    name=layout['level']
    sea_batches(yard,name+'_lip','lime',stones,group=18,length=69,relief=.004)
    sea_batches(yard,name+'_rails','wreck',irons,group=12,length=69)


def sea_landing(m):
    """The iron curb stops exactly at the landing line, including the open centre."""
    for k in range(7):
        x=(k-3)*1.063
        m.block((x,-.053,-.236),(1.044,.164,.471),'iron',taper=.986)
        m.block((x,-.074,-.068),(1.041,.234,.149),'chalk',taper=.974)
        m.block((x,.037,-.405),(.871,.024,.052),'chalk')
        for q in (-.391,-.118,.117,.391):
            m.bar((x+q-.046,.043,-.119),(x+q+.049,.043,-.28),.056,.012,'hawser')
        for side in (-1,1):
            t=x+side*.424
            m.drum((t,.041,-.331),[(-.013,.051),(.009,.051),(.023,.036)],6,'brass')
            m.bar((t,.031,-.091),(t,.031,-.232),.031,.023,'verdigris')
        for i in (-1,0,1):
            t=x+i*.162
            m.bar((t-.037,.032,-.141),(t+.038,.032,-.324),.037,.018,'iron')
    for s in (-1,1):
        m.block((s*3.661,-.001,-.764),(.176,.079,.634),'iron')
        m.ring((s*3.661,.049,-.976),.117,.181,.036,'verdigris',n=12,sides=5,tilt=pi*.5)


def sea_landings(yard,layout):
    """Choose the near and far edge from the same crossing marks as the harpoon."""
    from math import atan2
    from sitecraft import height
    for link in layout['links']:
        for start,other in (('a','b'),('b','a')):
            x,z=link[start]
            u,v=link[other]
            slab=next(f for f in layout['floors'] if f['x0']<=x<=f['x1'] and f['z0']<=z<=f['z1'])
            yaw=atan2(u-x,v-z)
            if abs(u-x)>abs(v-z):
                x=slab['x1' if u>x else 'x0']
            else:
                z=slab['z1' if v>z else 'z0']
            yard.set('haul_landing','wreck',(x,height(layout,x,z),z),sea_landing,
                     yaw=yaw,glow=(.087,.092,.084))
