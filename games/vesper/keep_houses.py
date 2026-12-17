"""Crooked jetties, shuttered tenements and joinery of the Widow's Ward."""
from math import hypot, pi, sin
from random import Random

from workshop import art
from keep_mesh import Mason
from keep_joinery import TILES, WOOD


class Joiner(Mason):
    def __init__(self, lean=0, bow=0):
        super().__init__()
        self.sheet='keep_joinery'
        self.mesh=art.Mesh(self.sheet)
        self.lean,self.bow=lean,bow

    def strip(self,x,y,z,u,v,width,mat):
        """Short lengths of trim pinned flat to plaster or leaded glazing."""
        d=.5*width/hypot(v-y,u-x)
        a,b=d*(y-v),d*(u-x)
        self.face([(x-a,y-b,z),(u-a,v-b,z),(u+a,v+b,z),(x+a,y+b,z)],mat)

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        mat={'shadow':'soot','moss':'ashlar'}.get(mat,mat)
        col,row=TILES.index(mat)%5,TILES.index(mat)//5
        uv=uvs or [(0,1),(1,1),(1,0),(0,0)]
        if uvs is None and mat in WOOD:
            u=hypot(*art.sub(points[1],points[0]))
            v=hypot(*art.sub(points[-1],points[0]))
            if v>u:
                uv=[(b,a) for a,b in uv]
            scale=min(1,min(u,v)/.688)
            drift=(1-scale)*(.5+.413*sin(13*points[0][0]+17*points[0][1]))
            uv=[(a,b*scale+drift) for a,b in uv]
        coords=[((col+.042+.916*(1-u if flip else u))/5,(row+.042+.916*v)/5)
                for u,v in uv]
        def bend(p):
            x,y,z=art.add(self.offset,art.yaw(self.turn,p))
            high=max(0,y-3.1)
            return x+high*self.lean,y,z+high*self.bow
        self.mesh.face([bend(p) for p in points],uv=coords,
                       normals=[art.yaw(self.turn,p) for p in normals] if normals else None)


def window(m,x,y,z,w,h,light,trim='oak',shutter=0):
    """The two hewn jambs and bracketed sill stand proud of their leaded pane."""
    if y>3:
        m.strip(x-w*.5-.104,y+.5*h,z+.066,x+w*.5+.104,y+.5*h,h+.198,'pitch')
    else:
        m.casing((x,y+.5*h,z+.024),(w+.229,h+.21,.131),'pitch',ends=False)
    # Reserve the guild seal for a few windows along each row.
    if light in ('amber','moon') and sin(7.43*x+5.81*y+47*m.lean)<.659:
        light='rush' if light=='amber' else 'moonglass'
    m.face([(x-w/2,y,z+.094),(x+w/2,y,z+.094),(x+w/2,y+h,z+.094),
            (x-w/2,y+h,z+.094)],light)
    for side in (-1,1):
        m.casing((x+side*(w*.5+.047),y+h*.5,z+.094),(.109,h+.146,.151),trim,ends=False)
    m.strip(x,y,z+.119,x,y+h,.079,'pitch')
    m.strip(x-w/2,y+.657*h,z+.127,x+w/2,y+.657*h,.065,'iron')
    m.casing((x,y+h+.094,z+.14),(w+.337,.165,.299),trim)
    m.casing((x,y-.091,z+.136),(w+.391,.149,.335),'stone')
    if shutter:
        with m.at(x+.49*w*shutter,y,z+.21,shutter*.42):
            m.box((.205*w*shutter,.514*h,.086),(.43*w,h,.066),'boards')
            for v in (.11,.87):
                m.strip(-.014*w*shutter,v*h,.136,.43*w*shutter,v*h,.073,'iron')


def entry(m,x,ruined):
    m.arch(x,.055,.698,2.284,3.126,[(0,.063,'pitch'),(0,.177,'pitch'),
            (.114,.239,'stone'),(.247,.154,'ashlar'),(.307,-.016,'soot')],6)
    m.pane(x,.06,.147,.695,2.284,3.12,'black')
    m.box((x,1.323,.074),(1.322,1.849,.072),'door')
    m.box((x,2.311,.121),(1.381,.138,.103),'oak')
    for y in (.728,1.907):
        m.strip(x-.667,y,.167,x+.667,y,.104,'iron')
        for s in (-1,1):
            m.disk(x+.573*s,y,.171,.037,'gold',6)
    m.box((x,.114,.132),(1.642,.569,.404),'stone')
    if ruined:
        for i in (-1,1):
            m.span((x-.747,1.263+i*.741,.248),(x+.769,1.337-i*.604,.303),.087,.164,'ash')


