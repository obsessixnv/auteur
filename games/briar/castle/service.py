"""On the far side of the press, the catch and the two falls of the load chain."""

from math import atan2, cos, degrees, hypot, radians, sin
from json import JSONDecoder
from random import Random

from . import carving, method, objects, site
from .mason import along, block, bond, group, line, piece, radial, turn


def dog(x,y,z,scale=1):
    return turn("gilt",(x,y,z),[(.034*scale,-.012),(.036*scale,.005),
                 (.029*scale,.021),(.018*scale,.024)],8,rotate=(90,0,0),smooth=False)


def catch(t,x,y,z):
    # The plates, guides and cabling remain fixed. The cog, pawl,
    # shaft and handle share a pivot just forward of the brass backplate.
    score = objects.SCORE.with_name("14-crank.ts").read_text()
    action = JSONDecoder().raw_decode(score.split("const briarCrank = ",1)[1])[0]
    axis = action["pivot"]
    angle = radians(action["start"])
    centre = (x,y+axis["y"],z+.767)
    foot = (x-axis["x"],y,centre[2]-axis["z"])
    r, forward = action["radius"], action["gripZ"]-axis["z"]
    grip = (-r*sin(angle),r*cos(angle),forward)
    fixed = [
        block("plinth",(0,1.017,.402),(1.782,2.079,.324),.071),
        block("oak",(0,1.192,.565),(1.493,1.804,.114),.03),
        block("iron",(0,1.241,.616),(1.018,1.428,.046),.022),
        block("copper",(0,1.238,.637),(.964,.961,.041),.026,rotate=(0,0,45)),
        block("calcite",(0,2.079,.456),(1.918,.147,.56),.028),
        block("basalt",(0,.166,.484),(1.906,.344,.431),.047),
        objects.torc("gilt",(0,1.238,.652),.544,.029,rotate=(90,0,0)),
        objects.torc("iron",(0,1.238,.684),.41,.054,rotate=(90,0,0)),
        turn("iron",(0,1.238,.661),[(.369,-.04),(.364,.012),(.336,.073)],24,rotate=(90,0,0)),
        group((0,2.122,.527),method.stem((0,.026,.024),.674)),
        group((0,1.238,.663),[group((0,0,0),[dog(0,.462,0,.736)],
                                     repeat=dict(count=12,turn=(0,0,30)))]),
    ]
    spindle = [
        turn("iron",(0,0,0),[(.292,-.073),(.301,.003),(.216,.04),
             (.122,.074),(.116,.127),(.088,.151)],18,rotate=(90,0,0)),
        turn("copper",(0,0,0),[(.131,.037),(.144,.108),(.098,.167),(.077,.174)],
             8,smooth=False,rotate=(90,0,0)),
        group((0,0,0),[
             block("iron",(0,.296,-.025),(.049,.109,.064),.011),
             dog(0,.217,.022,.622)],repeat=dict(count=21,turn=(0,0,360/21))),
        block("iron",(0,.218,.173),(.094,.621,.097),.023),
        line("copper",(0,0,.203),[(-.052,.078,0),(-.044,.303,0),(-.046,.438,.027),
             (0,.497,.053),(.046,.438,.034),(.044,.303,0),(.051,.076,0)],.011,7,cubic=5),
        dog(0,0,.22,1.132),
        turn("oak",(0,r,forward),[(.049,-.214),(.04,-.19),(.03,-.176),(.027,-.116),(.027,.104),
             (.031,.132),(.04,.161),(.041,.183),(.057,.206)],12,rotate=(90,0,0)),
        objects.torc("copper",(0,r,forward+.144),.034,.008,rotate=(90,0,0)),
        turn("gilt",(0,r,forward+.199),[(.065,-.047),(.073,.017),
             (.082,.044),(.058,.067)],12,rotate=(90,0,0)),
        objects.torc("gilt",(0,r,forward+.264),.097,.017),
    ]
    for s in (-1,1):
        for i in range(3):
            fixed.append(dog(.591*s,.647+i*.598,.623))
        fixed += [
            turn("iron",(.714*s,.34,.589),[(.108,0),(.113,.148),(.077,.203),
                 (.068,1.513),(.117,1.617),(.121,1.76)],8,smooth=False),
            group((s*.649,2.141,.387),carving.droplight()),
            block("copper",(s*.647,2.128,.387),(.325,.071,.39),.015),
            line("iron",(0,0,0),[(s*.226,1.294,.714),(s*.307,1.604,.689),
                 (s*.411,2.08,.633),(s*.41,3.951,.652)],.024,6),
            turn("copper",(s*.41,3.462,.548),[(.143,-.044),(.132,.073),(.083,.142)],
                 14,rotate=(90,0,0)),
        ]
    at = (x,y,z)
    key = t.hook(centre,"catch_bar",foot=foot,grip=grip)
    t.geometry("ironcrank",[dict(at=(0,0,0),items=spindle,rotate=[0,0,action["start"]])],at=centre,parent=key)
    t.geometry("crankcase",fixed,at=at)
    t.light((x,y+2.516,z+1.039),(1,.624,.244),14379,5.375)
    t.box((x,y+1.087,z+.724),(1.591,2.285,.443),"metal")


