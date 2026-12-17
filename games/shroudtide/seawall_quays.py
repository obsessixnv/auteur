"""Cut stone courses and pegged decks. Heights share the gameplay survey."""
from math import cos, pi, sin, sqrt, tau
from random import Random


# Good beds in the six courses of our sandstone sheet, in scan pixels.
SEA_BEDS = ((9,574,0),(604,959,0),(3,207,1),(225,473,1),(497,819,1),
            (851,1022,1),(7,300,2),(324,608,2),(634,1006,2),(156,779,3),
            (816,1018,3),(6,217,4),(246,563,4),(608,964,4),(32,360,5),
            (392,766,5),(795,1020,5))
SEA_BOARDS = ('spar','rib','board','strake','keel','stave')


def sea_bed(dice, wide=False):
    """Select a bed of suitable aspect and vary the cut inside it."""
    u,v,j=dice.choice(SEA_BEDS if not wide else SEA_BEDS[0::3])
    lo = u+dice.uniform(0,.134)*(v-u)
    hi = v-dice.uniform(0,.135)*(v-u)
    top = 171*j+dice.uniform(11,26)
    bottom = 171*j+dice.uniform(145,157)
    if dice.getrandbits(1):
        lo,hi=hi,lo
    if dice.getrandbits(1):
        top,bottom=bottom,top
    return lo/1024,hi/1024,top/1024,bottom/1024


def sea_paver(m,dice,corners,bed,fall=.038,damage=.12):
    """A clipped plan bevels down into the mortar. The top keeps its full scan."""
    left,right,top,bottom=bed
    raw=((left,bottom),(right,bottom),(right,top),(left,top))
    rim=[]
    guide=[]
    def point(a,b,t):
        return tuple(j+t*(k-j) for j,k in zip(a,b))
    for j in range(4):
        chip=dice.random()<damage
        if chip:
            before=dice.uniform(.035,.118)
            after=dice.uniform(.021,.097)
            rim.append(point(corners[j],corners[j-1],before))
            guide.append(point(raw[j],raw[j-1],before))
            rim.append(point(corners[j],corners[(j+1)%4],after))
            guide.append(point(raw[j],raw[(j+1)%4],after))
        else:
            rim.append(corners[j])
            guide.append(raw[j])
    mid=tuple(sum(row)*.25 for row in zip(*corners))
    # Windward edges chip at an angle to the bed. The fracture reaches
    # through the shoulder and runs a short distance across the face.
    if dice.random()<min(.582,1.71*damage):
        target=dice.randrange(len(rim))
        edge=tuple(rim[target][j]-rim[target-1][j] for j in range(3))
        if edge[0]*edge[0]+edge[2]*edge[2]>.117:
            t=dice.uniform(.204,.73)
            a,b=rim[target-1],rim[target]
            u,v=guide[target-1],guide[target]
            uvcentre=((left+right)*.5,(top+bottom)*.5)
            scar=dice.uniform(.063,.218)
            for k,depth in ((t+.15,.011),(t+.026,scar),(t-.087,.018)):
                p=point(point(a,b,k),mid,depth)
                rim.insert(target,(p[0],p[1]-depth*.087,p[2]))
                guide.insert(target,point(point(u,v,k),uvcentre,depth))
    lip=[]
    lower=[]
    for p in rim:
        lip.append(point(p,mid,dice.uniform(.006,.038)))
        lower.append((p[0],p[1]-fall,p[2]))
    m.between(lower,lip)
    centre=(mid[0],mid[1]+dice.uniform(-.002,.011),mid[2])
    midtex=((left+right)*.5,(top+bottom)*.5)
    for j in range(len(rim)):
        m.skin((centre,lip[j-1],lip[j]),uv=(midtex,guide[j-1],guide[j]))


def sea_span(dice,length,mean,irregular=.135):
    n=max(1,round(length/mean))
    step=length/n
    last=-length*.5
    for i in range(1,n+1):
        end=length*.5 if i==n else step*(i+dice.uniform(-irregular,irregular))-length*.5
        yield last,end
        last=end


def sea_foot(m,width,depth,grade,y,style):
    # Side faces go down to the tide rather than ending at a floating slab.
    corners=((-width/2,depth/2),(width/2,depth/2),
             (width/2,-depth/2),(-width/2,-depth/2))
    def ring(rise,delta=0):
        return [(x+(-1 if x<0 else 1)*delta,grade*z+rise,z+(-1 if z<0 else 1)*delta)
                for x,z in corners]
    if style=='deck':
        m.hull(ring(-.298),ring(-.086),'tar')
        return
    top=.078 if style=='steps' else .034
    bottom=[(x,-y-2.2,z) for x,z in corners]
    previous=bottom
    for band,outset in ((-3.1,-.24),(-1.22,-.24),(-.83,0),(-.74,.087),(-.63,.068),
                        (-.61,.011),(-.21,.011),(-.178,.046),(-top,.046)):
        row=ring(band,outset)
        m.between(previous,row)
        previous=row
    m.close(previous)


