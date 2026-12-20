"""The arched rootstock and feeding roots of the last pear."""

from math import sin, tau
from random import Random

from authoring.architecture.space import add, mul, sub, unit
from grove.carve import GILT, LAC, RIND, SHOOT, WOOD, lerp, stem
from grove.shell import face_angle, scales, splinter, strips
from grove.spurs import sprig

from .shared import BLOODWOOD, CORK, IVORY, SAP, THREAD, THORN, UMBRA


BACK = [
    (4.39,-.248,-5.077,.094),(4.032,.265,-5.106,.394),
    (3.809,.689,-4.976,.449),(3.255,.813,-4.88,.507),
    (2.914,1.171,-4.802,.564),(2.572,1.267,-4.631,.573),
    (2.063,1.157,-4.318,.592),(1.54,.706,-4.232,.68),
    (.961,.59,-3.915,.728),(.27,.832,-3.682,.8),
    (-.319,1.12,-3.655,.806),(-1.02,1.484,-3.758,.708),
    (-1.543,1.89,-4.087,.577),(-1.91,2.164,-4.16,.52),
    (-2.491,2.182,-4.254,.408),(-2.919,1.819,-4.368,.294),
    (-3.027,1.292,-4.302,.237),(-3.298,.979,-4.222,.217),
    (-3.752,.72,-4.307,.141),(-3.936,.318,-4.711,.093),
    (-4.2,-.186,-4.869,.037)]

BUTTRESSES = [
    [(-.041,1.016,-3.686,.187),(-.459,1.418,-3.408,.489),
     (-.849,1.839,-3.186,.482),(-1.09,1.703,-2.932,.444),
     (-1.341,1.31,-2.783,.391),(-1.659,.631,-2.649,.389),
     (-1.998,.285,-2.569,.283),(-2.488,.179,-2.357,.156),
     (-2.799,.05,-2.192,.093),(-3.018,-.13,-1.933,.034)],
    [(.561,.844,-3.849,.241),(.594,1.257,-3.471,.617),
     (.858,1.691,-3.069,.532),(1.124,1.531,-2.827,.47),
     (1.451,1.244,-2.661,.429),(1.961,.931,-2.739,.339),
     (2.279,.416,-2.827,.312),(2.66,.196,-2.548,.207),
     (3.079,.209,-2.412,.134),(3.533,.09,-2.613,.083),
     (3.751,-.113,-2.609,.029)],
    [(1.121,.729,-4.024,.34),(1.704,.652,-3.725,.503),
     (2.188,.66,-3.469,.388),(2.587,.367,-3.379,.302),
     (3.195,.221,-3.496,.162),(3.681,.215,-3.922,.124),
     (4.144,.093,-3.854,.077),(4.379,-.155,-3.551,.044)],
    [(-.501,1.219,-3.757,.211),(-.81,.842,-3.588,.684),
     (-1.421,.533,-3.48,.526),(-2.194,.291,-3.299,.32),
     (-2.502,.178,-2.937,.237),(-2.96,.204,-2.827,.143),
     (-3.433,.103,-2.979,.096),(-3.849,.039,-2.861,.037),
     (-4.109,-.061,-2.904,.021)],
    [(-1.473,1.365,-2.704,.129),(-1.326,1.069,-2.28,.302),
     (-1.583,.733,-1.969,.23),(-1.907,.349,-1.941,.193),
     (-2.182,.211,-1.832,.139),(-2.546,.173,-1.488,.096),
     (-2.906,.096,-1.413,.068),(-3.382,.039,-1.648,.039),
     (-3.594,-.043,-1.612,.012)],
    [(1.284,1.151,-2.803,.121),(1.448,.852,-2.337,.302),
     (1.655,.644,-1.963,.24),(1.671,.215,-1.826,.204),
     (1.861,.133,-1.643,.134),(2.192,.168,-1.703,.078),
     (2.573,.127,-1.758,.042),(2.848,.04,-1.583,.033),
     (2.974,-.08,-1.395,.015)],
    [(2.381,1.207,-4.657,.268),(2.445,1.774,-4.607,.384),
     (2.872,2.168,-4.688,.314),(3.413,2.261,-4.86,.236),
     (3.86,2.582,-4.961,.198),(4.061,2.955,-5.319,.15),
     (4.156,3.257,-5.517,.048),(4.171,3.309,-5.65,.011)],
    [(-1.68,1.938,-4.153,.125),(-1.718,2.427,-4.412,.281),
     (-1.914,2.992,-4.41,.148),(-2.349,3.225,-4.381,.12),
     (-2.844,3.268,-4.551,.073),(-3.166,3.116,-4.767,.046),
     (-3.613,3.376,-5.077,.026),(-3.774,3.296,-5.446,.007)],
]


