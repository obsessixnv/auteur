"""The ash causeway. The funeral procession stopped halfway to the city."""
from math import ceil, cos, sin, pi, tau
from random import Random

from keep_mesh import Mason, fleche
from keep_districts import boundary
from reliquaries import candle, ring
from workshop import art
from keep_march_elms import ironwood, pollard
from keep_march_vigils import carriage, detritus, pall, tablet


def bake(s,name,fn,*args):
    stem="keep_"+name
    if not (s.root/"models"/(stem+".gltf")).exists():
        m=fn(*args)
        m.export(name,"Vesper Keep, "+name.replace("_"," "))
    return stem


class Batter(Mason):
    """Build the coping at a constant distance above a sloping bed."""
    def __init__(self,fall,blocks=False):
        super().__init__(blocks)
        self.fall=fall

    def face(self,points,mat="stone",flip=False,normals=None,uvs=None):
        super().face([(x,y+self.fall*x,z) for x,y,z in points],mat,flip,normals,uvs)


def pier(width,slope):
    m=Batter(slope,True)
    m.box((0,-1.053,-.59),(width-.008,2.38,1.43))
    m.box((0,-1.916,-.578),(width-.012,.256,1.65))
    for sign in (-1,1):
        m.box(((.5*width-.282)*sign,-21.055,-.49),(.55,39.19,1.61))
        m.box(((.5*width-.388)*sign,-8.156,-.47),(.74,1.16,1.67))
    m.arch(0,-39,width*.5-.53,-8.7,-2.16,
           [(0,-1.39,'stone'),(0,.22,'lead'),(.123,.3,'stone'),(.451,.17,'stone')])
    return m


def coping(width,slope,style):
    m=Batter(slope)
    n=max(1,round(width/.78))
    rng=Random(238+style)
    step=width/n
    for i in range(n):
        x=-width*.5+step*(.5+i)
        m.box((x,.198,-.212),(step-.016,.232,.687),'moss' if i%3==0 else 'shadow')
        m.box((x,.331,-.194),(step-.01,.076,.731),'stone' if i%2 else 'lead')
    for y,h,d in ((-.37,.194,.832),(-.21,.1,.76),(.008,.113,.84)):
        m.box((0,y,-.261),(width-.002,h,d),'shadow' if y<0 else 'stone')
    if style==2:
        for i in range(n):
            x=-width*.5+step*(.5+i)
            if i%4!=3:
                m.box((x,.606,-.255),(step-.012,.573,.564),'shadow')
                m.box((x,.918,-.269),(step-.016,.134,.662),'stone')
                m.box((x,.995,-.253),(step-.039,.062,.589),'moss')
                m.arch(x,.4,.144,.579,.841,[(0,.04,'lead'),(.032,.086,'iron'),
                  (.078,.07,'shadow'),(.097,.024,'ivory')],5)
                m.pane(x,.031,.391,.139,.584,.824,'black',6)
        return m
    count=max(1,round(width/.234))
    gap=width/count
    # The outer handrail slumps where the procession's cart broke through.
    damaged=style==1
    for i in range(count):
        x=-width*.5+gap*(.5+i)
        if damaged and .27*count<i<.72*count:
            if i%3:
                continue
            p=(x,.348,-.215)
            m.pipe(p,(x-.089,.543,-.416),.028,'iron',6)
            continue
        top=1.199+(.238 if i%5==0 else .044*sin(i*1.651))
        if damaged:
            top-=.41*sin(pi*i/count)**2
        m.lathe(x,-.183,[(.279,.044,'shadow'),(.443,.048,'iron'),(.532,.021,'lead'),
                (top-.168,.028,'iron'),(top-.142,.041,'gold' if i%5==0 else 'lead'),
                (top-.101,.021,'iron'),(top-.06,.043,'lead'),(top+.098,.004,'iron')],5)
        if i%5==0:
            m.box((x,.381,-.154),(.116,.151,.093),'iron')
            for side in (-1,1):
                m.pipe((x,.431,-.207),(x+side*.189,.834,-.211),.018,'iron',6)
        elif not damaged and i%2 and i<count-1:
            m.pipe((x,.493,-.152),(x+gap,.831,-.16),.015,'iron',5)
            m.pipe((x+gap,.496,-.148),(x,.824,-.158),.015,'iron',5)
    for i in range(2 if damaged else 1):
        dx=width*(.23 if damaged else 1.)
        x=(width-dx)*(i-.5)
        m.box((x,.49,-.231),(dx,.055,.086),'iron')
        if damaged:
            m.span((x-.504*dx,.9+i*.12,-.175),
                   (x+.504*dx,1.02-i*.12,-.198),.092,.086,'lead')
        else:
            m.box((x,1.024,-.162),(dx,.056,.076),'iron')
    return m