def sea_pave(m,w,d,slope,y,style,key):
    dice=Random(47191+key)
    sea_foot(m,w,d,slope,y,style)
    step=style=='steps'
    # Broader stones in the courts, small quarry setts on the steep runs.
    density=max(1,sqrt(w*d/1080))
    course=.49 if step else (.699 if style=='quay' else .947)*density
    for i,(z0,z1) in enumerate(sea_span(dice,d,course,.062 if step else .136)):
        width=(1.577+.284*sin(.81*i))*density
        if step:
            width=1.96+.36*sin(i*1.41)
        for x0,x1 in sea_span(dice,w,width,.282):
            # Seams follow the survey even on a slope. A tread rounds into
            # the incline over its full depth to keep contacts close to grade.
            shift=dice.uniform(-.011,.007)+.006*sin(x0*1.893+z0*.46)
            nose=min(.043,abs(slope)*(z1-z0)*.49) if step else 0
            corners=[]
            for x,z in ((x0,z1),(x1,z1),(x1,z0),(x0,z0)):
                a=x+dice.uniform(.002,.024)*(1 if x==x0 else -1)
                b=z+dice.uniform(.002,.021)*(1 if z==z0 else -1)
                rise=(nose if (z==z1)==(slope<0) else -nose)
                corners.append((a,slope*b+rise+shift+dice.uniform(-.004,.003),b))
            sea_paver(m,dice,corners,sea_bed(dice,step),.136 if step else .055,
                      .376 if style=='quay' else .273)


def sea_strip(m,dice,x0,x1,z0,z1,slope,wood,detail):
    """Split grain and the narrow tarred ledge under a broken plank."""
    level=dice.uniform(-.009,.008)
    lean=dice.uniform(-.007,.007)
    btm,top=dice.uniform(.68,.982),dice.uniform(.009,.293)
    if dice.getrandbits(1):
        btm,top=top,btm
    turn=dice.getrandbits(1)
    g=1 if turn else -1
    n=2 if detail=='landing' else max(2,round((z1-z0)/.68)) if detail else 1
    left=dice.randrange(2)
    ha=dice.uniform(.006,.078) if detail else .014
    hb=dice.uniform(.006,.063) if detail else .012
    rows=[]
    for j in range(n+1):
        t=j/n
        z=z0+.015+(z1-z0-.03)*t
        row=[]
        for side in (-1,1):
            x=(x0 if side<0 else x1)-side*dice.uniform(.003,.011)
            r=dice.random()
            if detail and r<.149:
                x-=side*(.028+.07*r)
            u=z+(ha if side==g and j==0 else 0)-(hb if side==-g and j==n else 0)
            h=u*slope+level-lean*side+dice.uniform(-.004,.003)
            lip=dice.uniform(.0003,.0025)
            row.extend([((x-side*lip,h,u),(x,h-.019,u),(x,h-.098,u))])
        rows.append(row)
    for j in range(n):
        low,high=rows[j],rows[j+1]
        a=top+(btm-top)*j/n
        b=top+(btm-top)*(j+1)/n
        t1,t2=(0,1) if turn else (1,0)
        m.skin((high[0][0],high[1][0],low[1][0],low[0][0]),wood,
               ((t1,b),(t2,b),(t2,a),(t1,a)))
        for i in range(2):
            for k in (0,1):
                rim=(high[i][k],low[i][k],low[i][k+1],high[i][k+1])
                m.skin(rim if i==0 else rim[::-1],'tar' if k else 'hollow')
    for s,row in enumerate((rows[0],rows[-1])):
        for j in range(2):
            rim=(row[0][j],row[1][j],row[1][j+1],row[0][j+1])
            m.skin(rim if s==0 else rim[::-1],'iron' if j==0 else 'tar')
    if detail and dice.random()<.66:
        for x,z,sign in ((x0+.067,z1-.137,1),(x1-.065,z0+.142,-1)):
            h=slope*z+level+lean*.53*sign
            m.drum((x,h,z),[(-.013,.018),(.004,.016)],5,'iron',angle=dice.random())
    if detail and dice.random()<.581:
        x=x0+(x1-x0)*dice.uniform(.203 if left else .211,.761)
        z=z1-.11 if dice.random()<.52 else z0+.11
        length=dice.uniform(.236,.826)*(1 if z<.5*(z0+z1) else -1)
        w=dice.uniform(.004,.013)
        h=level+.005+lean*(1-2*(x-x0)/(x1-x0))
        v=[(a,b*slope+h,b) for a,b in
           ((x-w,z),(x+w,z),(x+.013,z+.42*length),(x-.027,z+length),(x-.007,z+.5*length))]
        m.close(v if length<0 else v[::-1],'hollow')


