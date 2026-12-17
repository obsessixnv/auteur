"""Rain-scored parapets and hammered bar stock along the Funeral Road."""
from math import pi, sin

from workshop import art
from keep_mesh import radial
from keep_march_grille import pin
from keep_march_quarry import Quarry


BED_Z=-.261
SHAFT_Z=-.183


class Rail(Quarry):
    """Shear the stone bed, its iron tenons and shading normals together."""
    def __init__(self,width,slope,style):
        super().__init__(2541+round(width*1000)+round(slope*10000)+style)
        self.slope=slope

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        tilted=[(x,y+self.slope*x,z) for x,y,z in points]
        if normals:
            normals=[art.unit((x-self.slope*y,y,z)) for x,y,z in normals]
        super().face(tilted,mat,flip,normals,uvs)


def pier(m,x,width):
    """Blind Gothic panels on the sheltered stretches of the viaduct."""
    m.box((x,.606,-.255),(width-.012,.573,.564),'shadow')
    m.box((x,.906,-.269),(width-.016,.137,.651),'slate')
    m.stone(x,.901,.063,width-.019,.112,.116,
            m.rng.choice(('sill','moss','stain')),.011,chip=.042)
    m.stone(x,.253,1.026,width-.023,.589,.078,
            m.rng.choice(('stone','moss','slate')),.014,flat=True,chip=.071)
    m.arch(x,.354,.144,.579,.841,[(0,.023,'lead'),(.032,.086,'iron'),
           (.078,.07,'sill'),(.097,.024,'slate')],5)
    m.pane(x,.031,.351,.143,.584,.824,'black',6)


def rail(m,width,damaged):
    count=max(1,round(width/.234))
    gap=width/count
    # The outer handrail slumps where the procession's cart broke through.
    for i in range(count):
        x=-width*.5+gap*(.5+i)
        if damaged and .27*count<i<.72*count:
            if i%3==0:
                m.pipe((x,.331,-.215),(x-.089,.543,-.416),.028,'iron',5)
            continue
        post=i%5==0
        top=1.199+(.238 if post else .044*sin(i*1.651))
        if damaged:
            top-=.41*sin(pi*i/count)**2
        # Square forged spindles enter their stones through a lead collar.
        profile=[(.284,.066,'shadow'),(.441,.062,'iron'),(.532,.031,'lead'),
                (top-.168,.031,'iron'),(top-.142,.057,'copper' if post else 'lead'),
                (top-.101,.032,'iron'),(top-.06,.053,'lead'),(top+.098,.004,'iron')]
        # One quad closes each square end. The lower end sits inside the coping.
        m.lathe(x,SHAFT_Z,profile,4,caps=False)
        for end,order in ((0,-1),(-1,1)):
            y,r,finish=profile[end]
            corners=[radial(x,SHAFT_Z,y,r,pi*(.5*k-.25)) for k in range(4)]
            m.face(corners[::order],finish)
        if post:
            m.box((x,.406,-.171),(.129,.133,.149),'iron')
            pin(m,x,.411,-.092,.029,'copper')
            for side in (-1,1):
                k=i+side
                if k<0 or k>=count or damaged and .27*count<k<.72*count:
                    continue
                m.span((x,.431,-.201),(x+side*gap,.834,-.192),.029,.031,'iron')
        elif not damaged and i%2 and i<count-1:
            m.span((x,.493,-.152),(x+gap,.831,-.16),.026,.028,'iron')
            m.span((x+gap,.496,-.148),(x,.824,-.158),.026,.028,'iron')
    for i in range(2 if damaged else 1):
        dx=width*(.23 if damaged else 1.)
        x=(width-dx)*(i-.5)
        m.box((x,.49,-.205),(dx,.055,.086),'iron')
        if damaged:
            m.span((x-.5*dx,.9+i*.12,-.175),
                   (x+.5*dx,1.02-i*.12,-.198),.092,.086,'lead')
        else:
            m.box((x,1.024,-.162),(dx,.056,.076),'iron')


def coping(width,slope,style):
    m=Rail(width,slope,style)
    n=max(1,round(width/.78))
    step=width/n
    m.box((0,-.17,-.265),(width-.02,.37,.659),'shadow')
    for y,h,d in ((-.37,.194,.832),(-.21,.1,.76),(.008,.113,.84)):
        m.box((0,y,BED_Z),(width-.002,h,d),'shadow' if y<0 else 'slate')
    m.box((0,.169,-.229),(width-.008,.257,.638),'shadow')
    # Place the upper work over the spine of the stone bed, clear of the path.
    setback=BED_Z-SHAFT_Z
    for i in range(n):
        x=-width*.5+step*(.5+i)
        m.stone(x,.171,.136,step-.015,.223,.126,
                m.rng.choice(('moss','sill','slate','stain')),.012,chip=.041)
        m.stone(x,.194,.369,step-.011,.73,.106,
                m.rng.choice(('slate','sill','stone','stone','moss')),.015,
                flat=True,chip=.062,edge='slate')
        if style==2 and i%4!=3:
            with m.at(0,0,setback):
                pier(m,x,step)
    if style!=2:
        with m.at(0,0,setback):
            rail(m,width,style==1)
    return m