def brazier():
    m=Mason()
    m.lathe(0,0,[(-.29,.387,'shadow'),(.411,.392,'stone'),(.58,.334,'shadow'),
        (.701,.383,'ivory'),(.889,.324,'stone'),(.939,.361,'lead'),(1.038,.311,'shadow'),
        (1.21,.21,'iron'),(1.442,.139,'lead'),(1.475,.16,'gold'),
        (2.711,.096,'iron'),(2.842,.117,'gold'),(2.91,.132,'iron'),(3.017,.098,'lead'),
        (3.156,.116,'iron'),(3.294,.014,'gold')],8)
    for i in range(4):
        with m.at(0,0,0,i*pi*.5):
            m.pipe((0,1.44,.14),(0,2.695,.091),.029,'lead',6)
            m.pipe((0,2.332,.079),(0,2.907,.333),.026,'iron',7,tip=.018)
            m.pipe((0,2.907,.333),(0,3.051,.174),.026,'lead',6,tip=.006)
            ring(m,0,1.211,.172,.143,'gold')
    for side in (-1,1):
        x=side*.528
        height=2.238 if side==1 else 2.419
        m.pipe((0,2.744,0),(x,2.982,0),.044,'iron',8)
        m.pipe((x,2.977,0),(x+.09*side,2.845,0),.048,'gold',6,tip=.009)
        m.pipe((x,2.958,0),(x,height+.25,0),.015,'iron',6)
        m.lathe(x,0,[(height-.381,.008,'gold'),(height-.336,.081,'iron'),
            (height-.309,.088,'lead'),(height-.201,.188,'iron'),
            (height-.179,.187,'gold'),(height+.126,.169,'ember'),
            (height+.171,.209,'lead'),(height+.185,.229,'gold'),
            (height+.227,.151,'iron'),(height+.297,.056,'lead')],6)
        for k in range(6):
            with m.at(x,height,0,k*tau/6):
                m.pipe((0,-.191,.164),(0,.155,.145),.015,'iron',5)
    return m


def curb_post():
    m=Mason()
    m.lathe(0,0,[(-.485,.351,'shadow'),(.341,.319,'moss'),(.404,.33,'ivory'),
                (.511,.236,'stone'),(1.067,.229,'shadow'),(1.144,.294,'stone'),
                (1.231,.315,'lead'),(1.296,.26,'shadow'),(1.416,.182,'lead')],6)
    fleche(m,0,1.404,0,.191,.817)
    return m


def surround(s,*,lit=True,skip=None,style=None,railing=None):
    """Split exposed edges at changes of grade. Keep connections open."""
    from lamplight import STREET_LAMP, GALLERY_LAMP
    emission,lamp=STREET_LAMP if s.index==0 else GALLERY_LAMP
    prefix,rail=railing or ("parapet_",coping)
    seq=0
    for axis,line,side,a,b in boundary(s):
        if skip and skip(axis,line,side,a,b):
            continue
        if not axis and line<0 and b>=-2.5 and a<=2.5:
            continue
        facing=side*pi*.5 if axis else (0 if side>0 else pi)
        tangent=-side if axis else side
        cuts=sorted({a,b}|{g[k] for g in s.ground for k in (axis,axis+2) if a<g[k]<b})
        def xyz(t):
            x,z=(line,t) if axis else (t,line)
            return x,s.elevation(x,z),z
        for lo,hi in zip(cuts,cuts[1:]):
            if hi-lo<.21:
                continue
            n=ceil((hi-lo)/7.6)
            width=(hi-lo)/n
            slope=round(tangent*(xyz(hi)[1]-xyz(lo)[1])/(hi-lo),6)
            code=str(round(width*1000))+"_"+str(round(slope*10000)).replace("-","s")
            for j in range(n):
                mid=lo+(j+.5)*width
                x,y,z=xyz(mid)
                seq+=1
                kind=(0,0,2,0,0,2,1)[seq%7] if style is None else style
                if width<1.6:
                    kind=2
                if width>1.82:
                    s.emit(bake(s,"ledge_"+code,pier,width,slope),(x,y,z),yaw=facing)
                s.emit(bake(s,prefix+code+"_"+str(kind),rail,width,slope,kind),
                       (x,y,z),yaw=facing)
                if width<2.8:
                    continue
                # Set each post back along its parapet. Where two runs
                # meet at right angles the lantern arms need room to turn.
                x,y,z=xyz(mid-.5*width+min(.38*width,1.87))
                x-=.221*sin(facing)
                z-=.221*cos(facing)
                if lit and seq%3==1:
                    s.emit(bake(s,"lamplighter",brazier),(x,y,z),yaw=facing,glow=emission)
                    s.emit(None,(x,y+2.251,z),size=(.02,.02,.02),
                           glow=(9,4,1,1),light=lamp)
                else:
                    s.emit(bake(s,"finial",curb_post),(x,y,z),yaw=facing)