def rind(yard,rng,path,*,sides=26,pitch=.136,material=WOOD,fray=9,name='root',cap=True):
    """Keep broad folds under raised fibres, with smaller fault lines at the lip."""
    limb=stem(yard,path,max(8,round(.58*sides)) if yard.draft else sides,
              material,name,step=pitch*(1.71 if yard.draft else 1),
              twist=rng.uniform(-.51,.49),flutes=1.27,phase=rng.random(),cap=cap)
    coat=Random(rng.getrandbits(63))
    if fray and not yard.draft:
        strips(yard,limb,coat,fray,.09,.928,large=True)
        if len(limb.skin)>=12:
            scales(yard,limb,coat,fray*2,.087,.67)
    return limb


def strand(yard,limb,rng,n,a,t0,t1,mat,thickness):
    """Follow an individual strand of grain flush with the bark."""
    path=[]
    wave=rng.uniform(3.21,6.213)
    offset=rng.uniform(-.102,.102)
    for j in range(n+1):
        u=j/n
        i=(t0+(t1-t0)*u)*(len(limb.skin)-1)
        angle=a+offset*u+.014*sin(wave*u)
        r=thickness*(.17+.91*sin(.93*u*tau/2)**.71)
        h=r*(.57 if j not in (0,n) else -2)
        path.append((*limb.offset(i,angle,h),r))
    stem(yard,path,5,mat,'grain',cap=True,phase=rng.random())


def filament(yard,limb,rng,count):
    for _ in range(count):
        j=rng.uniform(.061,.516)
        strand(yard,limb,rng,15,rng.uniform(0,1),j,j+rng.uniform(.144,.373),
               rng.choice((RIND,IVORY,THORN,BLOODWOOD)),rng.uniform(.009,.025))


def tips(yard,path,rng,index):
    """Secondary feeding roots fan across the stones, then go underground."""
    count=3 if yard.draft else 6
    sign=1 if path[-1][0]>0 else -1
    for j in range(count):
        k=rng.randrange(3,len(path)-2)
        x,y,z,r=path[k]
        dx=rng.uniform(.633,1.281)*sign
        end=max(-4.335,min(4.335,x+dx))
        target=max(-4.771,min(-1.023,z+rng.uniform(-.94,.97)))
        p1=lerp((x,y,z),(end,.023,target),.452)
        spread=rng.uniform(-.121,.121)
        nodes=[(x,y,z,min(.145,r*.612)),
               (p1[0],y*.31+.061,p1[2]+spread,min(.126,r*.479)),
               (end*.8+.2*x,.063,p1[2]-.813*spread,.039),
               (end,.024,target,.021),(end+.059*sign,-.073,target+.04,.009)]
        stem(yard,nodes,6,SHOOT if j%3==1 else RIND,f'feeder {index}',
             step=.102,phase=rng.random(),flutes=.744)


def sutures(yard,limb,rng,t0,t1,count):
    """Narrow brass staples following a black vertical wound."""
    start=(len(limb.skin)-1)*t0
    stop=(len(limb.skin)-1)*t1
    a=face_angle(limb.stations[int((start+stop)/2)])
    seam=[]
    for j in range(count*2+1):
        u=j/(count*2)
        i=start+u*(stop-start)
        p=limb.offset(i,a+.022*sin(7*u),.005)
        seam.append((*p,.003+.011*sin(u*tau*.5)))
        if j%2==0:
            width=rng.uniform(.046,.089)
            path=[]
            for h in range(13):
                side=h/6-1
                lift=-.029 if abs(side)==1 else .018+.019*(1-side*side)
                v=a+.022*sin(7*u)+side*width
                path.append((*limb.offset(i+.161*side,v,lift),.009))
            stem(yard,path,6,THREAD,'suture')
    stem(yard,seam,6,LAC,'seal',cap=True)


