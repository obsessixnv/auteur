"""Glacial cirque, folded rock, meltwater and three distances of firs."""
from math import sin, cos, pi, tau, radians
from random import Random
from workshop import N, SEED, Mesh, Bench, save, add, sub, norm, cross, turn_y


def height(profile,degrees):
    for (a,y),(b,h) in zip(profile,profile[1:]):
        if degrees<=b:
            return y+(h-y)*(degrees-a)/(b-a)
    return profile[-1][1]


def asset(w,m,name,finish,description):
    bounds=[(min(v),max(v)) for v in zip(*m.positions)]
    origin=tuple(.5*(a+b) for a,b in bounds)
    span=tuple(max(.02,b-a) for a,b in bounds)
    m.positions=[sub(p,origin) for p in m.positions]
    save(m,name,finish,description)
    w.body(origin,span,model=name)


def band(w,name,profile,radius,depth,sections,cols,rows,scale,snow):
    # The ridgeline is an arc above the valley, in degrees. Project
    # a chain of fluted buttresses down the slope. Adjacent chunks
    # share every point along their boundary.
    rng=Random(SEED+radius)
    points=[]
    for i in range(cols*sections+1):
        a=-92+165*i/(cols*sections)
        angle=radians(a)
        u=angle/tau
        top=height(profile,a)
        top+=scale*(N(u,.3,147,10)+.47*sin(175*angle)+.44*sin(331*angle))
        rib=3.2*sin(17*angle)+1.7*sin(47*angle)+.65*sin(121*angle)
        line=[]
        for j in range(rows+1):
            t=j/rows
            v=t+.025*N(u,t,127,7)
            wave=N(u,t,31,7)+.73*N(u,t,116,8)
            shear=angle+.08*t*sin(7*angle)+.009*wave+.046*t*sin(4*angle+1)
            y=top*(1.-t)-24*t+scale*wave+.37*scale*rng.uniform(-1.,1.)
            rock=N(u+.017*t,t,218,14)+.46*N(u,t,71,16)
            r=radius-depth*t+scale*(rib*(1.-.67*t)+2.15*wave-3.4*sin(7*angle+v)
                                    +rock*1.06+.47*rng.uniform(-1.,1.))
            p=(r*sin(shear),y,8.-r*cos(shear))
            line.append((p,(angle*radius/21,t)))
        points.append(line)
    for section in range(sections):
        m=Mesh()
        for i in range(section*cols,(section+1)*cols):
            for j in range(rows):
                a,b=points[i][j:j+2]
                d,c=points[i+1][j:j+2]
                for tri in ((a,b,d),(d,b,c)):
                    p=[v[0] for v in tri]
                    x,y,z=p[0]
                    normal=norm(cross(sub(p[1],p[0]),sub(p[2],p[0])))
                    # Wind-scoured spines, snow in the gullies and ice
                    # wherever the snowfield breaks against darker rock.
                    ledge=normal[1]*10-abs(normal[0])*.65
                    line=snow+scale*(2.15*sin(x*.31)+2.6*sin(z*.44)+rng.uniform(-1.3,1.3))
                    tile=3 if snow>60 else 0
                    if snow<60 and y<5.7+1.9*sin(.4*x)+scale*normal[1]*3.:
                        tile=3
                    if y+ledge>line or (y>line-10 and normal[1]>.61):
                        tile=1 if y+ledge>line+2.35*scale else 2
                    uv=[(s,(tile+.025+.95*t)/4) for _,(s,t) in tri]
                    m.face(p,uv)
        asset(w,m,f"{name}-{section}","massif","carved radial slope of "+name)
    return points


def conifer(name,h,shade,snow,levels,sides):
    """The trunk and every spray meet at real welded vertices."""
    rnd=Random(SEED+round(h*100))
    m=Mesh()
    def leaf(pigment,pts):
        u=rnd.random()
        uv=[(u,.054),(u+.15,.276),(u+.37,.071)]
        uv=[(x,y+pigment/3) for x,y in uv]
        m.face(pts,uv)
        m.face(pts[::-1],uv[::-1])
    lean=rnd.uniform(-.041,.041)
    spine=[(0,0,0)]
    for k in range(levels+1):
        t=k/levels
        y=h*(.137+.84*t)
        spine.append((lean*y,y,0.))
    for k,(root,crown) in enumerate(zip(spine,spine[1:])):
        t=k/levels
        r=h*(.24*(1-t)**.82+.009)
        # A continuous stem runs from the roots into the highest spray.
        thick=h*(.011-.009*t)
        for x,z in [(thick,0),(0,thick)]:
            p=add(root,(x,0,z))
            q=add(crown,(x,0,z))
            leaf(0,(root,p,q))
            leaf(0,(q,crown,root))
            pp=add(root,(-x,0,-z))
            qq=add(crown,(-x,0,-z))
            leaf(0,(root,qq,pp))
            leaf(0,(qq,root,crown))
        # Radial blades carry needles on both sides. A lower spray
        # and a raised tip produce the saw-tooth silhouette.
        for j in range(sides):
            if j>0 and k>0 and rnd.random()<.135:
                continue
            phi=j*tau/sides+k*2.39+rnd.uniform(-.21,.21)
            c,s=cos(phi),sin(phi)
            span=r*rnd.uniform(.66,1.16)
            def p(d,dx,dy):
                return add(crown,(span*(d*c-dx*s),dy*span,span*(d*s+dx*c)))
            dy=rnd.uniform(-.54,-.19)+.17*t
            ridge=p(.59,0,dy*.5)
            tip=p(1.,0,dy+.09)
            for side in (-1,1):
                edge=p(.66,.34*side,dy-.22)
                cap=2 if rnd.random()<snow else shade
                leaf(cap,(crown,ridge,edge))
                leaf(cap,(ridge,tip,edge))
                if levels<10:
                    continue
                foot=p(.87,.194*side,dy-.12)
                for join,d in [(ridge,.71),(edge,.77),(tip,1.)]:
                    b=(d-.51)*2
                    dx=.37*side*(1.3-b)
                    low=p(d+.026,dx,dy-.52)
                    high=p(d-.1,dx*.74,dy-.19)
                    leaf(shade,(join,high,low))
                    leaf(shade,(high,low,p(d+.12,dx,dy-.4)))
                leaf(shade,(ridge,foot,p(.89,.16*side,dy-.34)))
                if levels>19:
                    leaf(shade,(ridge,edge,p(.45,.17*side,dy-.37)))
                    leaf(shade,(foot,tip,p(1.05,.11*side,dy-.25)))
    save(m,name,"trees",f"{h:g} m {name} with tiered needle sprays")


