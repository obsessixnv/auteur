"""Windward masonry, hollow lanterns and the fork over the Widow's Sound."""
from math import atan2, cos, pi, sin, tau
from random import Random


def sea_halfarc(r, h, k):
    """Sample a pointed arch from its spring to its crown."""
    e = (h*h-r*r)/(2*r)
    a = atan2(h,e)*k
    return (r+e)*cos(a)-e, (r+e)*sin(a)


def sea_arch(m, origin, r, h, edge, depth, coat=None, *, stones=7, seam=0):
    """Vault ring made of individually cut wedges in a vertical plane."""
    x,y,z = origin
    for sign in (-1,1):
        for i in range(stones):
            k1 = (i+seam)/stones
            k2 = (i+1-seam)/stones
            rim = [sea_halfarc(rad,rise,t) for rad,rise,t in
                   ((r,h,k1),(r+edge,h+edge,k1),(r+edge,h+edge,k2),(r,h,k2))]
            if sign < 0:
                rim.reverse()
            def end(delta):
                return [(x+sign*a,y+b,z+delta) for a,b in rim]
            back,front=end(-depth*.5),end(depth*.5)
            if seam:
                m.hull(back,front,coat)
            else:
                # The two radial faces inside a continuous course coincide.
                # Only expose the bottom cut at the foot of each half arch.
                m.close(back[::-1],coat)
                m.close(front,coat)
                edges=(0,2,1 if sign>0 else 3) if i==0 else (0,2)
                for k in edges:
                    m.skin((back[k-1],back[k],front[k],front[k-1]),coat)


def sea_pin(m, x,y,z, r,h, drift, coat=None):
    """Battered square pin with a wind-broken peak."""
    m.block((x,y+.255*h,z),(r,.51*h,r),coat,taper=.77,shift=(drift*.14,0))
    m.block((x+.14*drift,y+.52*h,z),(r,.062*h,r),coat,taper=.8)
    m.block((x+.14*drift,y+.77*h,z),(.78*r,.46*h,.78*r),coat,taper=.05,
            shift=(drift*.86,.11*r))


def sea_fork(m):
    # A traffic arch at the foot of the tower, then a second, empty span for
    # the hanging oculus. The far cliff remains visible through the south face.
    for sign in (-1,1):
        x=sign*9.6
        m.block((x,14.4,0),(8.2,28.8,14.6),taper=.75,shift=(-1.8*sign,0))
        m.block((x-sign*1.6,29.3,0),(7.7,1.3,12.4),taper=.85)
        m.block((x-sign*1.8,34.4,0),(5.5,9.5,9.5),taper=.78)
        for z in (-5.85,5.85):
            m.block((x+3.46*sign,9.1,z),(5.2,18.2,6.1),taper=.48,shift=(-2.2*sign,0))
            m.block((x+1.26*sign,19.7,z),(2.5,3.8,2.7),taper=.6,shift=(-.8*sign,0))
            sea_pin(m,x+.8*sign,21,z,1.4,8.4,.45)
            m.block((sign*7.2,24.5,z),(1.6,20,1.76),taper=.83)
            sea_pin(m,sign*7.2,34.5,z,1.8,11,.96)
        for dx in (-2.15,0,2.15):
            m.block((x+dx,18.6,6.9),(1.1,19.5,1.36),taper=.38,shift=(-1.6*sign,-1.44))
        # High open parapet ending in unequal fins.
        xi = sign*10.1
        sea_pin(m,xi,31.1,1,2.16,15+2*sign,1.87)
        for j in range(3):
            sea_pin(m,xi+.17*sign,30,4.7-4.9*j,1.11,9+4*j-1.6*sign,1.62)
    for y,span,rise,edge,depth in ((9,5.3,7.8,3.5,11.8),(9,5,8,1.16,12.3),
                                     (18.7,5.43,7.6,2.2,8.9),(35,5.79,10.1,3.4,6.4),
                                     (35,5.58,10,1.42,7.86),(35,5.32,9.9,.61,8.28)):
        sea_arch(m,(0,y,0),span,rise,edge,depth,stones=7)
    for z in (-3.81,3.81):
        m.ring((0,35.35,z),5.58,5.58,.65,n=32,sides=6)
        for sign in (-1,1):
            m.ring((sign*3.4,29,z),1.44,1.44,.32,n=12,sides=4)
            m.bar((sign*5.5,25,z),(0,30,z),.61,.66)
    # The central shaft rises over the empty ring. Its top is visibly forked.
    m.block((0,47.7,0),(7.8,3.9,6.6),taper=.68)
    m.block((0,49.94,0),(6,1,5.78),taper=.84)
    for sign in (-1,1):
        x=2.1*sign
        m.block((x,53,0),(1.67,6.8,4.75),taper=.71,shift=(1.03,0))
        sea_pin(m,x+1.03,56.2,0,1.71,7+2.42*sign,2.17)
        for z in (-1.9,1.9):
            sea_pin(m,x+1,54.1,z,.8,4.46+1.11*sign,.89)


