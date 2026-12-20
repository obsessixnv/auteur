"""Forged supports for the little trained tree on the parapet."""

from math import atan2, pi, sin, tau

from authoring.architecture.space import add, mul, sub, unit
from .carve import GILT, lerp, stem
from .offerings import IRON
from .spurs import BRASS, collar

# Seat X, station Z, head X and height. The feet rest on the level capstone.
# Two offset knees at either end take the sideways thrust of the branches.
POSTS = ((.347,-2.548,.322,1.517), (.104,-1.147,.052,1.972),
         (.025,.811,.177,2.053), (-.203,1.854,.294,1.205))


def fleuron(yard, p):
    """Split a short vertical bar into a central thorn and two folded wings."""
    for sign in (-1,1):
        wing = [(.027,.04,.021),(.051,.102,.017),(.086,.126,.024),(.111,.121,.023),
                (.126,.091,.018),(.117,.065,.012),(.094,.057,.003)]
        stem(yard,[(*add(p,(-.011*z,y,sign*z)),r) for z,y,r in wing],5,IRON,
             'folded fleur',step=.039)
    spear = [(0,.048),(.032,.036),(.105,.026),(.167,.051),
             (.209,.047),(.274,.021),(.347,.002)]
    stem(yard,[(*add(p,(0,h,.005*h)),r) for h,r in spear],6,IRON,'bud finial',cap=True)
    collar(yard,p,.049,.0087,GILT,10)
    collar(yard,add(p,(0,.037,0)),.037,.0079,BRASS,10)


def frame(yard):
    nodes = []
    for x,z,head,h in POSTS:
        foot = [(-.041,.083),(.046,.089),(.061,.098),(.083,.098),(.087,.074),
                (.134,.062),(.147,.067),(.16,.049)]
        stem(yard,[(x,y,z,r) for y,r in foot],8,IRON,'footing')
        collar(yard,(x,.087,z),.082,.011,BRASS,10)
        midpoint = .408 + .489*(h-.55)
        path = [(x,.137,z,.047),(x,.174,z,.043),
                (x*.79+head*.21,.213,z,.039),
                (x*.18+head*.82,.308,z,.043),(head,.349,z,.04),
                (head,.411,z,.031),(head,.46,z,.027),(head,midpoint,z,.029),
                (head,h-.132,z,.025),(head,h-.103,z,.044),
                (head,h-.011,z,.042),(head,h+.036,z,.053)]
        stem(yard,path,8,IRON,'stanchion',flutes=.31)
        for y,r in ((.167,.052),(.359,.046),(midpoint,.038),(h-.104,.046)):
            q = x if y<.19 else head
            collar(yard,(q,y,z),r,.0083,BRASS,9)
        # A bent strap returns to the socket to brace the overhang.
        if abs(x-head)>.128:
            bar = [(x,.112,z,.023), (x,.196,z,.016),
                   (x*.84+head*.16,.28,z,.013),
                   (x*.47+head*.53,.365,z,.016),
                   (x*.14+head*.86,.438,z,.014), (head,.536,z,.021)]
            stem(yard,bar,5,IRON,'return brace',step=.083)
        nodes.append((head,h-.044,z))
        fleuron(yard,(head,h+.04,z))
    for i,(p,q) in enumerate(zip(nodes,nodes[1:])):
        sway = (.033,.047,-.045)[i]
        shoulder = []
        for j in range(10):
            t = j/9
            x,y,z = lerp(p,q,t)
            shoulder.append((x+sway*sin(t*3.14),y+.036*sin(t*3.14),z,.016))
        stem(yard,shoulder,6,IRON,'bow rail')
        # A smaller hoop stiffens each shoulder at the post.
        for a,b in ((p,q),(q,p)):
            path = []
            for u,v,r in ((0,-.224,.013),(.033,-.156,.009),(.079,-.101,.012),
                          (.182,-.034,.009),(.286,.023,.014)):
                x,y,z = lerp(a,b,u)
                path.append((x+sway*sin(u*3.14),y+v,z,r))
            stem(yard,path,5,BRASS,'spandrel')