def tie(m,p,q,w,d=None):
    """Sawn timber facing along Z."""
    x,y,z = p
    a,b,c = q
    a,b = a-x,b-y
    if abs(c-z)>.002:
        raise ValueError("Check the two faces of the truss")
    return block(m,(x+a/2,y+b/2,z),(hypot(a,b),w,d or w),min(.022,w*.15),
                 rotate=(0,0,degrees(atan2(b,a))))


def truss(width,high):
    span = width/2
    web = [block("oak",(0,8.107,0),(width,.463,.372),.036),
           block("iron",(0,7.912,-.039),(width,.075,.427),.014),
           turn("oak",(0,8.008,0),[(.154,-.343),(.227,-.163),(.237,.157),
                (.155,.277),(.141,high-4.348)],8,smooth=False)]
    for s in (-1,1):
        toe, crown = (s*(span-.234),high+.057,0),(0,high+3.867,0)
        web += [
            tie("oak",toe,crown,.335,.384),
            tie("oak",(s*3.294,8.247,0),(s*1.831,high+2.691,0),.205),
            tie("oak",(s*(span-.584),5.557,0),(s*4.012,8.122,0),.311),
            tie("oak",(s*(span-.438),7.144,0),(s*2.319,8.129,0),.221),
            tie("oak",(s*4.78,8.12,0),(s*4.78,high+1.419,0),.185),
            block("oak",(s*(span-.503),high-.802,0),(.344,3.154,.524),.019),
            turn("plinth",(s*(span-.563),5.427,0),[(.104,-1.333),(.247,-.524),
                (.347,-.442),(.362,-.143),(.335,.01),(.274,.093),(.247,2.736)],
                8,smooth=False),
            block("copper",(s*3.48,8.097,0),(.189,.572,.451),.014),
        ]
        for face in (-1,1):
            web.append(group((s*4.78,8.097,face*.208),[
                block("iron",(0,0,0),(.59,.352,.055),.012),
                dog(-.209,.038,.029),dog(.209,-.038,.029),
                dog(0,0,.028,1.452)],180 if face<0 else 0))
    return web


def lamphole(x,z):
    from grove.boughs import ARMS, OFFERINGS
    arm, station = next(o[:2] for o in OFFERINGS if o[0]=="choir")
    u,_,v,_ = ARMS[arm][station]
    tree = site.MOTHER
    return (tree["at"][0]+tree["scale"]*u-x,tree["at"][2]+tree["scale"]*v-z)


def collar(x,z,y,incline):
    """Four open courses, enough room for chain, articulated bearing and collar."""
    a = radians(incline)
    casing = [objects.torc("copper",(0,.072,0),.398,.041,rotate=(0,0,incline)),
              objects.torc("copper",(0,-.091,0),.327,.037,rotate=(0,0,incline)),
              objects.torc("gilt",(0,.51,0),.204,.028,count=20),
              objects.torc("copper",(0,.592,0),.171,.034,count=20)]
    for s in (-1,1):
        for u,w in [(.352,.824),(.425,.097)]:
            if u<.4:
                p,q,du,dv = 0,s*u,.938,.13
            else:
                p,q,du,dv = s*u,0,w,.638
            casing.append(block("copper",(p,.079+p*sin(a)/cos(a),q),(du,.079,dv),.018,
                                 rotate=(0,0,incline)))
    # An open hood of overlapping plates, flared toward the roof.
    for i in range(18):
        theta = 360*i/18
        slope = .383*sin(radians(theta))*sin(a)/cos(a)
        edge = -.054+slope
        rise = .528-edge
        casing.append(group((0,0,0),[
            block("copper",(0,edge+.5*rise,.293),
                  (.161,hypot(rise,.217)+.063,.039),.009,
                  rotate=(-degrees(atan2(.217,rise)),0,0)),
            turn("gilt",(0,edge+.192,.376),[(.023,0),(.02,.037),(.008,.045)],7,
                 rotate=(61,0,0))],theta))
    return group((x,y,z),casing)


