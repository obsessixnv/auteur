"""Rigging, cargo and the split keel at the foot of the Wreck Steps."""
from math import cos, pi, sin, tau
from random import Random

from seawall_quays import SEA_BOARDS
from seawall_shapes import sea_along, sea_diff, sea_pair
from relief import unit


def sea_at(a,b,t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def sea_sag(a,b,dip,t):
    x,y,z=sea_at(a,b,t)
    return x,y-dip*4*t*(1-t),z


def sea_line(m,a,b,diameter,dip=0,coat='hawser',knots=8):
    m.pipe([sea_sag(a,b,dip,i/knots) for i in range(knots+1)],diameter*.5,coat,
           sides=5,lids=False)


def sea_chain(m,a,b,dip,links,coat='iron',detail=False,*,sides=4):
    """Alternating oval links turn in the vertical plane with the catenary."""
    last=a
    for i in range(links):
        end=sea_sag(a,b,dip,(i+1)/links)
        centre=sea_at(last,end,.5)
        axis=sea_diff(end,last)
        u=unit(axis)
        width=sum(x*x for x in axis)**.5
        v,w=sea_pair(u)
        minor=v if i%2 else w
        guide=w if i%2 else v
        path=[]
        count=10 if detail else 8
        for j in range(count):
            angle=tau*j/count
            p=sea_along(centre,axis,.657*cos(angle))
            path.append(sea_along(p,minor,width*.337*sin(angle)))
        m.pipe(path,.112*width,coat,sides=5 if detail else sides,closed=True,guide=guide)
        last=end


def sea_torn(m,a,b,drop,key,wind=.75,coat='tar',breadths=24):
    """A reefed panel left attached at the head, with batten seams and lost scraps."""
    dice=Random(471+key)
    n=breadths
    rows=9
    lengths=[]
    for i in range(n+1):
        u=i/n
        lengths.append(drop*(.617+.266*cos(pi*u)+.149*sin(11*u+key)+dice.uniform(-.12,.09)))
    missing={1,7,9,13,16,19}
    def point(i,j):
        u=i/n
        v=j/rows
        x,y,z=sea_at(a,b,u)
        sag=.385+.55*sin(pi*u)
        curl=sin(31*u+3.1*v)+.3*cos(18*u-1.6*v)
        x+=wind*v*(.75+.42*sin(pi*u)+.147*curl)
        y-=lengths[i]*v+.183*sag*v*curl
        z+=v*(.18+.47*curl)+.32*sin(pi*v)*sag
        return x,y,z
    for i in range(n):
        for j in range(rows):
            if (i in missing and j>4+i%4) or (i+j*3+key)%53==0 and 1<j<8:
                continue
            ij=((i,j+1),(i+1,j+1),(i+1,j),(i,j))
            m.skin([point(r,c) for r,c in ij],coat,[(r/n,c/rows) for r,c in ij],both=True)
        if i%5==1:
            edge=[point(i,k) for k in range(rows+1)]
            m.pipe(edge,.022,'hawser',sides=4)
        if i in missing:
            p=point(i,rows)
            m.pipe([p,(p[0]+.13,p[1]-.175,p[2]+.16),
                    (p[0]+.296,p[1]-.18-.073*(i%3),p[2]+.152)],
                   [.017,.011,.003],'hawser',sides=4)


def sea_wrap(m,p,r,n,coat='hawser',thickness=.021):
    x,y,z=p
    line=[]
    for j in range(n*10+1):
        a=tau*j/10
        line.append((x+r*sin(a),y+thickness*2.12*j/10,z+r*cos(a)))
    m.pipe(line,thickness,coat,sides=4,lids=False)


def sea_spilt(m,w,d,h):
    """The mast obstacle has a split top and a rope collar low enough to reach."""
    r=min(w,d)*.382
    m.drum((0,0,0),[(-.21,r*1.185),(.17,r*1.185),(.289,r),(h*.85,r*.814)],12,'spar')
    for y,k in ((.05,1.229),(.241,1.142),(.962,1.066),(2.32,.951),(h*.787,.915)):
        m.drum((0,0,0),[(y,k*r),(y+.04,k*r+.012),(y+.131,k*r+.012),(y+.16,k*r)],
               12,'iron',lids=False)
    for i in range(12):
        a=tau*i/12
        top=h*(.84+.118*(1+sin(7*i+.5))*.5)
        post=m.frame((0,0,0),a)
        post.block((0,(top+.81*h)*.5,.51*r),(.364*r,top-.81*h,.548*r),
                   SEA_BOARDS[i%6],taper=.331,shift=(.033,.046))
    sea_wrap(m,(0,.538,0),1.032*r,6,thickness=.036)
    sea_wrap(m,(0,1.218,0),.994*r,4,thickness=.027)
    m.bar((-.42,1.61,.451),(.42,1.61,.451),.186,.174,'keel')
    for x in (-.269,.269):
        m.drum((x,1.42,.485),[(0,.043),(.225,.053),(.252,.071),(.313,.046)],7,'iron')
    m.ring((0,.93,.508),.181,.177,.04,'iron',n=14,sides=5,tilt=.157)
    for i in range(7):
        m.ring((.241+.013*sin(i),.86,.519+i*.031),.087+.021*cos(i),.662+.077*sin(4*i),
               .021,'hawser',n=11,sides=4,tilt=.054)
    sea_chain(m,(-.23,1.44,.36),(-.39,.116,.519),.141,10,detail=True)


def sea_barrel(m,h,r):
    m.drum((0,0,0),[(0,r*.819),(.173*h,r*.917),(.48*h,r),(.819*h,r*.913),(h,r*.822)],12,'oak')
    for t,k in ((.035,.868),(.225,.964),(.702,.982),(.925,.874)):
        m.drum((0,0,0),[(h*t,k*r),(h*(t+.052),k*r)],12,'iron',lids=False)
    m.drum((0,h,0),[(-.013,r*.809),(.009,r*.775)],12,'board')
    m.drum((0,h,.28*r),[(0,r*.088),(.028,r*.079)],6,'brass')


def sea_chest(m,w,d,h,variation):
    m.block((0,h*.5,0),(.93*w,h*.943,.93*d),'oak')
    for side in (-1,1):
        z=.477*d*side
        for y in (.075*h,.925*h):
            m.bar((-.48*w,y,z),(.48*w,y,z),.147*h,.075*d,'keel')
        for x in (-.444*w,.444*w):
            m.bar((x,.13*h,z),(x,.87*h,z),.116*w,.074*d,'board')
        m.bar((-.41*w,.132*h,z),(.41*w,.875*h,z),.104*h,.061*d,'strake')
        x=side*.47*w
        for y in (.081*h,.919*h):
            m.bar((x,y,-.47*d),(x,y,.47*d),.075*w,.138*h,'stave')
        m.bar((x,h*.131,-.4*d),(x,.857*h,.4*d),.062*w,.146*h,'board')
    for sign in (-1,1):
        x=sign*(.258+.044*variation)*w
        coat='iron' if variation!=2 else 'hawser'
        for z in (-.522*d,.522*d):
            m.bar((x,0,z),(x,h,z),.061,.026,coat)
        m.bar((x,h,-.51*d),(x,h,.51*d),.063,.028,coat)


def sea_cargo(m,w,d,h,key):
    """Salvage lashed down on a single pallet, with a run of water casks."""
    sideways=d>w
    if sideways:
        w,d=d,w
        m=m.frame((0,0,0),pi*.5)
    body=h-.128
    m.block((0,.046,0),(w,.158,d),'oak')
    for x in (-.458*w,.458*w):
        m.bar((x,.107,-.5*d),(x,.107,.5*d),.11,.102,'iron')
    sea_chest(m.frame((-.205*w,.125,0)),.562*w,.936*d,body,(key+1)%3)
    r=min(.188*w,.218*d)
    sea_barrel(m.frame((.286*w,.124,.239*d)),body*.874,r)
    if key%2:
        sea_barrel(m.frame((.282*w,.125,-.228*d)),body*.836,r*.936)
    else:
        sea_chest(m.frame((.277*w,.124,-.233*d)),w*.36,d*.47,body*.72,1)
    for s in (-1,1):
        hx=-.208*w+s*.137
        m.pipe([(hx,.137,-.498*d),(hx,h+.037,-.498*d),(hx,h+.037,.498*d),
                (hx,.137,.498*d)],.029,'hawser',sides=5)
    p=(.11*w,h*.677,.488*d)
    sea_line(m,(-.47*w,.161,.496*d),p,.043,.068)
    sea_line(m,p,(.466*w,.216,.479*d),.039,.061)


def sea_carvel(m):
    """The broadside has opened out. A jagged port rail stands above the middle deck."""
    toss=Random(28519)
    for side in (-1,1):
        def skin(z,t):
            sheer=.314*sin(.41*z+side*.35)+.198*side
            base=4.62+.185*cos(z*.31)
            x=base-3.74*(t-.754)**2+.83*(t-.7)
            if t>.572:
                x=max(x,4.81+.083*sin(.51*z+.814*t))
            y=-4.01+5.23*t+sheer
            return side*x,y,z
        stations=(-13.49,-12.1,-10.24,-8.22,-6.33,-4.13,-1.78,.41,2.38,4.42,6.27,8.48,
                  10.83,12.59,13.07)
        intact=[.744+.016*sin(z*.97) for z in stations]
        for i,z in enumerate(stations):
            top=intact[i]
            last=(0,-4.82,z)
            for t in (0,.258,.46,.684,min(.855,top),top+.099):
                p=skin(z,t)
                m.bar(last,p,.38,.395,'rib',roll=.045*sin(z))
                last=p
            if i==0:
                continue
            fore=stations[i-1]
            for k in range(10):
                level=k/14
                if level>max(top,intact[i-1])-.065 or k>10 and toss.random()<.111:
                    continue
                def run(at,t):
                    u,v,w=skin(at,t)
                    return u-.056*side,v,w
                corners=[run(zz,t) for zz,t in ((fore,level),(z,level),(z,level+.071),(fore,level+.071))]
                coat='tar' if k<5 else SEA_BOARDS[toss.randrange(6)]
                if k==9:
                    coat='tar'
                front=[(u+.128*side,v,w) for u,v,w in corners]
                m.skin(corners,coat,[(0,1),(0,0),(1,0),(1,1)],both=True)
                m.skin(front,coat,[(0,1),(0,0),(1,0),(1,1)],both=True)
                for k1,k2 in ((0,1),(2,3)):
                    m.skin((front[k1],front[k2],corners[k2],corners[k1]),coat,both=True)
            a,b,c=skin(fore,.729)
            u,v,w=skin(z,.729)
            m.bar((a,b,c),(u,v,w),.281,.299,'tar')
    m.bar((0,-4.41,-14),(0,-4.41,13.9),.684,.782,'keel')
    for i in range(5):
        x=i*.34-.68
        m.bar((x,-4.39,12.84),(x+.19,-.491,13.72),.387,.433,'rib')


def sea_derrick(m):
    """A surviving shroud, sloped fighting top and the sail fouled on its yard."""
    bottom=(-4.53,-1.48,-4.61)
    summit=(-7.26,12.8,-7.03)
    m.pipe([bottom,summit],[.396,.192],'spar',sides=11)
    for k in (.09,.16,.31,.52,.728,.759,.825,.947):
        r=.427-.202*k
        m.pipe([sea_at(bottom,summit,k),sea_at(bottom,summit,k+.014)],[r,r-.013],'iron',
               sides=11,lids=False)
    for s in (-1,1):
        x=-6.66+s*.51
        m.bar((x,8.64,-7.26),(x,8.64,-5.24),.186,.195,'rib')
    m.drum((-6.512,8.62,-6.263),[(-.712,.576),(-.16,1.17),(.093,1.44),(.18,1.46)],9,'oak')
    m.drum((-6.512,8.62,-6.263),[(.103,1.47),(.262,1.48)],9,'iron',lids=False)
    a=(-12.486,10.718,-5.16)
    b=(-3.762,9.481,-7.59)
    m.pipe([a,sea_at(a,b,.61),b],[.076,.224,.098],'strake',sides=8)
    sea_line(m,a,sea_at(bottom,summit,.967),.074,.136)
    sea_line(m,b,sea_at(bottom,summit,.967),.074,.149)
    sea_line(m,b,(-5.189,.441,-10.48),.063,.521)
    sea_torn(m,a,sea_at(a,b,.534),8.64,138,1.82)
    sea_torn(m,sea_at(a,b,.59),b,4.786,424,.862,breadths=18)
    # The outer panel is blown farther out to sea than the shrouds.
    sea_line(m,(-7.31,12.742,-7.06),(-5.13,-1.4,-32.84),.094,1.464)
    sea_line(m,(-6.481,8.671,-6.174),(-4.64,.197,9.025),.081,.517)
    sea_line(m,(-7.31,12.742,-7.06),(-4.641,-.3,12.66),.077,.54)
    a=(-6.547,8.666,-6.183)
    b=(-6.249,8.712,-5.68)
    c=(-4.657,.254,-4.548)
    d=(-4.78,.308,-1.03)
    for i in range(5):
        sea_line(m,sea_at(a,b,i/4),sea_at(c,d,i/4),.065,.044)
    for i in range(1,24):
        t=i/24
        sea_line(m,sea_sag(a,c,.044,t),sea_sag(b,d,.044,t),.035,.041,knots=3)


def sea_davit(m):
    """The starboard crane has lost its tackle to the surf."""
    foot=(4.583,-.654,-10.766)
    head=(6.792,7.757,-10.533)
    boom=(10.261,5.847,-8.16)
    m.bar(foot,head,.387,.376,'spar')
    mid=sea_at(foot,head,.51)
    m.bar(mid,boom,.266,.367,'spar')
    m.bar(sea_at(foot,head,.224),sea_at(mid,boom,.625),.268,.294,'strake')
    for k in (.071,.23,.544,.616,.915,.988):
        m.pipe([sea_at(foot,head,k),sea_at(foot,head,k+.019)],.282,'iron',sides=8,lids=False)
    for i in range(4):
        x,y,z=boom
        sea_line(m,sea_at(foot,head,.934+.013*i),(x-.065*i,y,z),.054,.297+.085*i)
    sea_line(m,head,(4.771,.346,.226),.083,.362)
    # Lash the forward stay to the split bulwark outside the gangway.
    sea_line(m,head,(5.018,.499,-13.428),.068,.293)
    sea_wrap(m,(5.018,.392,-13.428),.231,3,thickness=.031)
    sea_line(m,sea_at(foot,head,.613),(5.48,-4.711,3.713),.075,.726)
    sea_chain(m,boom,(10.869,.118,-7.938),.05,24,detail=True)
    m.ring((10.894,-.312,-7.912),.314,.485,.084,'iron',n=14,sides=6)
    m.bar((10.81,-.711,-7.947),(10.61,-2.61,-7.92),.253,.253,'iron')
    for side in (-1,1):
        m.bar((10.61,-2.61,-7.92),(10.61+side*.943,-1.72,-7.92),.138,.245,'iron')
        m.bar((10.61+side*.943,-1.72,-7.92),(10.61+side*.862,-1.31,-7.92),.143,.223,'iron')


def sea_ramp(m):
    """The dockers propped the fallen gangway on a pair of A frames."""
    for side in (-1,1):
        previous=None
        for i in range(10):
            z=-10.4+2.291*i
            y=z*(-1.8/21)
            x=2.878*side
            feet=(x+side*.167,-5.86,z+.11)
            p=(x,y+.696,z)
            m.bar(feet,p,.22,.262,'spar')
            for offset in (-.224,.532):
                m.bar((x,y+offset,z),(x,y+offset+.122,z),.256,.295,'iron')
            if previous:
                sea_line(m,p,previous,.082,.34 if i%4==0 else .21)
            previous=p
            if i%3==0:
                m.bar((x,y-.414,z),(.41*side,-4.83,z+.17),.296,.214,'board')
    for i in range(6):
        x=.4*sin(i*1.88)
        z=-9.2+3.23*i
        y=-z*1.8/21-.91
        m.bar((-3.21+x,y,z),(3.24+x,y,z),.332,.34,'spar')


def sea_wreck(yard,x=0,z=0):
    at=(x,4,z-4.5)
    for code,build in (('split_keel',sea_carvel),('foiled_yard',sea_derrick),
                       ('starboard_crane',sea_davit)):
        yard.set(code,'wreck',at,build,relief=.0013)
    from seawall_scars import sea_futtocks, sea_mesh, sea_tackle
    for side in (-1,1):
        part='lee' if side>0 else 'wind'
        yard.set(part+'_ribs','wreck',at,sea_futtocks,side)
        yard.set(part+'_tackle','wreck',at,sea_tackle,side)
    yard.set('trawl','wreck',at,sea_mesh,1)
    yard.set('gangway','wreck',(x,4.9,z-27.5),sea_ramp)