def urns():
    """Sunken plots around the trunk with offerings tied to their headstones."""
    m=Mason()
    m.lathe(0,0,[(-.32,1.213,'moss'),(.13,1.218,'shadow'),(.2,1.104,'stone'),
            (.282,1.091,'lead'),(.315,.926,'shadow')],10)
    for i in range(7):
        a=tau*i/7
        with m.at(0,0,0,a):
            x=.134*sin(i)
            z=.846+.093*cos(i*4.321)
            h=.56+.197*sin(2.4*i)
            with m.at(x,.19,z,.417*sin(i*.972)):
                m.box((0,.5*h,0),(.424,h,.135),'moss')
                m.box((0,h,0),(.466,.081,.167),'stone')
                m.box((0,h*.53,.068),(.357,h*.72,.033),'shadow')
                m.box((0,h*.545,.092),(.043,h*.57,.031),'ivory')
                m.box((0,h*.659,.096),(.188,.039,.037),'lead')
                m.lathe(0,0,[(h,.161,'shadow'),(h+.118,.13,'stone'),
                           (h+.194,.025,'moss')],4)
            if i%2:
                candle(m,.234,.231,.717,.292)
                candle(m,.298,.188,.843,.19)
    return m


def bier():
    m=Mason()
    # Long tapering sides and a sloping lead lid.
    outline=[(-.292,-1.37),(.292,-1.37),(.537,.53),(.421,1.25),(-.421,1.25),(-.537,.53)]
    for i,(y,k,tone) in enumerate(((.042,1.,'shadow'),(.182,1.116,'stone'),(.223,1.04,'lead'),
            (.676,1.016,'moss'),(.736,1.12,'shadow'),(.807,1.084,'ivory'),(.928,.898,'stone'))):
        band=[(x*k,y,z*k) for x,z in outline]
        if i:
            for j in range(6):
                m.face([last[j-1],band[j-1],band[j],last[j]],tone)
        last=band
    for j in range(6):
        m.face([(0,.965,0),last[j],last[j-1]],'shadow')
    m.box((0,.97,-.03),(.084,.057,1.81),'gold')
    m.box((0,.977,.498),(.616,.068,.071),'lead')
    for s in (-1,1):
        m.pipe((s*.301,1.02,.52),(s*.289,1.014,.667),.016,'gold',5)
        for z in (-.68,.176,.936):
            x=s*(.492+.122*min(z,0))
            with m.at(x,.461,z,pi*.5*s):
                ring(m,0,0,.033,.125,'gold')
                m.box((0,.085,.043),(.073,.086,.117),'lead')
    for i in range(6):
        candle(m,.21*cos(i*2.4),.959,.86+.22*sin(i*2.4),.205+.095*cos(12*i),.032)
    return m


def weeds(seed):
    m=Mason()
    rng=Random(8302+seed*3)
    for i in range(63):
        x=rng.uniform(-1.877,1.877)
        z=rng.gauss(0,.35)
        a=rng.uniform(0,tau)
        stone=rng.uniform(.012,.153)
        with m.at(x,-.004,z,a):
            if i%4==0:
                m.lathe(0,0,[(-.074,stone,'black'),(.048,stone*.91,'shadow'),
                    (stone*.631+.053,stone*.556,'moss')],5)
            if i%3==0:
                for j in range(8):
                    h=rng.uniform(.08,.38)
                    blade=sin(j*3.14/5+i)
                    d=rng.uniform(-.177,.177)
                    m.face([(d,0,0),(d+.016,0,0),
                            (d+.098*blade+.055,h,.13*cos(j))],
                            'moss' if j%3 else 'shadow')
            else:
                r=rng.uniform(.017,.046)
                m.face([(-.08,.016,-r),(.014,.019,r),(.063,.033,.005),(.013,.039,-r*1.12)],
                       'moss' if i%7 else 'lead')
    return m