def grove(w,points,count,start,end,names):
    rnd=Random(SEED+count)
    occupied=set()
    for _ in range(count):
        i=rnd.randrange(1,len(points)-1)
        j=rnd.randrange(start,end)
        x,y,z=points[i][j][0]
        if y<-14 or (i,j) in occupied or y>1.8:
            continue
        # Reserve a shelf at least as broad as the tree's roots.
        if abs(points[i+1][j][0][1]-points[i-1][j][0][1])>1.84:
            continue
        occupied.add((i,j))
        tree,h=rnd.choice(names)
        tint=rnd.choice(("FFF6E5","CEECEC","CCCDDF","FAEEDA","93BFCE"))
        w.body((x,y-.068*h,z),(.11*h,h,.11*h),tint,turn_y(rnd.uniform(0,tau)),tree)


def headland(w,name,x,z,y,width):
    # Tie the two nearest trees to actual spurs of stone, one on
    # either side of the viaduct. The feet extend below lake level.
    rnd=Random(SEED+round(x*100))
    m=Mesh()
    rows=[]
    for depth,f in [(0,.18),(.4,.36),(1.2,.69),(2.6,.81),(9,.95),(24,1.2)]:
        row=[]
        for i in range(13):
            slope=i*tau/13
            r=width*f*rnd.uniform(.79,1.23)
            row.append((x+r*cos(slope),y-depth+rnd.uniform(-.24,.24),z+r*sin(slope)*.63))
        rows.append(row)
    for i in range(13):
        m.face([(x,y, z),rows[0][i],rows[0][i-1]],[(.0,.07),(.09,.04),(.11,.12)])
        for a,b in zip(rows,rows[1:]):
            for f in [(a[i-1],a[i],b[i]),(b[i],b[i-1],a[i-1])]:
                m.face(f,[(.01,.16),(.12,.07),(.117,.185)])
    asset(w,m,name,"massif","talus spur underneath near trees")


def valley():
    w=Bench()
    band(w,"ice",
         [(-92,24),(-68,21),(-64,23),(-57,39),(-55,37),(-53,42),(-48,28),
          (-42,22),(-35,28),(-30,18),(-27,24),(-25,22),(-18,37),(-16,36),
          (-11,25),(-9,27),(-6,23),(2,19),(11,27),(13,24),(16,30),(25,16),
          (31,20),(35,18),(43,27),(48,24),(55,18),(63,29),(73,24)],
         116,43,5,106,29,1.59,19.)
    rock=band(w,"ridge",
         [(-92,16),(-68,5),(-56,-6),(-52,-1),(-46,3),(-41,2),(-34,10),
          (-27,3),(-19,-8),(-12,-7),(-1,5),(1,7),(9,1),(15,-4),(22,-6),
          (27,-1),(39,-9),(46,-3),(52,5),(67,7),(73,17)],
         66,28,3,111,17,1.09,12.)
    banks=band(w,"spur",
         [(-92,-8),(-77,-3),(-65,-8),(-54,-5),(-45,0),(-35,-5),
          (-25,-13),(-14,-10),(-8,-8),(1,-3),(7,-7),(18,-9),(33,-14),
          (44,-8),(57,-6),(73,-4)],
         37,15,2,91,14,.66,99.)

    conifer("pine",4.55,0,0.,7,5)
    conifer("snowpine",3.17,0,.51,8,6)
    conifer("fir",8.6,0,0.,17,7)
    conifer("larch",6.53,1,0.,15,7)
    conifer("spray",12.12,0,0.,22,7)
    grove(w,rock,206,1,7,[("pine",4.55),("snowpine",3.17)])
    grove(w,banks,175,0,6,[("pine",4.55),("pine",4.55),("snowpine",3.17),
                           ("fir",8.6),("larch",6.53)])

    for i,(x,z,y,r,name) in enumerate([
            (-19.,3,-11.,4.7,"spray"),(-25.,-6.,-9.,5.4,"fir"),
            (-17.,-11.,-8.,6.5,"larch"),(-1.,-9.,-9.,5.7,"fir"),
            (22.,-8.,-6.,6.7,"larch"),(17.,4.,-7.,5.3,"spray")]):
        headland(w,f"crag-{i}",x,z,y,r)
        w.body((x,y-.197,z),(.65,10,.65),None,turn_y(i*.83),name)
        w.body((x-.92,y-.99,z+.284),(.58,5,.58),None,turn_y(i+.3),"pine")
        w.body((x+.85,y-1.09,z-.29),(.58,5,.58),None,turn_y(i+.7),"snowpine")

    # The deepest part of the valley is a lake of green meltwater.
    w.plank((0,-13.54,-35.),(98.,1.24,98.),"water",bevel=0)