def sea_iris(m):
    # The gate's eye has no glass. A set of split copper rings braces the hole.
    for z in (-4.2,4.2):
        m.ring((0,35.35,z),4.99,4.99,.23,'verdigris',n=32,sides=5)
        m.ring((0,35.35,z),3.82,3.82,.18,'verdigris',n=32,sides=5)
        for j in range(12):
            a=tau*j/12
            m.ring((4.41*sin(a),35.35+4.41*cos(a),z),.53,.53,.13,'iron',n=8,sides=4)
    for sign in (-1,1):
        for z in (-1.8,1.8):
            m.bar((9.6*sign,39,z),(2.1*sign,47,z*.41),.47,.54,'verdigris')
        for dx in (-2.1,.1,2.3):
            m.block((sign*(9+dx),21,6.49),(.85,9,1.2),'hollow',taper=.84,
                    shift=(-1.0*sign,-1.16))
        m.bar((sign*2,50,0),(3+2*sign,63+2*sign,0),.46,.46,'iron')
    m.bar((-3.44,47,3.47),(3.44,47,3.47),.46,.71,'verdigris')
    m.bar((.1,46,3.7),(.1,39,3.7),.28,.37,'iron')


def sea_keep(m, height, radius, count):
    """Two battered stories with projecting masonry hoardings."""
    h,r = height,radius
    n=count*2
    m.drum((0,0,0),[(0,r*1.32),(.23*h,r),(.63*h,.95*r),
           (.64*h,1.05*r),(.67*h,1.03*r),(.685*h,.9*r),(.91*h,.85*r),
           (.95*h,1.03*r),(.98*h,1.03*r),(h,1.06*r)],n,angle=pi/n)
    for i in range(count):
        a=tau*i/count
        wall=m.frame((0,0,0),a)
        wall.block((0,h*.24,r*1.2),(.36*r,.48*h,.74*r),taper=.54,shift=(0,-r*.17))
        wall.block((0,h*.49,r*1.04),(.22*r,.04*h,.46*r),taper=.65)
        wall.block((0,h*.73,r*.96),(.129*r,.45*h,.24*r),taper=.7,shift=(0,-.077*r))
        wall.block((0,h*.931,r),(.218*r,.076*h,.169*r),taper=1.38)
        sea_pin(wall,0,h*.977,r*.96,.186*r,5+.89*sin(a*3),.12)