# Three tiers run along Z. On the north side the two low branches
# tuck behind the uprights. The top bud escaped the last tie.
TIERS = {
    3: [
        (.046,.371,-.746,.052), (.128,.396,-.973,.052),
        (.187,.458,-1.205,.048), (.25,.309,-1.376,.037),
        (.216,.34,-1.621,.036), (.281,.298,-1.795,.033),
        (.306,.348,-2.039,.024), (.356,.361,-2.263,.02),
        (.428,.384,-2.433,.018), (.433,.425,-2.663,.011),
        (.487,.48,-2.881,.003)],
    4: [
        (.048,.502,-.347,.047), (.035,.539,-.087,.051),
        (.086,.533,.176,.046), (.057,.524,.393,.04),
        (.039,.465,.644,.033), (.046,.592,.834,.03),
        (.128,.631,1.09,.027), (.192,.587,1.331,.021),
        (.162,.574,1.552,.019), (.188,.686,1.813,.012),
        (.245,.601,2.069,.003)],
    6: [
        (.03,.975,-.831,.053), (.168,1.045,-1.05,.047),
        (.192,1.031,-1.206,.046), (.16,1.067,-1.411,.043),
        (.216,.965,-1.577,.035), (.245,.921,-1.744,.031),
        (.31,.983,-1.932,.029), (.303,.973,-2.133,.022),
        (.401,.952,-2.322,.015), (.431,.934,-2.503,.011),
        (.487,.985,-2.682,.003)],
    7: [
        (.036,.957,-.372,.047), (.075,1.036,-.107,.047),
        (.113,1.1,.168,.043), (.091,1.182,.372,.04),
        (.039,1.115,.637,.032), (.026,1.155,.874,.034),
        (.072,1.221,1.146,.029), (.097,1.083,1.4,.023),
        (.142,1.023,1.638,.019), (.173,1.089,1.954,.011),
        (.231,1.194,2.192,.003)],
    11: [
        (.015,1.634,-.76,.04), (-.038,1.64,-.977,.034),
        (-.056,1.634,-1.135,.03), (-.063,1.653,-1.346,.034),
        (-.021,1.677,-1.585,.026), (-.021,1.704,-1.813,.023),
        (-.049,1.688,-1.996,.022), (-.041,1.649,-2.253,.017),
        (-.064,1.607,-2.485,.014), (-.079,1.514,-2.644,.01),
        (-.084,1.532,-2.907,.003)],
    12: [
        (.014,1.746,-.265,.039), (.009,1.851,-.034,.04),
        (.071,1.781,.19,.034), (.061,1.776,.44,.032),
        (.041,1.857,.65,.025), (.039,1.863,.826,.027),
        (.087,1.738,1.089,.02), (.067,1.647,1.301,.017),
        (.109,1.392,1.57,.013), (.147,1.244,1.794,.01),
        (.194,1.258,2.011,.003)],
}


class Bound:
    """Under a tensioned wire the loose scales press into the bark."""

    def __init__(self,arm):
        self.arm = arm
        self.stations = arm.stations
        self.skin = arm.skin
        self.ties = []

    def clear(self,s):
        i = min(int(s),len(self.stations)-2)
        a,b = self.stations[i:i+2]
        run = a.run+(b.run-a.run)*(s-i)
        return min(abs(run-pin) for pin in self.ties)

    def offset(self,s,turn,rise):
        lift = max(0.,min(1.,(self.clear(s)-.039)/.029))
        return self.arm.offset(s,turn,min(0.,rise)+max(0.,rise)*lift)


def bind(yard, tier, arm):
    """Loop a stay around the uneven bark and clinch it on a brass pin."""
    north = arm.stations[-1].p[2] < 0
    seated = Bound(arm)
    for _,z,x,_ in (POSTS[:2] if north else POSTS[2:]):
        if abs(z)>1.7 and tier>9:
            continue
        rings = arm.stations
        i = next(i for i,row in enumerate(rings) if (row.p[2]<z)==north) - 1
        a,b = rings[i:i+2]
        t = (z-a.p[2])/(b.p[2]-a.p[2])
        seated.ties.append(a.run+t*(b.run-a.run))
        p = lerp(a.p,b.p,t)
        sign = 1 if p[0]>x else -1
        y = p[1]
        rivet = [(x+sign*u,y,z,r) for u,r in
                 ((.018,.009),(.049,.009),(.052,.017),(.058,.016),(.062,.011))]
        stem(yard,rivet,8,BRASS,'rivet',cap=True)
        ring = a if t<.5 else b
        facing = atan2(-sign*ring.side[0],-sign*ring.axis[0])/tau
        width = min(.0051,.251*ring.radius)
        eye = (x+sign*.049,y,z)
        turns = 1.841 if ring.radius>.026 else .817
        sides = round(turns*(16 if yard.draft else 24))
        pitch = turns*width*3.667
        wire = []
        for j in range(sides+1):
            u = j/sides
            theta = facing+.5+turns*(u-.5) if turns<1 else facing+turns*(u-.5)
            s = i+t+pitch*(u-.5)/max(.022,b.run-a.run)
            origin = lerp(rings[int(s)].p,rings[int(s)+1].p,s-int(s))
            point = arm.rind(s,theta)
            spoke = unit(sub(point,origin))
            crown = width*(1.71-.694*sin(pi*u)**18)
            wire.append((*add(point,mul(spoke,crown)),width))
        # Pin the two ends on opposite sides of the shank in the same
        # order they come off the branch, underneath the flared head.
        _,dy,dz = sub(wire[0],wire[-1])
        pin = mul(unit((0,dy*.36,dz)),.0084)
        wire.insert(0,(*add(eye,pin),width))
        wire.append((*sub(eye,pin),width))
        stem(yard,wire,4 if yard.draft else 6,GILT,'lash')
    return seated