def cradle(yard):
    """The bright throat rises through the hollow of two torn stumps."""
    trunks=[
        [(-.596,-.079,-2.433,.262),(-.484,.411,-2.479,.317),
         (-.246,.812,-2.302,.316),(-.174,1.036,-2.373,.251),
         (-.321,1.218,-2.465,.213),(-.419,1.52,-2.49,.18),
         (-.343,1.811,-2.493,.114),(-.149,1.969,-2.39,.057),
         (-.098,2.117,-2.389,.009)],
        [(.881,-.127,-2.029,.111),(.702,.258,-2.216,.201),
         (.381,.556,-2.347,.243),(.261,.921,-2.313,.197),
         (.098,1.092,-2.267,.183),(.064,1.332,-2.349,.166),
         (.189,1.531,-2.41,.138),(.434,1.627,-2.559,.112),
         (.592,1.83,-2.626,.081),(.569,2.101,-2.668,.059),
         (.617,2.243,-2.589,.011)]]
    for i,path in enumerate(trunks):
        rng=Random(23571+i)
        root=rind(yard,rng,path,pitch=.072,sides=23,fray=0,name='cradle',
                  material=UMBRA if i else CORK)
        strand(yard,root,rng,32,face_angle(root.stations[-8]),.712,.916,GILT,.014)
        splinter(yard,root,rng,.833,1.29,.127)
    for j in range(4):
        rng=Random(23071+j)
        thread=[]
        start=.062-j*.097
        for i in range(28):
            u=i/27
            x=start+.163*sin(5.47*u+.684*j)
            y=1.073+.951*u
            z=-2.371+.257*sin(5.71*u-.581)-.017*j
            r=.014+.01*sin(4.3*u+j)+.002*sin(17*u)
            thread.append((x,y,z,r))
        stem(yard,thread,7,BLOODWOOD if j else SAP,'lifeline',flutes=.372,
             phase=rng.random())


def harness(yard):
    """Side whips rejoin the heavy branches at the foot of the tree."""
    for i,path in enumerate([
        [(-2.532,2.176,-4.13,.089),(-2.279,2.197,-3.882,.151),
         (-2.016,1.93,-3.605,.147),(-2.012,1.439,-3.277,.102),
         (-1.784,1.18,-2.998,.064),(-1.342,1.218,-2.774,.041)],
        [(-2.093,.261,-2.231,.04),(-1.942,.675,-2.452,.092),
         (-1.806,.948,-2.409,.141),(-1.594,1.13,-2.376,.093),
         (-1.034,1.361,-2.467,.087),(-.763,1.307,-2.779,.079)],
        [(1.031,1.381,-2.871,.113),(1.32,1.419,-2.427,.126),
         (1.578,1.201,-2.204,.082),(1.914,1.043,-2.403,.064),
         (2.189,.699,-2.607,.058),(2.428,.492,-2.713,.034),
         (2.537,.187,-2.683,.012)],
        [(2.986,1.079,-4.57,.196),(2.991,1.009,-4.171,.184),
         (2.931,.666,-3.811,.171),(2.521,.47,-3.674,.155),
         (2.224,.387,-3.232,.101),(1.976,.618,-2.877,.022)],
        [(1.391,.919,-2.683,.125),(1.724,1.138,-2.179,.094),
         (2.128,.818,-1.89,.079),(2.26,.545,-1.996,.06),
         (2.635,.398,-2.114,.035),(2.807,.114,-2.442,.035)]
    ]):
        rng=Random(1577+i)
        branch=rind(yard,rng,path,sides=14,pitch=.107,material=RIND,fray=4,name='sinew')
        strand(yard,branch,rng,23,face_angle(branch.stations[8]),.126,.922,THORN,.017)
        for j in (2,4):
            p=path[j]
            vec=unit(sub(p,path[j-1]))
            outward=add(mul(vec,.61),(.27 if i>1 else -.25,.537,.111))
            sprig(yard,rng,p[:3],outward,rng.uniform(.371,.712),.02,1,
                  red=.58,size=.813)


def foundation(yard):
    rng=Random(75671)
    back=rind(yard,rng,BACK,sides=39,pitch=.11,fray=19,name='spine')
    filament(yard,back,rng,13)
    for t,angle,reach in [(.193,1.19,.414),(.237,-1.681,.442),(.757,.51,.359)]:
        splinter(yard,back,rng,t,angle,reach)
    for i,path in enumerate(BUTTRESSES):
        rng=Random(204193+i)
        b=rind(yard,rng,path,fray=7,material=WOOD if i<4 else RIND)
        filament(yard,b,Random(43457+i),5 if not yard.draft else 2)
        if i<6:
            tips(yard,path,rng,i)
        else:
            for j in range(3):
                p=path[j+2]
                vec=unit(sub(p,path[j+1]))
                direction=add(mul(vec,.61),(rng.uniform(-.21,.214),.643,.31))
                reach=.453 if j==2 else .701
                sprig(yard,rng,p[:3],direction,reach,.037,2,red=.51,size=.812)
    cradle(yard)
    harness(yard)
