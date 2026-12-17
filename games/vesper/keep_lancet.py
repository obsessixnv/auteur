"""Stories in the choir windows. Each bay has a stone return and a glass sheet."""
from math import cos, pi, sin, tau
from pathlib import Path
import shutil

from workshop import art
from keep_mesh import Mason
from keep_march_patina import Patina
from keep_march_stone import install
from keep_glazier import SHEET, bake


PALETTES=('red','moon','amber')
SILL=1.417
SPRING=6.424
TIP=7.789
HALF=.794
MID=1.031
OCULUS=8.921
SETBACK=.145
GLASS=-.191


def prepare(keep):
    install(keep.models,'patina')
    source=Path(__file__).parent
    files=[SHEET+ext+'.png' for ext in ('','_normal','_finish')]
    if all((source/name).is_file() for name in files):
        for name in files:
            shutil.copyfile(source/name,keep.models/name)
    else:
        bake(keep.models)


class Leaded(Mason):
    """The upper two thirds contain six lancets. Three roses fill the lower strip."""
    def __init__(self):
        super().__init__()
        self.sheet=SHEET
        self.mesh=art.Mesh(SHEET)

    def face(self,points,mat,flip=False,normals=None,uvs=None):
        if isinstance(mat,tuple):
            # A shortened opening takes a detail at its natural scale.
            mat,start,stop=mat
            uvs=[(u,start+(stop-start)*v) for u,v in uvs]
        if mat<6:
            uv=[((mat+.014+.972*u)/6,(.008+.984*v)*2/3)for u,v in uvs]
        else:
            uv=[((mat-6+.01+.98*u)/3,(2.01+.98*v)/3)for u,v in uvs]
        self.mesh.face([(x,y,z-SETBACK) for x,y,z in points],uv=uv)


def glass(colour,kind):
    m=Leaded()
    for s in (-1,1):
        x=s*MID
        side=int((s>0)!=(kind==1))
        if kind==2:
            # Narrow paired lights under a copper roundel. Only the upper
            # medallion of a full lancet fits between its head and the saddle.
            m.pane(x,GLASS,5.451,HALF,SPRING,TIP,(colour*2+side,.069,.431),7)
            m.disk(x,4.629,GLASS,.623,6+colour,24)
            for sign in (-1,1):
                m.pane(x+sign*.347,GLASS,SILL+.042,.296,3.319,3.903,
                       ((colour*2+(side if sign<0 else 1-side)),.0,1.0),5)
        else:
            m.pane(x,GLASS,SILL,HALF,SPRING,TIP,colour*2+side,7)
    m.disk(0,OCULUS,GLASS,1.176,colour+6,32)
    return m


def drums(m):
    """Short runs of dark plaques and salvaged bronze below the deep sill."""
    for y,h,d,tone in ((.093,.204,.383,'moss'),(.218,.085,.338,'ivory'),
                (.637,.797,.297,'shadow'),(1.116,.201,.341,'stone'),
                (1.239,.119,.419,'ivory'),(1.318,.085,.396,'moss')):
        m.box((0,y,(d-.283)*.5),(5.996,h,d+.283),tone)
    for i in range(-3,4):
        x=i*.716
        m.box((x,.645,.244),(.636,.763,.163),'stone')
        m.box((x,.643,.324),(.491,.684,.057),'shadow')
        m.pane(x,.356,.327,.186,.764,.931,'black',3)
        m.arch(x,.321,.183,.764,.939,[(0,.338,'iron'),(.051,.387,'copper'),
              (.07,.321,'stone')],3)
        if i%2==0:
            m.disk(x,.724,.371,.097,'gold',8)
            m.box((x,.529,.368),(.241,.029,.031),'copper')


