"""The last pear. A vitreous centre, dead skin, cracks and needled gilding."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import add, mul
from grove.carve import GILT, RIND, stem
from grove.shell import face_angle
from grove.spurs import blade

from .roots import rind
from .shared import BLOODWOOD, COAL, RESIN, SAP, THORN


FRUIT=[
    (.081,.926,-3.048,.164),(.079,1.523,-3.074,.243),
    (.013,1.836,-3.004,.356),(-.035,2.035,-2.998,.504),
    (-.072,2.171,-2.978,.638),(-.087,2.392,-2.998,.756),
    (-.056,2.683,-3.024,.774),(-.032,2.993,-3.039,.693),
    (.046,3.349,-2.999,.579),(.092,3.543,-2.945,.461),
    (.146,3.824,-2.931,.328),(.131,4.006,-2.982,.236),
    (.072,4.179,-3.039,.134),(-.006,4.313,-3.081,.047),
    (-.049,4.464,-3.141,.012)]


def worn(p,ring,angle,t):
    a=angle-.62*ring.run
    lobes=.042*cos(a*3+1.12)+.053*sin(5*a+.572)+.021*sin(9*a+2.581)
    brittle=.009*sin(25*a+.7*ring.run)+.008*cos(17*a+2.61*t)
    scale=ring.radius*(lobes+brittle+.011*sin(31*t+a*3))
    return add(p,mul(ring.spoke(angle),scale))


def fissures(yard,limb,rng):
    """Fractures turn around inclusion lines. A few have been rejoined."""
    for k in range(23):
        i=rng.uniform(.27,.783)
        a=rng.uniform(.088,.427)*(-1 if k%2 else 1)
        width=rng.uniform(.004,.012)
        length=rng.uniform(.116,.294)
        count=rng.randint(12,21)
        line=[]
        for j in range(count):
            u=j/(count-1)
            t=min(.917,i+length*u)*(len(limb.skin)-1)
            theta=a+face_angle(limb.stations[round(t)])
            radius=width*(.041+sin(tau*.5*u)**.811)
            point=limb.offset(t,theta,-width if j in (0,count-1) else -radius*.27)
            line.append((*point,radius))
            a+=rng.uniform(-.012,.011)
        stem(yard,line,5,GILT if k%3 else COAL,'inclusion')


def calyx(yard,rng,index):
    """Papery leaves of the old calyx, trapped against the amber."""
    a=tau*(index+rng.uniform(-.21,.19))/9
    lift=rng.uniform(.43,1.26)
    start,wind=rng.uniform(1.302,1.82),rng.uniform(-.281,.267)
    nodes=[]
    for u,r,w in [(0,.18,.122),(.235,.407,.142),(.45,.672,.073),
                  (.62,.808,.051),(.79,.875,.032),(.93,.861,.019),(1,.781,.004)]:
        angle=a+wind*u+.073*sin(u*6)
        y=start+u*(2.021-start)+lift*u**1.67
        x,z=r*cos(angle)-.137*u,r*sin(angle)-3.019
        nodes.append((x,y,z,w))
    b=rind(yard,rng,nodes,sides=15,pitch=.076,fray=3,
           material=(THORN,RIND,BLOODWOOD)[index%3],name='calyx')
    trace=[]
    start=face_angle(b.stations[len(b.skin)//2])
    for j in range(1,len(b.skin)):
        p=b.offset(j,start+.044*sin(j/5),.004)
        trace.append((*p,.008-.005*j/len(b.skin)))
    stem(yard,trace,6,GILT,'cut edge')


def amber(yard):
    rng=Random(563971)
    heart=stem(yard,FRUIT,39 if yard.draft else 69,RESIN,'amber',
               step=.103 if yard.draft else .053,twist=.038,phase=.127,
               profile=worn,cap=True)
    fissures(yard,heart,rng)
    for i in range(9):
        calyx(yard,rng,i)
    # The stalk on the upper calyx curls back toward the wall.
    path=[(.109,3.847,-3.043,.089),(.184,4.077,-2.932,.062),
          (.168,4.211,-3.001,.041),(.281,4.384,-3.012,.027),
          (.327,4.647,-2.94,.014),(.386,4.768,-2.939,.005)]
    stem(yard,path,8,THORN,'twig',step=.062,flutes=.839,cap=True)
    for j in (2,3,4):
        blade(yard,path[j][:3],(.45,.714,.147),(1,-.22,.19),.211,.212,.142,GILT,True)


def spark(yard):
    """The last luminous sap climbs the lip of the cup. Its light goes
    out in place with this vein when the tree is severed.
    """
    path=[(.013,1.928,-2.889,.011),(.097,2.043,-2.554,.027),
          (.168,2.174,-2.377,.028),(.203,2.379,-2.248,.021),
          (.179,2.551,-2.294,.014),(.213,2.733,-2.436,.003)]
    stem(yard,path,8,SAP,'sap',step=.059,flutes=.733,cap=True)