def rubble(seed):
    m=Mason()
    rng=Random(seed+5823)
    for i in range(58):
        with m.at(rng.uniform(-2.2,2.2),.006+rng.uniform(-.003,.014),rng.gauss(0,.77),rng.uniform(0,tau)):
            w=rng.uniform(.031,.297)
            h=w*rng.uniform(.27,.97)
            m.lathe(0,0,[(-.174,w*.87,'iron'),(.016,w,'shadow'),(h+.019,w*.661,
                ('lead','stone','shadow','moss','black')[i%5])],3+i%4)
    for n in range(6):
        x=rng.uniform(-1.86,1.77)
        z=rng.uniform(-.71,.54)
        m.span((x,.06,z),(x+rng.uniform(-.213,.483),rng.uniform(.127,.44),z+rng.uniform(.51,1.98)),
               .044,.087,'shadow')
    return m


def epitaph():
    m=Mason()
    m.box((0,-.12,0),(1.404,.57,.632),'shadow')
    m.box((0,.199,0),(1.219,.162,.52),'moss')
    m.box((0,.36,0),(1.028,.24,.482),'stone')
    m.box((0,1.09,0),(.949,1.382,.306),'moss')
    m.box((0,1.136,.16),(.725,1.16,.071),'shadow')
    m.arch(0,.413,.382,1.451,2.078,[(0,.153,'lead'),(0,.229,'gold'),(.085,.259,'ivory'),
                (.164,.183,'moss'),(.173,-.158,'stone')])
    m.pane(0,.195,.398,.366,1.449,2.062,'black')
    for s in (-1,1):
        m.pipe((.46*s,.362,.124),(.46*s,1.587,.124),.047,'ivory',8)
        m.pipe((0,1.132,.256),(.233*s,1.52,.244),.036,'lead',6,tip=.012)
    ring(m,0,1.36,.243,.169,'gold')
    for j in range(7):
        m.box((0,.557+j*.062,.204),(.323+.116*cos(j*2.08),.018,.027),'stone')
    for x,z,h in ((.352,.282,.113),(-.521,.287,.46),(-.447,.269,.289)):
        candle(m,x,.162,z,h)
    return m


def rags(seed,lift=0):
    """Serrated hem, scattered stitches and folded silk made of triangles."""
    m=Mason()
    rng=Random(seed*18+443)
    m.offset=(0,lift,0)
    m.lathe(0,0,[(-.61-lift,.156,'iron'),(.201-lift,.234,'lead'),(.474-lift,.116,'iron'),(4.937,.077,'iron'),
                (5.192,.144,'gold'),(5.303,.086,'iron'),(5.675,.008,'gold')],8)
    m.pipe((-.437,4.59,0),(2.024,4.599,.01),.059,'lead',8)
    m.pipe((0,3.8,0),(1.356,4.618,.032),.026,'iron',6)
    for j in range(5):
        m.pipe((.167+j*.392,4.658,.02),(.156+j*.39,4.337,.031),.041,'gold',5)
    heights=[rng.uniform(.16,.88) for _ in range(21)]
    for i in range(4):
        heights[rng.randrange(21)]+=rng.uniform(.7,1.17)
    grid=[]
    for j in range(15):
        t=j/14
        row=[]
        for i in range(21):
            u=i/20
            x=.155+1.566*u-.579*t*t+.06*sin(12.13*t)
            y=4.391-t*(3.46-heights[i]*t**5)-.14*sin(j*.92)
            z=.087+.151*sin(i*.916+t*3.11)+t*.347*sin(j*.68+seed)+.107*t
            row.append((x,y,z))
        grid.append(row)
    for j in range(14):
        for i in range(20):
            if j>8 and rng.random()<.033:
                continue
            tone='gold' if i in (1,18) or j==2 or j<10 and abs(i-9.5)+abs(j-6)==3.5 else 'red'
            if tone=='red' and rng.random()<.104:
                tone='black'
            q=[grid[j][i],grid[j+1][i],grid[j+1][i+1],grid[j][i+1]]
            for f in (q[:3],[q[0],q[2],q[3]]):
                m.face(f,tone)
                m.face([art.add(p,(0,.001,-.017)) for p in f[::-1]],tone)
    return m