def roof(t,x,y,z,width,length,high):
    # A pitch runs north and south. One run of slate has slid away from
    # the eastern slope. There is still a narrow opening to the night sky.
    span = width/2+.752
    incline = degrees(atan2(4.109,span))
    total = hypot(span,4.109)
    u,vv = lamphole(x,z)
    r = .326
    rng = Random(48644)
    parts = [block("oak",(0,high+3.861,0),(.48,.496,length+.661),.025),
             block("copper",(0,high+4.083,0),(.351,.238,length+1.104),.024)]
    for s in (-1,1):
        for i in range(12):
            h = i/12
            w = total/12
            for j in range(5):
                if s>0 and (5<=i<=7 and j==2 or i==6 and j==1):
                    continue
                v = h+1/24
                a = s*span*v
                b = high+4.107*(1-v)
                d = (length+1.174)/5
                tilt = (0,rng.uniform(-.234,.234),-s*incline+rng.uniform(-1.77,.074))
                back = (j-2)*d
                if abs(a-u)>span/24+r or abs(back-vv)>d/2+r:
                    parts.append(block("slate",(a,b,back),(w+.114,.146,d+.018),.017,rotate=tilt))
                    continue
                west,east = a-span/24-.036,a+span/24+.036
                for l,q,n,f in [(west,east,back-d/2-.009,vv-r),
                                (west,east,vv+r,back+d/2+.009),
                                (west,min(east,u-r),vv-r,vv+r),
                                (max(west,u+r),east,vv-r,vv+r)]:
                    if q-l<.018 or f-n<.018:
                        continue
                    cx=(q+l)*.5
                    parts.append(block("slate",(cx,high+4.107*(1+cx/span),(n+f)*.5),
                        ((q-l)/cos(radians(incline)),.146,f-n),.008,rotate=(0,0,incline)))
        for h in (.18,.44,.69,.873):
            parts.append(block("oak",(s*span*h,high+4.107*(1-h)-.285,0),
                (.126,.317,length+.512),.02,rotate=(0,0,-s*incline)))
        parts += [
            block("copper",(s*span,high-.079,0),(.162,.207,length+1.347),.019),
            block("oak",(s*(width/2-.276),high-.043,0),(.657,.355,length+.218),.028),
            piece("panel","basalt",(0,high,s*(length/2-.046)),
                  points=[(-width/2,-.12),(width/2,-.12),(0,3.982)],depth=.427),
        ]
    for i in range(5):
        d = (i-2)*(length-.284)/4
        parts.append(group((0,0,d),truss(width,high)))
    parts.append(collar(u,vv,high+4.107*(1+u/span),incline))
    t.geometry("winterroof",parts,at=(x,y,z))
    for i,s in enumerate((-1,1)):
        a,b = x+4.103*s,z+3.072*s
        linefall(t,"fall"+str(i),(a,y+7.86,b),21+i*7)
    t.light((x+3.318,y+8.611,z-.807),(.578,.745,1),53932,12.433)


def linefall(t,name,at,count):
    # Light from the missing slate catches the chain in two places.
    pieces = [
        block("iron",(0,.184,0),(.204,.616,.501),.023),
        turn("iron",(0,0,0),[(.246,-.085),(.199,-.05),(.201,.043),(.251,.079)],
             18,rotate=(90,0,0)),
        dog(0,0,.087,1.558),
        objects.torc("copper",(0,0,.074),.189,.028,rotate=(90,0,0),count=22),
    ]
    l = count*.113
    for s in (-1,1):
        for i in range(count):
            pieces.append(objects.link((s*.195,-.113*i,0),i%2,.085))
        pieces.append(line("iron",(s*.195,-l+.041,0),
            [(0,0,0),(0,-.071,0),(-s*.181,-.144,0)],.027))
    pieces += [line("iron",(0,-l,0),[(0,-.094,0),(0,-.233,0),(-.061,-.303,-.124),
        (-.138,-.543,-.122),(-.029,-.635,.021),(.094,-.57,.156),(.141,-.395,.122)],
        .047,7,cubic=9,end_radius=.009),
        turn("copper",(0,-l-.142,0),[(.036,-.112),(.071,-.073),(.074,.042)],8)]
    t.geometry(name,pieces,at=at)