def sea_chisel(m, height, radius, count, peak):
    """The slate roof breaks twice and pulls to leeward at its ridge."""
    h,r = height,radius
    n=count*2
    prev=None
    for k,j in ((-.02,.94),(0,1.04),(.073,.94),(.102,.83),(.78,.28),(.8,.3),(.93,.14),(1,.015)):
        rim=[(r*(.39*k*k+j*sin(pi/n+tau*i/n)),
              h+k*peak,r*j*cos(pi/n+tau*i/n)) for i in range(n)]
        if prev is not None:
            m.between(prev,rim,'slate' if k in (.073,.78,.93) else 'verdigris')
        prev = rim
    m.pipe([(.377*r,h+.87*peak,0),(.39*r,h+1.16*peak,0)],[.046*r,.012*r],'iron')
    for i in range(count):
        a=tau*i/count
        wall=m.frame((0,0,0),a+pi/count)
        for x in (-.122*r,.122*r):
            wall.block((x,.797*h,.861*r),(.158*r,.158*h,.07*r),'hollow',taper=.69)
            wall.bar((x,.709*h,.895*r),(x,.869*h,.895*r),.08,.076,'verdigris')
        m.pipe([(r*.87*sin(a),h+.06*peak,r*.87*cos(a)),
                (r*(.27+.29*sin(a)),h+.786*peak,r*.29*cos(a)),
                (.39*r,h+peak,0)],[.117,.089,.056],'iron',sides=4,lids=False)


def sea_bastion(m):
    """A low stepped curtain and an arcade crossing the sluices."""
    for side in (-1,1):
        wall=m.frame((0,0,0),0 if side>0 else pi)
        for i in range(3):
            x=16+i*10
            ht=18-3*i
            wall.block((x,ht/2,0),(10.2,ht,9.3),taper=.94)
            wall.block((x,ht,0),(10.9,.93,10.4),taper=1.04)
            for k in (-1,0,1):
                wall.block((x+3*k,ht+1.16,4.36),(1.34,1.8,1.38))
                wall.block((x+3*k,ht+1.16,-4.36),(1.34,1.8,1.38))
            wall.block((x,ht*.31,5),(2.14,ht*.7,6.3),taper=.54,shift=(0,-.5))
    for sign in (-1,1):
        m.block((sign*9.73,5.2,0),(3.34,10.4,8.6),taper=.83)
    sea_arch(m,(0,8.3,0),8.56,10.3,2.8,7.5)
    sea_arch(m,(0,8.3,0),8.1,10.1,1,8.3)


def sea_rock(m, key, w,h,d, lean, outer):
    """Bent columns cleave along sloping beds. Irregular scree fills the toe."""
    rng=Random(key)
    shelf=Random(key+1137)
    def cleave(x,z,base,top,a,b,dx,dz,sides):
        rays=[]
        for i in range(sides):
            ang=tau*(i+rng.uniform(-.255,.255))/sides
            scale=rng.uniform(.867,1.067)
            rays.append((a*sin(ang)*scale,b*cos(ang)*scale,rng.uniform(-.055,.046)))
        prev=None
        for height,radius in ((0,1.33),(.27,1.13),(.668,.93),(.84,.898),(.934,.886),(1,.69)):
            rim=[]
            for u,v,crack in rays:
                shift=height+crack
                s=(radius+rng.uniform(-.047,.048))
                rim.append((x+u*s+dx*shift,
                            base+(top-base)*shift+.116*u-.22*v,
                            z+v*s+dz*shift))
            # Keep the same random cuts all the way up the column.
            # The low scree has fewer facets and the offshore version saves
            # two more bands below the skyline.
            if (outer or sides==5) and height in (.27,.84):
                continue
            if prev:
                m.between(prev,rim)
            prev=rim
        centre=(x+dx, top+.041*(top-base), z+dz)
        for i in range(sides):
            m.skin((centre,rim[i-1],rim[i]))
        # Bedding planes split off flakes of slate, leaving shadowed notches
        # under the crest and a rough, fragmented wash line.
        if sides==7 and not outer:
            for j in (0,2,5):
                x0,y0,z0=rim[j]
                x1,y1,z1=rim[j+1]
                width=((x1-x0)**2+(z1-z0)**2)**.5
                if width<.23:
                    continue
                nx=(z0-z1)/width
                nz=(x1-x0)/width
                extent=min(.53,width*.34)
                left=shelf.uniform(-.137,.22)
                right=shelf.uniform(.39,1.124)
                def point(t,k,out):
                    over=extent*out
                    return (x0+t*(x1-x0)-k*dx+over*nx,
                            y0+t*(y1-y0)-k*(top-base),
                            z0+t*(z1-z0)-k*dz+over*nz)
                for k,rise in ((.049,.276),(.463,.198)):
                    up=(point(left,k,1.213),point(right,k+.037,1.108),
                        point(right,k+.092,-.869),point(left,k+.087,-.907))
                    low=(point(left-.18,k+rise,.928),point(right+.106,k+rise+.073,1.391),
                         point(right+.166,k+rise+.083,-.964),point(left,k+rise,-.961))
                    m.hull(low,up)
    cleave(0,0,-.17*h,.86*h,.43*w,.43*d,lean*.41,0,13)
    for i in range(17):
        angle=i*tau/17
        x = w*.323*sin(angle)
        z = d*.341*cos(angle)
        height = rng.uniform(.536,.978)*h-.26*z
        cleave(x,z,-.11*h,height,w*rng.uniform(.049,.139),d*rng.uniform(.08,.168),
               lean*.83-.135*x+rng.uniform(-.02,.024)*w,-.132*z,7)
    if outer:
        return
    for i in range(27):
        ang=tau*i/27
        x,z=.466*w*sin(ang),.46*d*cos(ang)
        cleave(x,z,-.147*h,rng.uniform(.075,.449)*h,rng.uniform(.037,.10)*w,
               rng.uniform(.047,.105)*d,lean*.31-x*.084,-z*.156,5)