def procession(s):
    # Terrain to the left and right drops into the plague ward. The
    # single arch ahead is clear at eye height all the way to its door.
    rng=Random(909)
    for x0,z0,x1,z1,y,top in s.block:
        if top-y!=2:
            continue
        x=(x0+x1)*.5
        z=(z0+z1)*.5
        if z1-z0>3:
            if z in (159,106,37):
                variant=(159,106,37).index(z)
                coach=bake(s,f"march_coach{variant}",carriage,variant)
            else:
                coach=bake(s,'bier',bier)
            s.emit(coach,
                   (x,y,z),yaw=(pi if x<0 else 0)+.078*sin(x),glow=(3.91,1.88,.84))
            s.emit(bake(s,"march_wreckage",detritus,5),(x,y,z),yaw=1.256+z%3)
        else:
            s.emit(bake(s,"march_urns",urns),(x,y,z),yaw=1.03*x,glow=(4.63,2.26,.89))
            k=round(x+z)%3
            tree=(bake(s,f"march_split{k}",pollard,k) if abs(x)==17 else
                  bake(s,f"march_elm{k}",ironwood,k))
            s.emit(tree,(x,y+.15,z),yaw=(z+x)*3.76)
        s.emit(bake(s,"undergrowth",weeds,3),(x,y+.004,z-.447),yaw=-x)
    for sign in (-1,1):
        for z in (155,163,169):
            x=sign*9.232
            k=(z//2+2*sign)%6
            s.emit(bake(s,f"march_marker{k}",tablet,k),(x,-5,z),yaw=-sign*pi*.45,glow=(4.1,2.12,.87))
            s.emit(bake(s,"scree",weeds,6),(x,-5,z+.203),yaw=sign*pi*.5)
        for z in (150,160,169):
            k=(z+sign)%3
            x=sign*(11.7+rng.random()*.92)
            s.emit(bake(s,f"march_elm{k}",ironwood,k),(x,-6.324,z),yaw=sign*1.33+z)
            s.keep.turret(x,-18.54,z)
        for i,z in enumerate([148,130,113,97,82,63,45,24,7]):
            x=sign*(9.6 if z>147 else 5.38 if z>115 else 15.9 if z>96 else 12.96 if z>70
                    else 6.24 if z>=24 else 19.8)
            y=s.elevation(x,z)
            s.emit(bake(s,"scree" if i%2 else "undergrowth",weeds,6 if i%2 else 3),
                   (x*.961,y-.004,z),yaw=sign*pi*.5)
            if z in (148,130,63,24,7) or z==113 and sign>0:
                k=(i+sign)%3
                bridge=z==24
                s.emit(bake(s,f"march_pall{k}_{sign}_{int(bridge)}",pall,k,sign,bridge),(x,y,z),yaw=(pi if sign>0 else 0)+sign*.394,
                       rough=.82)
        for z in (7.4,11.1,14.2,18.3,21.6):
            x=sign*18.6
            k=(round(2*z)+sign)%5
            s.emit(bake(s,f"march_mount{k}",tablet,k,True),(x,0,z),yaw=-sign*1.32+rng.uniform(-.32,.32),glow=(4,1.7,.74))
            s.emit(bake(s,"march_rubble",detritus,3),(x,0,z-.3),yaw=.67*pi)
        for i in range(7):
            x=sign*(6.651+.58*rng.random())
            z=121+i*3.66
            k=(0,5,3,1,2,4,0)[(i+sign)%7]
            s.emit(bake(s,f"march_stele{k}",tablet,k,False,True),(x*.758,s.elevation(sign*5,z)-.057,z),
                   yaw=-sign*pi*.5+.147*rng.uniform(-1,1),glow=(3.81,1.62,.76))
        for j in range(6):
            z=128+j*8.6
            x=sign*(29+9*j+6*rng.random())
            s.keep.tower(x,-30.45+13*rng.random(),z,sign*.77,j%3)
        for z in (154,140,111,85):
            x=sign*(17 if z>134 else 49)
            s.keep.tower(x,-20.3,z,.641*z,1 if z%2 else 0)
    for j in range(7):
        s.keep.tower(rng.uniform(-48,48),-24+10*rng.random(),191+rng.uniform(-5,12),j*.91,j%3)