def casement(triple=False):
    """Recessed panels, pointed mullions, a hood with a carved weathering."""
    m=Patina()
    m.offset=(0,0,-SETBACK)
    m.box((0,5.94,-.569),(6,12.12,.573),'shadow')
    m.box((0,11.757,-.102),(5.999,.513,.616),'stone')
    # The upper spandrels are rough blocks behind the dressed hood.
    for i in range(6):
        w=.992
        m.box(((i-2.5)*.995,11.331,-.29),(w,1.218,.401),'stone')
    for s in (-1,1):
        x=s*MID
        m.box((s*2.569,5.921,-.198),(.845,11.863,.443),'stone')
        m.arch(x,SILL,HALF,SPRING,TIP,[(0,-.271,'black'),(0,.026,'iron'),
            (.059,.127,'gold'),(.106,.133,'stone'),(.167,.051,'shadow'),
            (.192,-.248,'moss')],7)
        m.box((x,1.368,-.028),(1.977,.132,.634),'stone')
        if triple:
            m.ring(x,4.629,[(.598,-.213,'iron'),(.61,-.053,'copper'),
                  (.662,.011,'gold'),(.709,-.143,'stone')],20)
            for side in (-1,1):
                m.span((x+side*.782,5.179,-.098),(x+side*.519,5.006,-.101),
                       .079,.097,'iron')
                u=x+side*.347
                m.arch(u,SILL,.293,3.319,3.903,[(0,-.213,'black'),(.005,-.014,'stone'),
                    (.071,.021,'ivory'),(.096,-.192,'shadow')],5)
                for h in (2.119,2.833):
                    m.box((u,h,-.112),(.638,.059,.067),'iron')
            m.box((x,5.379,-.083),(1.789,.177,.347),'lead')
        else:
            for y in (2.729,4.958,6.311):
                m.box((x,y,-.132),(1.632,.052,.097),'iron')
                for t in (-1,1):
                    m.box((x+t*.674,y,-.099),(.102,.147,.079),'copper')
        m.lathe(s*2.656,.087,[(-.06,.283,'shadow'),(.351,.287,'moss'),
            (.442,.247,'stone'),(.529,.302,'ivory'),(.633,.197,'moss'),
            (1.117,.181,'stone'),(1.317,.264,'stone'),(1.445,.164,'ivory'),
            (7.242,.172,'stone'),(7.434,.226,'moss'),(7.511,.298,'ivory'),
            (7.637,.241,'stone'),(8.661,.166,'shadow')],6)
        m.ring(s*1.491,7.919,[(.211,-.211,'shadow'),(.232,.111,'stone'),
            (.328,.148,'ivory'),(.409,-.199,'shadow')],12)
        m.disk(s*1.491,7.919,-.11,.239,'black',12)
    m.lathe(0,.039,[(1.317,.246,'shadow'),(1.641,.208,'stone'),
        (1.727,.152,'ivory'),(6.191,.125,'stone'),(6.333,.188,'gold'),
        (6.527,.226,'moss'),(7.614,.148,'stone')],6)
    m.arch(0,.827,2.067,7.471,11.041,[(0,-.229,'black'),(0,.039,'stone'),
        (.093,.167,'stone'),(.178,.208,'ivory'),(.223,.161,'moss'),
        (.294,.059,'stone'),(.353,.241,'stone'),(.403,.281,'ivory'),
        (.443,-.231,'shadow')],8)
    m.ring(0,OCULUS,[(1.131,-.251,'black'),(1.161,-.039,'iron'),
        (1.208,.089,'gold'),(1.251,.139,'stone'),(1.328,.088,'moss'),
        (1.381,-.243,'shadow')],24)
    for i in range(8):
        a=tau*(i+.5)/8
        m.span((1.244*sin(a),OCULUS+1.244*cos(a),.039),
               (1.049*sin(a),OCULUS+1.049*cos(a),-.146),.131,.071,'iron')
    drums(m)
    return m


def niche():
    """The unglazed openings are shut with shutter boards and a bronze screen."""
    m=Patina()
    m.offset=(0,0,-SETBACK)
    for s in (-1,1):
        x=s*MID
        m.pane(x,GLASS,SILL,HALF,SPRING,TIP,'black',7)
        for i in range(-3,4):
            h=6.977-.11*i*i
            m.box((x+i*.221,1.436+h*.5-.621,-.139),
                  (.202,h-1.242,.103),'wood' if (i+s)%3 else 'shadow')
        for h in (1.813,3.691,5.888):
            m.box((x,h,-.073),(1.547,.136,.092),'iron')
            for d in (-1,1):
                m.disk(x+.463*d,h,-.017,.041,'gold',6)
        for i in range(4):
            u=x-.461+.31*i
            m.span((u,1.39,-.029),(u,6.421,-.029),.053,.052,'copper')
    m.disk(0,OCULUS,GLASS,1.173,'black',24)
    for j in range(8):
        a=tau*j/8
        m.span((0,OCULUS,-.076),(1.214*sin(a),OCULUS+1.214*cos(a),-.076),
               .109,.097,'lead')
    return m


def bay(keep,x,z,yaw,blind,shade):
    group=(x,0,z,yaw)
    colour=PALETTES.index(shade)
    index=int((abs(x)+3*abs(z))/3)%7
    kind=2 if index in (1,5,6) and not blind else index%2
    keep._emit(group,(0,0,0),'lancet_small' if kind==2 else 'lancet',
               lambda:casement(kind==2))
    if blind:
        keep._emit(group,(0,0,0),'lancet_screen',niche)
    else:
        key=keep._emit(group,(0,0,0),'glass_'+shade+str(kind),
                       lambda:glass(colour,kind),glow=.663 if kind<2 else .534)
        # Alternate sides so the two colours remain separate on the walk.
        if (x,z) in {(-12,111),(12,105),(-36,54),(36,54),(-21,51),(21,69)}:
            from keep_prism import project
            project(keep,key,group,colour,kind)


