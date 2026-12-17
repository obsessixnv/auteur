"""The old salvage service used paired hawsers for loads, a single white
line for the small rescue boats. Follow the latter out to the crew's gear.
"""
from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from seawall_lamps import sea_fire, sea_holder
from seawall_forge import sea_forge, sea_embers
from seawall_quays import SEA_BOARDS
from seawall_ships import sea_at, sea_chain, sea_line, sea_wrap
from seawall_wrack import sea_coil, sea_scraps
from sitecraft import height


def sea_hauling(m,path):
    """Three twisted strands. The crown of each strand is bleached by salt."""
    before=None
    length=0
    for i,(start,end) in enumerate(zip(path,path[1:])):
        p=path[max(0,i-1)]
        q=path[min(len(path)-1,i+2)]
        span=hypot(*(b-a for a,b in zip(start,end)))
        n=max(1,round(span*6.92))
        for k in range(0 if i==0 else 1,n+1):
            t=k/n
            centre=[]
            direction=[]
            for a,b,c,d in zip(p,start,end,q):
                u=.5*(c-a)
                v=a-2.5*b+2*c-.5*d
                w=.5*(d-a)+1.5*(b-c)
                centre.append(b+t*(u+t*(v+t*w)))
                direction.append(u+t*(2*v+t*3*w))
            turn=atan2(direction[0],direction[2])
            dist=length+span*t
            x,y,z=centre
            group=[]
            for j in range(9):
                arc=tau*j/9+.246+dist*5.36
                r=.076 if j%3 else .047
                group.append((x+r*cos(turn)*cos(arc),y+r*sin(arc),z-r*sin(turn)*cos(arc)))
            if before:
                for j in range(9):
                    colour='hawser' if j%3==0 else 'chalk'
                    m.skin((before[j-1],before[j],group[j],group[j-1]),colour)
            before=group
        length+=span


def sea_runner(m,points,seed,*,double=False):
    """Worn hawser with pale splices and bronze fairleads let into the paving."""
    dice=Random(6208+seed)
    tethers=[]
    for i,((x,z),(u,v)) in enumerate(zip(points,points[1:])):
        span=hypot(u-x,v-z)
        n=max(1,round(span/1.53))
        for k in range(n):
            t=k/n
            bow=.16*sin(t*pi)*sin(i*3+.68)
            tethers.append((x+(u-x)*t+bow*(v-z)/span,z+(v-z)*t-bow*(u-x)/span))
    tethers.append(points[-1])
    run=[[] for _ in range(2 if double else 1)]
    for j,(x,z) in enumerate(tethers):
        a,b=tethers[max(j-1,0)]
        c,d=tethers[min(j+1,len(tethers)-1)]
        turn=atan2(c-a,d-b)
        h=.036+.012*sin(2.4*j)
        for k,path in enumerate(run):
            offset=.079*(2*k-1) if double else 0
            path.append((x+offset*cos(turn),h,z-offset*sin(turn)))
        if j==0 or j+1==len(tethers) or j%4==1:
            stop=m.frame((x,0,z),turn)
            wide=.592 if double else .467
            stop.block((0,.027,0),(wide,.049,.294),'iron',taper=.857)
            stop.block((0,.082,0),(wide*.691,.072,.125),'brass',taper=.819)
            for s in (-1,1):
                stop.drum((s*wide*.358,.047,0),[(0,.046),(.044,.041)],5,'iron')
                for depth in (.249,.389):
                    y=.048 if double else .039
                    stop.bar((s*wide*.306,y,.119),(s*wide*.173,y,depth),.042,.059,'iron')
    for no,path in enumerate(run):
        if no==0:
            sea_hauling(m,path)
        else:
            m.pipe(path,.069,'hawser',sides=6)
        for i in range(0,len(path)-1,3):
            a,b=path[i:i+2]
            pivot=dice.uniform(.204,.397)
            pairs=((.024,.071),(.084,.142),(.155,.19))
            for t,u in pairs:
                coat=('chalk','brass')[int(t==.084)] if double else 'tar'
                m.pipe([sea_at(a,b,pivot+t),sea_at(a,b,pivot+u)],.083,coat,sides=7)
            if i%2==0 and no==0:
                x,y,z=sea_at(a,b,pivot)
                for k in range(3):
                    a1=dice.uniform(-1.85,1.66)
                    t=dice.uniform(.172,.512)
                    m.pipe([(x,y,z),(x+.162*sin(a1),.093,z+.141*cos(a1)),
                            (x+t*sin(a1),.034,z+t*cos(a1))],[.017,.011,.006],'hawser',sides=3)
    if not double:
        x,z=points[0]
        sea_coil(m.frame((x,0,z),dice.uniform(-1.1,1.341)),dice,.479,3)
        for i in (0,-1):
            x,z=points[i]
            sea_scraps(m.frame((x,0,z)),dice,1.437,1.041,17)


