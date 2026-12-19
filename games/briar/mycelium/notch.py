"""One of the oldest pear branches has been sawn through above the altar."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import add, cross, mul, sub, unit
from grove.carve import lerp, stem

from .coats import IRON, PLUG, RIND
from .growth import branch, cluster, flush, fruit, spur


BOLE = [
    (-2.276,.417,-.079,.077),(-2.194,.772,.103,.192),
    (-2.117,1.103,.17,.221),(-2.081,1.418,.079,.249),
    (-1.899,1.716,.095,.257),(-1.642,1.94,.152,.246),
    (-1.322,2.011,.169,.232),(-.934,2.094,.126,.26),
    (-.726,2.223,.096,.253),(-.443,2.314,.138,.288),
    (-.212,2.287,.118,.282),(.013,2.156,.098,.301),
    (.222,2.017,.143,.319),(.323,1.912,.272,.314),
    (.287,1.841,.432,.302),(.176,1.796,.598,.284)]


def sawn(yard,limb):
    """The actual lip of the fluted bark bounds the end grain."""
    outer=limb.skin[-1]
    n=len(outer)
    centre=limb.stations[-1].p
    normal=unit((-.16,-.138,1))
    rings,coords=[],[]
    for k,(ratio,height) in enumerate([(1,0),(.963,.012),(.903,.019),(.746,.017),
                                       (.52,.011),(.23,.015),(.049,.016)]):
        row,uv=[],[]
        for j,p in enumerate(outer):
            q=lerp(centre,p,ratio)
            local=sub(q,centre)
            if k:
                z=centre[2]+.16*local[0]+.138*local[1]
                flat=.83 if k==1 else 1
                q=(q[0],q[1],q[2]+(z-q[2])*flat)
                q=add(q,mul(normal,height+.003*sin(5*j+k)))
            row.append(q)
            uv.append((.5+local[0]*1.316,.5-1.31*local[1]))
        rings.append(row)
        coords.append(uv+[uv[0]])
    yard.patch(PLUG,rings,coords,'annual rings',wrap=True)
    tip=yard.point(add(centre,mul(normal,.0164)))
    for j in range(n):
        p,q=yard.point(rings[-1][j]),yard.point(rings[-1][(j+1)%n])
        ns=unit(cross(sub(p,tip),sub(q,tip)))
        yard.face(PLUG,(tip,p,q),(ns,)*3,((.5,.5),coords[-1][j],coords[-1][j+1]),'pith')
    # A few long fibres escaped the cross-cut.
    rng=Random(96726)
    for j in range(0,n,3):
        a,b=outer[j],outer[(j+1)%n]
        edge=unit(sub(lerp(a,b,.44),centre))
        direction=add(mul(edge,.027),mul(normal,rng.uniform(.018,.083)))
        foot=mul(add(edge,normal),-.009)
        start,end=add(lerp(a,b,.12),foot),add(lerp(a,b,.69),foot)
        mid=add(lerp(start,end,.29),direction)
        short=add(mid,mul(sub(end,start),.083))
        yard.patch(RIND,[(start,end),(mid,short)],
                   [[(.21,.41),(.49,.41)],[(.21,.087),(.49,.087)]],'burr',both=True)


def staple(yard,limb,t,width):
    """A hammered hoop runs around the cross-section with a rolled edge."""
    i=t*(len(limb.skin)-1)
    n=len(limb.skin[0])
    rows,coords=[],[]
    for u,h in [(-1.08,-.013),(-1,.018),(-.887,.029),(-.702,.016),
                (.761,.017),(.909,.034),(1,.026),(1.061,-.018)]:
        row=[]
        for k in range(n):
            angle=k/n
            at=i+width*u+.17*sin(tau*angle+.762)
            row.append(limb.offset(at,angle,h))
        rows.append(row)
        coords.append([(2*k/n,.49+.23*u) for k in range(n+1)])
    yard.patch(IRON,rows,coords,'clamp',wrap=True)
    for k in range(9):
        a=k/9+.027
        path=[(*limb.offset(i,a,h),r) for h,r in
                [(0,.011),(.019,.016),(.028,.014),(.033,.009)]]
        stem(yard,path,7,IRON,'tack',cap=True)


def nails(yard,start):
    """A half-driven bronze spike remains where the crop was gathered."""
    x,y,z=start
    stem(yard,[(x,y,-.066,.034),(x-.013,y,z,.031),
               (x-.012,y+.009,z+.012,.06),(x-.014,y+.016,z+.041,.055),
               (x-.014,y+.021,z+.049,.024)],8,IRON,'nail',cap=True)
    for i in range(2):
        knots=[]
        for j in range(13):
            a=tau*j/12+.32*i
            knots.append((x+.056*cos(a),y-.043+.091*sin(a),z-.029+.024*cos(a+i),.009))
        stem(yard,knots,5,IRON,'staple')


def apse(yard):
    main=branch(yard,BOLE,7109,sides=31,step=.082,hairs=13,cut=True)
    sawn(yard,main)
    for t,width in [(.29,.674),(.553,.476),(.821,.828)]:
        staple(yard,main,t,width)
    flush(yard,main,.191,5,.164,4521)
    flush(yard,main,.492,6,.136,4522)
    flush(yard,main,.718,4,.164,4523)
    back=branch(yard,[
        (2.116,.827,.022,.061),(2.032,1.157,.183,.127),
        (2.137,1.462,.09,.171),(2.048,1.786,.039,.183),
        (1.783,2.171,.119,.194),(1.708,2.471,.172,.177),
        (1.482,2.688,.114,.149),(1.133,2.684,.099,.151),
        (.718,2.474,.084,.144),(.341,2.319,.113,.108),
        (.208,2.203,.107,.041)],893,sides=15,hairs=5)
    flush(yard,back,.262,6,.139,51241)
    flush(yard,back,.551,3,.112,51242)
    # Part of the old stock has rooted into the joint below its own saw mark.
    paths=[
        [(-1.793,1.776,.064,.043),(-1.648,1.568,.146,.094),
         (-1.807,1.422,.144,.082),(-1.981,1.232,.177,.067),
         (-1.923,1.012,.269,.059),(-1.763,.816,.212,.049),
         (-1.696,.611,.183,.042),(-1.317,.484,.133,.029),
         (-1.123,.266,.091,.022),(-1.004,.012,.16,.013)],
        [(-1.693,1.756,.059,.046),(-1.327,1.753,.059,.08),
         (-1.013,1.922,.153,.083),(-.884,2.248,.209,.062),
         (-.967,2.476,.127,.056),(-.816,2.746,.074,.042),
         (-.487,2.856,.046,.023),(-.311,3.126,-.039,.014)],
        [(-.039,2.164,.111,.149),(-.019,1.931,.144,.144),
         (.092,1.655,.154,.122),(.276,1.467,.113,.093),
         (.654,1.413,.094,.086),(.921,1.226,.202,.084),
         (1.057,1.027,.276,.079),(1.041,.811,.211,.066),
         (1.187,.537,.168,.044),(1.424,.466,.102,.012)],
        [(.797,2.492,.193,.022),(.733,2.732,.123,.064),
         (.887,3.05,.14,.073),(.851,3.311,.088,.051),
         (.466,3.563,.041,.046),(.073,3.491,.018,.032),
         (-.308,3.511,.046,.021),(-.607,3.358,-.046,.009)],
        [(1.862,1.658,.181,.028),(1.692,1.675,.141,.064),
         (1.36,1.919,.099,.071),(1.066,1.879,.176,.052),
         (.902,1.977,.24,.051),(.721,2.136,.129,.048),
         (.487,2.089,.133,.037),(.231,2.076,.148,.026)],
        [(-1.974,1.548,.104,.046),(-2.196,1.747,.176,.092),
         (-2.283,2.098,.089,.057),(-2.129,2.442,.052,.045),
         (-1.904,2.782,.021,.039),(-2.016,3.126,-.027,.018)],
        [(-1.741,1.616,.124,.021),(-1.644,1.474,.102,.041),
         (-1.304,1.359,.08,.063),(-1.016,1.423,.014,.048),
         (-.747,1.393,.025,.041),(-.39,1.496,-.042,.016)],
        [(-2.145,1.18,.172,.074),(-2.231,.942,.199,.135),
         (-2.133,.613,.194,.176),(-1.982,.436,.158,.134),
         (-1.974,.24,.247,.131),(-1.801,.103,.293,.074),
         (-1.584,.033,.297,.046),(-1.33,-.073,.281,.014)],
        [(-2.211,.729,.203,.061),(-2.075,.507,.212,.077),
         (-1.754,.339,.183,.072),(-1.643,.118,.223,.053),
         (-1.433,.103,.235,.047),(-1.142,.092,.244,.041),
         (-.834,.056,.274,.021),(-.74,-.067,.297,.011)],
        [(2.131,1.548,.101,.107),(1.946,1.24,.15,.142),
         (1.916,.99,.283,.132),(1.856,.781,.167,.148),
         (1.756,.641,.144,.139),(1.445,.516,.153,.104),
         (1.373,.378,.199,.088),(1.387,.167,.26,.081),
         (1.313,.093,.367,.044),(1.279,-.061,.406,.023)],
        [(1.826,.686,.217,.071),(1.859,.528,.212,.069),
         (1.677,.311,.237,.068),(1.593,.118,.284,.057),
         (1.316,.064,.233,.047),(1.169,.037,.24,.036),
         (.997,-.071,.243,.017)]]
    for i,path in enumerate(paths):
        spur(yard,path,8471+i,True)
    cluster(yard,-.677,1.417,.016,.149,5,332)
    cluster(yard,-1.826,1.258,.017,.092,4,311)
    cluster(yard,1.473,1.162,.041,.077,6,384)
    fruit(yard,(-1.483,1.979,.204),(-1.379,1.814,.293),.397,657,-.186)
    fruit(yard,(1.327,2.611,.124),(1.434,2.411,.203),.341,914,.14)
    nails(yard,(-1.134,1.747,.124))
    nails(yard,(1.761,2.096,.401))