def pilasters():
    """Each face of the crossing has paired shafts and an undercut hood."""
    m=Patina()
    for turn in (0,pi):
        with m.at(0,0,0,turn):
            m.arch(0,.307,2.39,4.7,8.2,[(0,.291,'shadow'),(.025,.346,'lead'),
                (.081,.391,'stone'),(.119,.42,'ivory'),(.173,.402,'moss'),
                (.239,.336,'shadow'),(.361,.448,'stone'),(.438,.478,'ivory'),
                (.516,.376,'stone'),(.553,.286,'shadow')],8)
            for s in (-1,1):
                middle=s*2.704
                m.box((middle,.167,.364),(.586,.369,.337),'moss')
                m.box((middle,.397,.375),(.571,.094,.396),'ivory')
                m.box((middle,4.578,.371),(.582,.211,.317),'stone')
                m.box((middle,4.748,.399),(.591,.114,.407),'ivory')
                for i,x in enumerate((2.552,2.833)):
                    m.lathe(s*x,.411,[(.321,.137,'shadow'),(.551,.161,'stone'),
                        (.654,.134,'ivory'),(.736,.091,'moss'),(4.086,.092,'stone'),
                        (4.169,.107,'ivory'),(4.248,.132,'moss'),
                        (4.356,.159,'stone'),(4.511,.154,'ivory')],6)
                    m.box((s*x,4.374,.536),(.096,.147,.089),'gold' if i else 'copper')
                m.lathe(s*2.786,.351,[(4.813,.167,'stone'),(5.077,.118,'ivory'),
                    (7.889,.103,'stone'),(8.061,.167,'ivory'),(8.257,.137,'moss')],6)
                for i in range(3):
                    x=s*(1.17+.648*i)
                    m.pane(x,.332,9.117,.231,10.368,10.969,'black',3)
                    m.arch(x,9.147,.221,10.371,10.969,
                            [(0,.305,'shadow'),(.07,.392,'stone'),(.107,.309,'ivory')],3)
            m.box((0,8.994,.358),(5.991,.177,.177),'stone')
            m.box((0,11.169,.362),(5.987,.216,.239),'ivory')
            m.disk(0,10.044,.327,.87,'black',16)
            m.ring(0,10.044,[(.662,.326,'iron'),(.731,.399,'gold'),
                  (.793,.433,'stone'),(.924,.311,'shadow')],16)
            m.ring(0,10.044,[(.194,.33,'iron'),(.234,.445,'copper'),
                  (.316,.428,'gold'),(.367,.328,'iron')],12)
            for j in range(8):
                a=tau*j/8
                m.span((.33*sin(a),10.044+.33*cos(a),.363),
                       (.713*sin(a),10.044+.713*cos(a),.363),.084,.111,'gold')
    return m


def votives(seed):
    """Trays of wax catch the tears that run down the sides of each tall candle."""
    from random import Random
    from keep_mesh import radial
    rng=Random(51364+seed*837)
    m=Mason()
    m.box((0,-.939,0),(2.21,.144,.952),'shadow')
    m.box((0,-.857,0),(2.193,.067,.932),'stone')
    m.box((0,-.733,0),(2.074,.243,.811),'iron')
    for s in (-1,1):
        m.box((0,-.624,s*.414),(2.103,.059,.067),'gold')
        for i in range(7):
            x=(i-3)*.286
            with m.at(x,-.746,s*.418,pi if s<0 else 0):
                m.disk(0,0,0,.094,'lead',8)
            m.box((x-.133,-.728,s*.418),(.034,.254,.062),'stone')
            m.box((x,-.741,s*.433),(.067,.068,.071),'gold')
    m.box((0,-.578,0),(2.24,.099,.96),'stone')
    m.box((0,-.488,0),(2.227,.061,.942),'lead')
    for s in (-1,1):
        m.box((0,-.443,s*.449),(2.236,.05,.062),'gold')
        m.box((s*1.091,-.443,0),(.068,.056,.888),'gold')
    for j in range(3):
        count=5 if j==1 else 6
        for i in range(count):
            x=.347*(i-(count-1)*.5)+rng.uniform(-.041,.041)
            z=(j-1)*.287+rng.uniform(-.029,.029)
            h=rng.uniform(-.331,.327)+(2-j)*.119
            r=rng.uniform(.064,.112)
            if j==1 and i in (0,4):
                r=.123
                h=.521+rng.uniform(-.061,.084)
            m.lathe(x,z,[(-.466,r+.039,'lead'),(-.433,r+.062,'gold'),
               (-.391,r+.013,'ivory'),(h-.091,r,'ivory'),(h-.013,r*.861,'ivory'),
               (h,r*.584,'ivory'),(h-.024,r*.321,'stone')],6)
            for k in range(2 if h>.071 else 1):
                a=rng.uniform(-1.361,1.361)+(pi if j==0 else 0)
                fall=min(rng.uniform(.077,.297),h+.409)
                m.pipe(radial(x,z,h-.04,r*.792,a),
                       radial(x,z,h-fall,r*.992,a),.022,'ivory',4,tip=.009)
            if h>.158:
                m.lathe(x,z,[(h-.195,r*1.029,'shadow'),
                       (h-.172,r*1.031,'gold')],6,caps=False)
            m.lathe(x+.009,z,[(h-.031,.016,'iron'),(h+.029,.01,'iron'),
                     (h+.063,.027,'ember'),(h+.102,.023,'ember'),
                     (h+rng.uniform(.161,.197),.003,'ember')],5)
    return m