def sea_streamers(m,pole,width,drop,seed):
    """Storm-stiff signal cloth with bleached stripes, patched seams and torn tails."""
    dice=Random(2531+seed)
    x,y,z=pole
    n=14
    r=12
    drifts=[dice.uniform(.844,1.08)-(.206 if i in (0,1,6,9,10) else 0) for i in range(n+1)]
    def node(i,j):
        t=i/n
        q=j/r
        low=.732+.268*drifts[i]+(drifts[i]-1)*q*q*.726
        wave=.32*sin(12*t-3*q+seed)+.172*sin(22*t+5*q)+.061*sin(48*t-q)
        wind=q*(.36+.19*sin(17*t+seed))+.37*q*q
        return (x+width*(t-.5+wind*.416)+.153*wave*q,
                y-drop*q*low-.041*sin(13*t)+.104*(t-.5),
                z+wave*(.089+.77*q)+.177*sin(pi*q)+.126*q)
    for i in range(n):
        for j in range(r):
            if (i+j*3+seed)%57==0 and 4<=j<=10:
                continue
            if (i in (2,7,10) and j>8) or i==0 and j>6:
                continue
            coat='chalk'
            if j in (1,8) or i==0:
                coat='tar'
            if j in (2,7):
                coat='hawser'
            # Salt-pale chevron sewn over an indigo band.
            if 3<=j<=6 and abs(i-(6.5+.11*j))>j-2.713:
                coat='verdigris' if i in (5,8) else 'tar'
            ij=((i,j+1),(i+1,j+1),(i+1,j),(i,j))
            m.skin([node(a,b) for a,b in ij],coat,[(a/n,b/r) for a,b in ij],both=True)
        if i%4==0:
            end=7 if i==0 else r
            line=[node(i,j) for j in range(end+1)]
            m.pipe(line,.012,'hawser',sides=4)
            u,h,v=line[-1]
            m.pipe([line[-1],(u+.058,h-.14,v+.036),
                    (u+.181,h-.266,v+.086)],[.016,.013,.004],'tar',sides=4)
    for i in range(1,n,3):
        a,b,c=node(i,0)
        m.ring((a,b+.045,c),.059,.118,.016,'iron',n=8,sides=4)
    m.bar((x-width*.721,y+.128,z),(x+width*.668,y+.128,z),.136,.129,'rib')