def gable(m,w,d,base,rise,finish,slate):
    """Pitched roof with lapped verge and an iron ridge flashing."""
    for z,order in ((0,1),(-d,-1)):
        m.face([(-.5*w,base,z),(.5*w,base,z),(0,base+rise,z)][::order],finish)
    for i in (-1,1):
        x=i*(w*.5+.218)
        y=base-.12
        h=base+rise+.12
        roof=[(x,y,.211),(0,h,.211),(0,h,-d-.21),(x,y,-d-.21)]
        m.face(roof[::-i],slate,uvs=[(0,1),(0,0),(1,0),(1,1)])
        m.face([(u,v-.11,q) for u,v,q in roof[::i]],'boards')
        for z in (.211,-d-.211):
            m.span((x,y,z),(0,h,z),.148,.211,'pitch')
        m.box((x,y,-d*.5),(.167,.227,d+.518),'lead')
    m.box((0,h,-d*.5),(.212,.245,d+.62),'lead')


def dormer(m,x,h,z,light,slate):
    with m.at(x,h,z):
        m.box((0,.686,-.638),(1.412,1.516,1.372),'grey')
        gable(m,1.451,1.552,1.432,1.321,'lime',slate)
        window(m,0,.219,.079,.702,1.028,light,'ash')
        m.box((0,2.023,.047),(.115,1.143,.151),'pitch')


def stack(m,x,y,z,offset):
    m.box((x,y-1.339,z),(.649,4.173,.794),'soot')
    m.box((x,y+.756,z),(.833,.251,.831),'stone')
    m.box((x,y+.928,z),(.86,.153,.873),'soot')
    for s in (-1,1):
        h=y+1.481+s*offset
        m.lathe(x+.199*s,z,[(y+.991,.14,'iron'),(h-.068,.166,'rust'),
                (h,.185,'iron'),(h+.12,.181,'rust')],5,caps=False)


def gallery(m,w,front):
    """Cantilevered balcony on short oak braces."""
    w*=.677
    m.box((0,4.071,front+.607),(w,.191,1.208),'boards')
    for x in (-w*.397,w*.397):
        m.span((x,3.276,front),(x,4.058,front+1.093),.154,.148,'oak')
    for i in range(13):
        m.box(((i/12-.5)*w,4.552,front+1.199),(.063,1.02,.087),'pitch')
    for y in (4.293,5.092):
        m.box((0,y,front+1.196),(w+.128,.146,.119),'ash')
    for s in (-1,1):
        m.box((s*w/2,5.096,front+.609),(.117,.14,1.224),'ash')


