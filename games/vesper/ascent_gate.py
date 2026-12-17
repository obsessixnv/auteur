"""Last shrine on the ascent. A stair through the old dial opens onto the bell roof."""
from math import cos, pi, sin, tau

import keep_portal
from keep_castle import Keep
from keep_march_stone import Ashlar, install
from keep_march_ranges import vault
from keep_mesh import lancet
from oculus_mesh import Cast
from ascent_train import oval


def threshold():
    """The passage and the landing beyond the chapter exit share a single sill."""
    m=Ashlar()
    vault(m,0,-2,6.66,-.32,4,8,4)
    for sign in (-1,1):
        m.box((sign*4.864,3.83,-2),(3.069,8.34,4))
    m.box((0,11.67,-2),(12.8,7.34,4))
    for z,side in ((0,1),(-4,-1)):
        m.face([(-6.4,15.34,z),(6.4,15.34,z),(0,19.5,z)][::side])
    for sign in (-1,1):
        m.face([(sign*6.4,15.34,0),(sign*6.4,15.34,-4),
                (0,19.5,-4),(0,19.5,0)][::sign])
    # Player motion and the travelling camera end on the original floor.
    # The first riser starts beyond the back of that floor, at local Z -8.
    d=.426
    for i in range(24):
        m.box((0,.176*i-.148,-8-(i+.5)*d),(7.231,.648,d+.002))
    m.box((0,3.81,-21.734),(9.974,.842,7.224))
    m.box((0,8.613,-25.377),(15.432,17.521,1.201))
    for side in (-1,1):
        m.box((side*4.798,6.441,-14.241),(1.942,16.341,13.119))
        for j in range(5):
            z=-8.226-j*2.997
            y=.917*j
            m.box((side*3.632,y+4.092,z),(.796,10.26,.934))
            m.box((side*3.525,y+.361,z),(.992,.321,1.211))
            m.box((side*3.667,y+5.311,z),(.951,.438,1.192))
        m.box((side*3.612,10.53,-6.183),(1.634,4.864,4.461))
    for j in range(4):
        vault(m,0,-8.224-3.011*j,7.976,-.18,5.576+1.23*j,9.392+1.23*j,.794)
    return m


def beacon():
    """The uppermost grille has lost its lock, but still carries its burning sun."""
    m=keep_portal.gable()
    # Thick candle blocks read even from across the final landing.
    for sign in (-1,1):
        for j in range(5):
            y=.918*j
            x=sign*3.161
            z=-8.257-j*2.997
            m.box((x,y+1.382,z),(.42,2.526,.621),'shadow')
            m.lathe(x,z,[(y+2.151,.253,'iron'),(y+2.311,.313,'gold'),
                    (y+2.487,.352,'lead'),(y+3.031,.163,'ember'),
                    (y+3.391,.02,'amber')],6)
        for j in range(4):
            y=1.337*j
            with m.at(3.783*sign,y,-9.769-j*3.004,-sign*pi/2):
                lancet(m,0,.012,.417,.541,4.147,'moon' if j%2 else 'red')
        m.span((sign*2.99,1.013,-8.027),(sign*2.99,5.232,-18.323),.113,.134,'gold')
    for j in range(24):
        m.box((0,.176*(j+1)-.027,-8-j*.426),(6.869,.042,.053),
              'gold' if j%4==0 else 'lead')
    y,z=7.779,-24.691
    m.disk(0,y,z,4.984,'black',40)
    m.disk(0,y,z+.071,3.379,'rose',48)
    m.ring(0,y,[(3.014,z+.073,'iron'),(3.128,z+.226,'gold'),
                 (3.291,z+.26,'lead'),(3.774,z+.051,'black'),
                 (3.913,z+.278,'gold'),(4.127,z+.179,'shadow')],48)
    for i in range(32):
        a=tau*i/32
        u,v=sin(a),cos(a)
        r=2.86 if i%4 else 3.464
        m.span((.27*u,y+.27*v,z+.154),(r*u,y+r*v,z+.194),.081,.136,'iron')
    m.disk(0,y,z+.37,1.184,'black',24)
    m.disk(0,y,z+.389,.827,'gold',24)
    m.disk(0,y,z+.406,.669,'red',24)
    m.disk(0,y,z+.414,.287,'ember',16)
    return m


class HighKeep(Keep):
    """Reuse the gate's light, clearance and tower mounts exactly."""
    def __init__(self,root,lines):
        super().__init__(root,lines)
        for sheet in ('stone','patina'):
            install(self.models,sheet)

    def _emit(self,group,offset,name,model,spin=0,glow=False,light=None):
        if name=='portal':
            name,model='ascent_threshold',threshold
        elif name=='rose':
            name,model='ascent_beacon',beacon
        return super()._emit(group,offset,name,model,spin,glow,light)


def chapel(kind):
    """Each of the four roadside watches bears a fragment of its owner's instrument."""
    m=Cast()
    m.box((0,-.093,0),(1.391,.573,.604),'nero')
    m.box((0,.204,0),(1.247,.111,.538),'bronze')
    m.box((0,.316,0),(1.044,.181,.469),'slate')
    y=(1.376,1.493,1.187,1.317)[kind]
    m.box((0,.899,0),(.984,1.129,.341),'nero')
    m.arch(0,.381,.381,y,y+.637,[(0,.147,'bronze'),(0,.216,'gold'),
            (.052,.241,'bone'),(.117,.219,'ivory'),(.168,.149,'slate'),
            (.17,-.149,'nero'),(.043,-.19,'bone'),(0,-.19,'bronze')],6)
    for side in (-1,1):
        with m.at(0,0,0,0 if side>0 else pi):
            m.pane(0,.193,.401,.382,y,y+.633,'enamel',6)
            m.ring(0,y,[(.187,.197,'bronze'),(.189,.266,'gold'),
                    (.273,.239,'brass'),(.301,.191,'bronze')],16)
            m.disk(0,y,.211,.076,'flame' if side>0 else 'gold',8)
            with m.at(0,y,.213):
                for i in range(kind+3):
                    oval(m,tau*i/(kind+3),.119,.046,.128,.014,'ivory')
            for j in range(3+kind):
                m.box((0,.476+j*.068,.204),(.383+.11*sin(j*2.78),.027,.023),'bone')
    for i in range(kind+1):
        x=.457-i*.111 if kind%2 else -.447+i*.113
        h=.329+.16*cos(i*4.73+kind)
        m.lathe(x,.263,[(.225,.046,'wax'),(.243+h,.043,'wax'),
                (.274+h,.033,'flame'),(.397+h,.004,'flame')],5)
    return m