def sea_tender(m,seed):
    """Copper-riveted lifeboat, jammed against its davits on the falling tide."""
    dice=Random(471+seed)
    def plank(t,u,side):
        fall=.917-.834*abs(t)**2.37
        pitch=.96*t+.11*sin(4*t+seed)
        width=.124+.876*sin(u*1.52)
        ridge=.513*t*t+.123*sin(3*t-.55)
        return (5.819*t+.327*t*u,
                1.684*u+ridge+pitch*.412-.193*side*width,
                1.753*side*fall*width+.524*u+.164*sin(2*t))
    width=18
    sections=[2*i/width-1 for i in range(width+1)]
    for side in (-1,1):
        for i,t in enumerate(sections):
            top=1+dice.uniform(-.041,.148)
            if side<0 and i in (0,1,7,9,10):
                top-=dice.uniform(.116,.431)
            spine=[plank(t,v*top/5,side) for v in range(6)]
            m.pipe(spine,.121 if i in (0,18) else .079,'rib',sides=5)
            if i==0:
                continue
            prev=sections[i-1]
            for k in range(8):
                if (i+k+seed)%7 in (1,2) and side==1 and k>5:
                    continue
                q=k/8
                path=[plank(a,b,side) for a,b in
                      ((prev,q),(t,q),(t,q+.124),(prev,q+.124))]
                coat='chalk' if k in (3,6) else 'tar' if k==1 else SEA_BOARDS[(k+i)%6]
                m.skin(path,coat,[(0,1),(0,0),(1,0),(1,1)],both=True)
                m.bar(path[0],path[1],.059,.042,'rib' if k!=5 else 'verdigris',lids=False)
            if i%4==1:
                a=plank(t,.8,side)
                b=plank(t,.8,-side)
                m.bar(a,b,.311,.128,'stave',roll=.111)
        for v in (.084,.861,1.017):
            rim=[plank(t,v,side) for t in sections]
            m.pipe(rim,.091,'keel' if v<1 else 'verdigris',sides=6)
    for t in (-1,1):
        foot=plank(t,0,1)
        p=plank(t*.991,1.194,-1)
        m.bar(foot,p,.302,.211,'spar')
        m.ring(p,.283,.311,.049,'iron',n=14,sides=5)
    for t in (-.68,.74):
        for side in (-1,1):
            line=[plank(t,v/6,side) for v in range(8)]
            m.pipe(line,.086,'iron',sides=5)
        for z in (-1,1):
            end=plank(t,.859,z)
            head=(5.263*t,5.183+.341*t,.217)
            sea_line(m,end,head,.132,.083)
        m.ring(head,.274,.365,.059,'iron',n=12,sides=5)
    m.pipe([plank(t,.031,-1) for t in sections],.166,'keel',sides=6)
    # The fore pulley still bears the keel. Loose turns gather at the break.
    m.bar((-5.337,4.91,.331),(5.161,5.831,.128),.363,.352,'spar')
    for s in (-1,1):
        h=6.633+s*.348
        x=4.231*s
        m.bar((x-.093*s,-3.951,-1.693),(x+.239,h,.596),.42,.373,'keel')
        m.bar((x,3.713,-.492),(x-s*1.382,5.337+s*.28,.184),.165,.228,'rib')
        for q in (-.628,1.073,3.792,h-.743):
            m.block((x+.08,q,-.626+.221*(q-1)),(.499,.164,.647),'iron')
        sea_line(m,(x+.239,h,.596),(x-s*2.174,5.219+.387*s,.204),.116,.186)
    sea_streamers(m,(.27,5.271,.39),2.614,2.573,seed)