def sea_deck(m,w,d,slope,y,style,key):
    """Battered oak, hand-clenched spikes and narrow seams with pitch below."""
    dice=Random(3401+key)
    sea_foot(m,w,d,slope,y,style)
    detail=key in (12*137,12*137+1)
    if not detail and w*d<293:
        detail='landing'
    for i,(x0,x1) in enumerate(sea_span(dice,w,.308 if detail else .28,.214)):
        length=dice.uniform(3.127,5.641)
        for z0,z1 in sea_span(dice,d,length,.332):
            wood=dice.choice(SEA_BOARDS)
            sea_strip(m,dice,x0,x1,z0,z1,slope,wood,detail)
    # Longitudinal runners and slightly projecting underside knees.
    for sign in (-1,1):
        x=sign*(w*.5-.25)
        for dx in (0,-.415*sign):
            m.bar((x+dx,-.38-slope*d*.5,-d*.5),(x+dx,-.38+slope*d*.5,d*.5),
                  .235,.287,'keel')
    for z0,z1 in sea_span(dice,d,2.38,.056):
        z=.57*z0+.43*z1
        m.bar((-w*.5-.233,z*slope-.64,z),(w*.5+.233,z*slope-.64,z),.291,.215,'spar')


def sea_polar(m):
    """A circular bed of radially cut voussoirs around the cistern's axis."""
    dice=Random(441001)
    m.drum((0,0,0),[(-34,19.1),(-6,19.1),(-3.75,19.9),(-3.57,20.47),
           (-2.85,20.42),(-2.16,19.97),(-.66,19.97),(-.4,20.57),(-.041,20.57)],96)
    m.drum((0,0,0),[(-.065,1.67),(-.005,1.61)],18)
    radial=(1.66,2.54,3.69,4.74,5.51,6.53,7.77,8.96,9.98,10.74,12.11,
            13.59,14.67,15.92,16.98,18.34,19.49,20.48)
    for i,(r0,r1) in enumerate(zip(radial,radial[1:])):
        count=max(12,6*round(tau*(r0+r1)*.5/9.3))
        for j in range(count):
            turn=(.5*(i%2)+j)/count
            a0=tau*turn+.008/r0
            a1=tau*(turn+1/count)-.008/r1
            gap=.041 if i in (0,4,9,13,16) else .006
            h=dice.uniform(-.007,.005)
            corners=[(r*sin(a),h,r*cos(a)) for a,r in
                     ((a0,r1-.006),(a1,r1-.006),(a1,r0+gap),(a0,r0+gap))]
            sea_paver(m,dice,corners,sea_bed(dice),.064,.126)


def sea_compass(m):
    """Flush copper bands mark the five sluice circuits on the cistern floor."""
    for r in (1.678,5.527,10.759,15.941,19.512):
        m.ring((0,-.028,0),r,r,.033,'verdigris',n=96,sides=5,tilt=pi*.5)
    for i in range(12):
        arm=m.frame((0,0,0),i*tau/12)
        length=2.78 if i%3==0 else 1.49
        for sign in (-1,1):
            arm.bar((0,.002,1.64),(sign*.317,.002,1.982),.023,.082,'brass')
            arm.bar((sign*.317,.002,1.982),(0,.002,1.64+length),.023,.082,'verdigris')
        arm.drum((0,.01,1.77),[(-.06,.091),(.002,.091),(.008,.066)],7,'iron')


def sea_floors(yard,layout,limit=None,offset=(0,0)):
    """The first few landings are also visible from the top of the cistern."""
    code=layout['level']
    for i,floor in enumerate(layout['floors'][:limit]):
        style=floor['style']
        if style=='arena':
            continue
        x=(floor['x0']+floor['x1'])*.5
        z=(floor['z0']+floor['z1'])*.5
        y=(floor['y0']+floor['y1'])*.5
        w=floor['x1']-floor['x0']
        d=floor['z1']-floor['z0']
        grade=(floor['y1']-floor['y0'])/d
        timber=style=='deck'
        yard.set(f'{code}_{style}_{i}','wreck' if timber else 'lime',(x+offset[0],y,z+offset[1]),
                 sea_deck if timber else sea_pave,w,d,grade,y,style,i+137*len(layout['floors']),
                 relief=.0023 if timber else .0048)
    if code=='crown':
        yard.set('widows_sound','lime',(0,30,-56),sea_polar,relief=.004)
        yard.set('sluice_lines','wreck',(0,30,-56),sea_compass)