def sea_headland(yard, at, variant, yaw=0, *, outer=False):
    sizes = ((54,27,46,7.5),(24,17,28,5),(17,12,22,3.6),(10,9,8,2.6),
             (39,42,45,11),(28,8.4,16,5.2))
    code=('offshore_' if outer else 'headland_')+str(variant)
    yard.set(code,'shale',at,sea_rock,123+variant,*sizes[variant],outer,yaw=yaw)


SEA_TOWERS=((24,4.6,7,13),(34,6.3,8,17),(17,3.7,6,9.4),(20,6.1,8,6.2))


def sea_turret(yard, at, form, yaw=0):
    h,r,count,peak=SEA_TOWERS[form]
    yard.set('keep_'+str(form),'lime',at,sea_keep,h,r,count,yaw=yaw)
    yard.set('tipped_'+str(form),'wreck',at,sea_chisel,h,r,count,peak,yaw=yaw)


def sea_watch(m,slate):
    """The six distant towers share a single skyline for each material."""
    if slate:
        sea_iris(m)
    else:
        sea_fork(m)
        sea_bastion(m.frame((0,-5,13)))
    for x,y,z,form,turn in ((-31,-8,8,1,-.28),(-20,-2,11,0,0),
                            (27,-6,9,2,.34),(40,-7,4,0,.26),
                            (18,-6,-2,3,.1),(-44,-11,-13,2,.11)):
        local=m.frame((x,y,z),turn)
        h,r,n,peak=SEA_TOWERS[form]
        if slate:
            sea_chisel(local,h,r,n,peak)
        else:
            sea_keep(local,h,r,n)


def sea_distant(yard, position):
    """A single silhouette shared by the coast, gate court and inverted dock."""
    x,y,z=position
    yard.set('distant_watch','lime',position,sea_watch,False)
    yard.set('distant_roofs','wreck',position,sea_watch,True)
    for dx,d,k,turn in ((2,0,0,.07),(-34,4,0,-.19),(33,-5,0,.37),
                        (-63,-20,1,.61),(44,17,2,-.89)):
        sea_headland(yard,(x+dx,y-14,z+d),k,turn,outer=True)