def sea_curlew(m):
    """The harbour's warning bell, still on its oak stock in the exposed arcade."""
    # The flared lip rolls back up into a second casting inside the bell.
    tiers=[(3.43,.284),(3.36,.533),(3.185,.712),(3.083,.753),(3.036,.759),
           (2.951,.747),(2.883,.768),(2.729,.774),(2.669,.755),(2.403,.781),
           (1.931,.942),(1.528,1.127),(1.421,1.311),(1.289,1.526),
           (1.191,1.537),(1.164,1.39),(1.302,1.251),(1.587,.947),
           (2.284,.651),(3.077,.539),(3.212,.233)]
    tiers=[(h+1.37,r) for h,r in reversed(tiers)]
    m.drum((0,0,0),tiers,32,'verdigris',lids=False)
    for h,r,w in ((2.612,1.521,.045),(2.784,1.372,.047),(2.874,1.222,.028),
                  (3.99,.767,.034),(4.047,.762,.039),(4.37,.761,.027),(4.447,.772,.028)):
        m.drum((0,h,0),[(0,r),(.028,r+w),(.063,r+.003)],28,'brass',lids=False)
    # A hand-chased reed motif survives in the hollows between runoff streaks.
    for i in range(13):
        leaf=m.frame((0,0,0),tau*i/13)
        for side in (-1,1):
            leaf.pipe([(0,3.911,.809),(.137*side,3.686,.854),
                       (.172*side,3.529,.891),(.041*side,3.248,.999)],
                      [.023,.033,.044,.017],'brass',sides=4)
        leaf.drum((0,3.451,.902),[(0,.042),(.143,.069),(.311,.019)],5,'brass')
    m.pipe([(0,4.613,0),(.337,2.597,.207),(.419,2.462,.298),
            (.531,2.297,.333),(.574,2.186,.371)],
           [.081,.109,.254,.177,.083],'iron',sides=9)
    m.ring((.568,2.073,.386),.126,.167,.046,'iron',n=10,sides=5,tilt=.423)
    sea_line(m,(.566,1.964,.379),(5.756,2.104,1.108),.102,.184)
    for x in (-.371,0,.371):
        m.ring((x,4.911,0),.193,.302,.103,'verdigris',n=12,sides=6)
    m.bar((-3.131,5.234,.053),(3.145,5.491,-.091),.584,.498,'rib')
    m.bar((-6.686,6.037,-.299),(6.561,6.661,-.692),.348,.476,'keel')
    for s in (-1,1):
        a,b=(s*5.845,-11.876,-.946),(s*5.839,6.742+s*.371,-.121)
        m.bar(a,b,.592,.651,'spar')
        m.bar((s*5.896,-3.775,1.487),(s*5.82,5.346,0),.376,.462,'rib')
        m.bar((s*5.911,1.734,.118),(s*1.231,5.412,.011),.331,.439,'stave')
        m.bar((s*5.781,2.902,-.179),(s*2.941,5.281,-.311),.246,.342,'keel')
        m.bar((s*2.163,4.932,.062),(s*2.131,7.218,-.381),.402,.536,'spar')
        m.bar((s*2.19,7.32,0),(s*1.112,6.24,-.391),.148,.233,'strake')
        m.bar((s*2.111,5.347,-.726),(s*2.099,5.347,.78),.246,.331,'iron')
        for q in (.417,.518,.581,.734,.894,.966):
            p=sea_at(a,b,q)
            m.block(p,(.693,.213,.797),'iron',taper=.894)
        sea_wrap(m,(s*2.111,5.663,-.027),.384,5,thickness=.048)
        m.ring((s*2.126,6.872,.224),.27,.303,.058,'iron',n=12,sides=5)
        for t in (.23,.59,.731):
            m.bar((s*t,4.934,-.341),(s*t,5.692,-.324),.092,.109,'iron')
            m.bar((s*t,4.923,.322),(s*t,5.679,.315),.092,.109,'iron')
    m.bar((-2.032,7.224,-.149),(3.561,7.951,.164),.204,.341,'strake')
    sea_chain(m,(2.151,6.92,.293),(5.818,1.84,.444),.26,21,sides=3)
    sea_streamers(m,(3.225,6.587,.273),1.886,4.163,211)
    sea_streamers(m,(-4.261,6.091,.173),2.269,3.713,148)
    m.bar((2.118,6.674,.269),(3.264,7.811,.153),.128,.175,'spar')


def sea_bellstay(m):
    """The broken toll line trails to the western stair."""
    a=(-12,7.207,-34)
    b=(-21.167,10.899,-44.68)
    c=(-32.819,10.571,-44.849)
    d=(-36,12.973,-65)
    for i in range(3):
        x,y,z=a
        sea_line(m,(x+.413*i-.46,y-.371*i,z),b,.08,.381+.536*i)
        sea_line(m,c,d,.093,.611+.413*i)
    m.bar((-12.531,4.379,-34),(-12.325,7.412,-33.95),.254,.258,'keel')
    sea_streamers(m,(-11.821,6.687,-33.616),1.474,3.094,64)
    sea_runner(m,[(.62,-24.182),(-2.436,-24.675),(-7.158,-25.936),(-12.112,-27.311),
                  (-18.973,-30.992),(-21.482,-34.663),(-23.639,-39.135),
                  (-23.661,-41.938)],821,double=True)