def house(width,kind):
    """All elevation changes happen above the deep masonry foot of the house."""
    from keep_ward_finish import Dyer
    import keep_ward_timber as timber
    rng=Random(739*width+kind*619)
    m=Dyer(rng.uniform(-.031,.031),rng.uniform(-.011,.019),shop=True)
    w=width-.048
    d=rng.uniform(3.75,4.672)
    plaster=('lime','grey','ochre','cinnabar','blue')[(width+2*kind)%5]
    wood='pitch' if kind!=1 else 'oak'
    slate='tiles' if (width+kind)%4==2 else 'slate'
    stone='soot' if kind==0 else 'ashlar'
    count=3 if w>=7 else 2
    bay=w/count
    # Ground-floor doorway, shop window and a deep foundation on the ramp.
    m.box((0,1.247,-.5*d),(w,4.478,d),stone)
    m.box((0,1.154,-1.408),(width+.109,4.212,2.157),'soot')
    m.box((0,-.157,.054),(w,1.229,.212),'soot')
    m.box((0,.514,.087),(w,.16,.241),'stone')
    m.box((0,3.35,.116),(w,.241,.324),'oak')
    door=0 if kind!=1 else count-1
    for i in range(count):
        x=(i-(count-1)*.5)*bay
        if i==door:
            entry(m,x,kind==0)
        else:
            window(m,x,1.137,.006,min(1.48,bay*.547),1.565,
                   rng.choice(('black','amber','moon')),'stone')
            if kind==1:
                for k in (-1,0,1):
                    m.box((x+k*.359,1.964,.199),(.048,1.64,.073),'iron')
    for i in range(count+1):
        x=bay*(i-count*.5)
        for k in (-1,1):
            if i==0 and k<0 or i==count and k>0:
                continue
            m.span((x,2.961,.11),(x+k*.489,3.392,.381),.162,.218,'pitch')
    timber.shop(m,width,count,kind,bay,door)
    # Jettying upper stories. The slight lean is continuous over all the frames.
    front=0
    base=3.401
    levels=(2,3,4)[kind]
    if width>8 and kind==2:
        levels=3
    for j in range(levels):
        h=2.856+rng.uniform(-.214,.29)
        front+=.297 if j==0 else rng.uniform(.097,.205)
        m.box((0,base+.5*h,(front-d)*.5),(w,h,front+d),plaster)
        # Common rafters and braces run down both returns. They remain visible
        # where a neighbour has lost a storey or the roof steps with the street.
        for side in (-1,1):
            with m.at(side*.5*w,base,.5*(front-d),side*pi/2):
                run=d+front
                m.strip(-run*.5,.123,.039,run*.5,.123,.234,wood)
                m.strip(-run*.5,h-.099,.038,run*.5,h-.099,.194,wood)
                for k in (-1,0,1):
                    m.strip(k*run*.467,0,.044,k*run*.467,h,.185,wood)
                k=(-1)**(j+kind)
                m.strip(k*run*.459,.177,.041,0,h-.124,.156,wood)
                m.strip(-k*run*.459,h-.162,.048,0,.224,.189,wood)
        m.box((0,base+.163,front+.061),(w+.142,.26,.432),wood)
        for i in range(count):
            x=(i-(count-1)*.5)*bay
            # Individual strips of lime and the weathered uprights around them.
            m.face([(x-bay/2,base,front+.015),(x+bay/2,base,front+.015),
                    (x+bay/2,base+h,front+.015),(x-bay/2,base+h,front+.015)],plaster,flip=bool(i%2))
            light=rng.choice(('black','amber','black','moon','black'))
            if j==1 and i==0:
                light='amber'
            window(m,x,base+.809,front+.029,min(bay*.456,1.361),h-1.339,light,
                   wood,rng.choice((-1,0,0,1)) if bay>2.42 else 0)
            for s in (-1,1):
                m.strip(x+bay*.454*s,base+.741,front+.067,x+bay*.124*s,base+.19,.134,wood)
        for i in range(count+1):
            x=bay*(i-.5*count)
            m.casing((x,base+.5*h,front+.068),(.174,h,.184),wood,ends=False)
        m.box((0,base+h-.087,front+.037),(w+.073,.184,.307),wood)
        timber.pins(m,w,front,base,count,j,kind,bay,h)
        if j==0 and kind==1:
            gallery(m,w,front)
        base+=h
    timber.eaves(m,w,front,base,kind)
    # Copper downpipe and retaining bands, hung from the front eave.
    x=w*.5-.129
    m.pipe((x,.552,.273),(x,3.068,.273),.081,'lead',6)
    # The first floor has the shortest jetty. The return bends over the second.
    m.pipe((x,3.067,.273),(x,3.613,.438),.083,'lead',6)
    m.pipe((x,3.612,.438),(x,5.742,.471),.081,'lead',6)
    m.pipe((x,5.741,.471),(x,6.416,front+.152),.083,'lead',6)
    m.pipe((x,6.415,front+.152),(x,base,front+.152),.078,'lead',6)
    for h in (1.318,2.764):
        m.lathe(x,.273,[(h,.113,'iron'),(h+.11,.113,'iron')],6,caps=False)
    if kind==1 or (kind==2 and width%2):
        roof=rng.uniform(2.893,4.37)
        with m.at(w*.5,0,(front-d)*.5,pi/2):
            gable(m,d+front,w,base,roof,plaster,slate)
        for x in (-w*.251,w*.251):
            dormer(m,x,base+.307,front-.22,rng.choice(('amber','black')),slate)
        stack(m,-.131*w,base+roof+.61,front-2.27,.14)
    else:
        roof=rng.uniform(.51,.81)*w
        with m.at(0,0,front):
            gable(m,w,d+front,base,roof,plaster,slate)
            m.box((0,base+.065,.094),(w,.208,.252),wood)
            window(m,0,base+.63,.083,1.049,min(1.684,roof*.374),'black',wood)
            for side in (-1,1):
                m.span((side*w*.394,base+.019,.083),(0,base+roof*.89,.083),.166,.164,wood)
            m.box((0,base+roof*.749,.105),(.152,.46*roof,.221),wood)
        stack(m,.282*w,base+.524*roof,-d*.62,.057)
    return m


def return_wall(width):
    """The end of a shared wall on a narrow step in the street."""
    from keep_ward_finish import Dyer
    m=Dyer()
    m.box((0,5.138,-1.384),(width,11.947,2.77),'ashlar')
    for y in (.402,3.257,8.243,11.031):
        m.box((0,y,.041),(width,.186,.344),'stone')
        m.box((0,y+.151,.053),(width,.14,.419),'soot')
    x=width*.316
    m.pipe((x,.464,.224),(x,11.157,.224),.076,'lead',6)
    for h in (1.177,2.738,5.606,8.812):
        m.pipe((x,h,.219),(x,h+.099,.224),.117,'iron',6)
    if width>3:
        window(m,-.587,1.204,.019,1.199,1.678,'black')
        window(m,-.583,4.237,.027,1.198,1.679,'moon',shutter=1)
    return m