def sea_drumhouse(m):
    """Old wooden rollers carry the paired falls over the sides of the dock."""
    m.bar((0,6.212,-28.463),(0,7.263,-28.498),.127,.131,'iron')
    m.ring((0,7.041,-28.484),.273,.312,.062,'brass',n=12,sides=5)
    for side in (-1,1):
        p=(side*11,14.31,-28)
        sea_line(m,(0,7.156,-28.459),p,.128,.541)
        f=m.frame((side*13.307,3.561,-40.757))
        sea_holder(f,1.24,False)
        f.bar((0,.411,-.207),(0,.683,-1.126),.162,.184,'keel')
        a=(side*13.307,4.637,-41.779)
        b=(side*13.307,4.637,-45.036)
        sea_line(m,p,a,.139,.693)
        sea_line(m,p,b,.12,.789)
        m.bar((side*13.307,4.582,-40.63),(side*13.307,4.582,-46.116),.489,.461,'keel')
        for q in (a,b):
            x,y,z=q
            m.bar((x+.631*side,-6.519,z),q,.354,.416,'spar')
            m.bar((x-1.621*side,-3.124,z),q,.341,.392,'rib')
            m.bar((x,y-.122,z),(x,y+1.754,z-.199),.41,.331,'keel')
            for h in (.113,2.139,4.733,5.953):
                m.block((x,h,z),(.531,.173,.556),'iron')
            m.ring((x,y+.718,z+.194),.422,.488,.075,'verdigris',n=14,sides=5)
        for t in (0,.16,.28,.523,.64,1):
            x,y,z=sea_at(a,b,t)
            m.ring((x,3.776,z),.923,.931,.124,'brass' if t in (0,1) else 'iron',n=14,sides=4)
        m.pipe([(a[0],3.776,a[2]),(b[0],3.776,b[2])],.691,'keel',sides=12)
        m.bar((side*13.307,3.839,-41.663),(side*11.531,5.467,-42.026),.216,.223,'spar')
        sea_streamers(m,(side*12.01,5.213,-41.391),2.64,4.445,101+side)
        sea_runner(m,[(side*.46,-26.041),(side*1.181,-27.419),(side*4.116,-30.12),
                      (side*11.503,-33.287),(side*15.489,-35.732),
                      (side*17.141,-39.896)],847+side,double=True)


def sea_rollers(m):
    for side in (-1,1):
        sea_fire(m.frame((side*13.307,0,0)),1.24)


def sea_lifeline(yard,layout,name,points,seed):
    """The three optional caches all sit across level paving."""
    xs,zs=zip(*points)
    cx=(min(xs)+max(xs))*.5
    cz=(min(zs)+max(zs))*.5
    levels={height(layout,x,z) for x,z in points}
    if max(levels)-min(levels)>.01:
        raise ValueError(f'Check lifeline grade at {name}')
    local=[(x-cx,z-cz) for x,z in points]
    yard.set(name,'wreck',(cx,min(levels),cz),sea_runner,local,seed)


def sea_relay(yard,layout):
    level=layout['level']
    if level=='wreck':
        sea_lifeline(yard,layout,'lifeline',
                 [(3.836,-128.18),(6.453,-128.562),(9.287,-128.885),
                  (15.327,-128.33),(19.841,-127.811),(25.482,-126.163),
                  (30.975,-126.233),(34.883,-125.31),(36.366,-125.279)],109)
        yard.set('lifeboat','wreck',(45.167,8.94,-124.413),sea_tender,27,yaw=-1.477)
    elif level=='close':
        yard.set('bell','wreck',(-27,18.273,-44.75),sea_curlew)
        yard.set('bellstay','wreck',(0,14,0),sea_bellstay)
        yard.set('careening','wreck',(28.014,17.119,-72.172),sea_tender,72,yaw=1.546)
        sea_lifeline(yard,layout,'rescue',
                 [(19.188,-89.439),(21.64,-88.368),(27.337,-88.346),
                  (31.261,-88.227),(36.123,-87.926),(37.061,-85.112),
                  (36.897,-81.054),(36.193,-69.189),(37.486,-60.571),
                  (38.811,-57.227),(40.611,-53.477)],412)
    elif level=='dock':
        yard.set('sheaves','wreck',(0,22,0),sea_drumhouse)
        yard.set('brake_flames','wreck',(0,25.561,-40.757),sea_rollers,
                 glow=(19.4,6.49,1.684))
        yard.set('forge','wreck',(-31.89,22,-120.25),sea_forge,yaw=pi*.5)
        yard.set('embers','wreck',(-31.89,22,-120.25),sea_embers,yaw=pi*.5,glow=(.99,.287,.057))
        yard.set('cutters','wreck',(-24.63,20.843,-136.917),sea_tender,53,yaw=.076)
        sea_lifeline(yard,layout,'repair',
                 [(-9.163,-124.942),(-11.616,-124.599),(-14.201,-124.043),
                  (-19.989,-122.117),(-23.431,-121.763)],674)
