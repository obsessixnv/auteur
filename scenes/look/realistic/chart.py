"""Engraved survey sheet of an imaginary mountain pass."""
from math import hypot, sin, cos, exp
import random
from craft import Mesh, noise, sat, surface, tint, blend
from printing import Press
from stage import PAGE, PAPER, PW, PH, shade, global_point, height, THICKNESS

W,H = 4*PW,4*PH
ink = (52,54,46)
ochre = (140,83,43)
water = (54,112,123)
carmine = (165,31,20)
cream = (234,219,182)


def map_inks():
    p = Press(W,H)
    rng = random.Random(119)
    # A slate-blue lake fed from the high ground.
    for j in range(54,638,2):
        x = 349+88*sin(j*.012)+20*sin(j*.047)+4*sin(j*.127)
        y = 714-j
        w = 3+91*exp(-((y-396)/65)**2)*(.89+.1*sin(.11*y))
        p.stroke((x,y),(x-w,y),3,water,.85)
        if w>5:
            p.stroke((x-2,y),(x-w+2,y),2.6,(111,159,165))
    for k in range(28):
        x,y = rng.randrange(W),rng.randrange(H)
        for _ in range(18):
            q = x+5+rng.random()*5+5*sin(y*.02), y+12+rng.random()*10
            p.stroke((x,y),q,.9,water,.64)
            x,y = q
    def path(points):
        line = []
        for (x,y),(u,v) in zip(points,points[1:]):
            n = int(hypot(x-u,y-v)/5)+1
            for i in range(n):
                line.append((x+(u-x)*i/n+rng.uniform(-1.6,1.6), y+(v-y)*i/n+rng.uniform(-1.6,1.6)))
        for c,r,a in ((cream,7,.6),(carmine,3.8,.93)):
            p.path(line,r,c,a)
    path([(14,534),(138,558),(231,531),(268,487),(310,505),(326,462),(344,451),
          (361,409),(393,374),(363,347),(394,313),(369,285),(399,226),(450,204),
          (438,164),(505,134),(578,143),(668,96),(720,134),(708,167),(749,190),
          (764,232),(813,227),(826,252),(812,269),(831,299),(811,339),(801,386),
          (819,417),(797,467),(831,482),(848,543),(834,585),(843,649)])
    for x,y in [(268,487),(344,451),(399,226),(668,96),(813,227),(819,417)]:
        p.circle(x,y,5,4,carmine)
    # The ascent pencilled in by the owner.
    for x,y in [(398,226),(811,227)]:
        p.path([(x+27*cos(i*.13),y+18*sin(i*.13)+7*cos(i*.13)) for i in range(-4,53)],3,carmine,.9)
    for x,y,msg,h,theta in [
            (253,564,"VAL DES PINS",14,.08),(304,317,"LAC NOIR",13,-.42),
            (329,214,"2517",11,.02),(380,169,"MONT ROUX",15,-.2),
            (706,52,"COL DE BRUME",18,0),(721,195,"2741",12,0),
            (801,189,"AIGUILLE",12,-.25),(827,370,"2135",12,-.16),
            (835,461,"1850",10,.13),(290,436,"1702",11,-.07),
            (142,421,"SAINT LUC",11,.12),(598,640,"GLACIER DU MIDI",14,.04)]:
        p.text(msg,x,y,h,cream,h*.4,theta,alpha=.72)
        p.text(msg,x,y,h,ink,h*.14,theta)
    for i in range(24):
        x,y = rng.randrange(26,W-26),rng.randrange(40,H-39)
        p.text(str(rng.randrange(900,2790)),x,y,7,ink,1,rng.uniform(-.6,.6),alpha=.86)
    for x,y in [(398,226),(811,227),(270,487),(755,71),(179,357)]:
        p.path([(x-7,y+6),(x,y-6),(x+7,y+6),(x-7,y+6)],2.3,ink)
        p.stroke((x,y),(x,y),2,ink)
    for i in range(9):
        x = 36+i*105
        p.stroke((x,21),(x,H-21),1,(98,88,64),.64)
        p.text(str(38+i),x,14,7,ink,1)
    for j in range(7):
        y = 33+j*105
        p.stroke((22,y),(W-22,y),1,(98,88,64),.64)
    for a,l in ((21,1.8),(16,1)):
        p.path([(a,a),(W-a,a),(W-a,H-a),(a,H-a),(a,a)],l,ink,.88)
    return p


def chart():
    p = map_inks()

    def sample(i,j,u,v):
        a,b = (u-.5)*PW,(v-.5)*PH
        x,z = global_point(a,b,PAPER,PAGE)
        n = noise(.027*a,.029*b)
        l = noise(.097*a,.084*b)
        t = noise(.266*a,.24*b)
        height = (5.5*n+1.32*l+.35*t+3.1*sin(.05*a+.024*b)+.018*a-.022*b
                  +4*exp(-((a-78)**2+(b+17)**2)/250))
        forest = sat((-height-1.6+noise(a,b)*.75)*8)
        gain = .96+.04*n+.034*t+.042*noise(a*2.35,b*3.1)
        if 21 < i < W-21 and 21 < j < H-21:
            rgb = blend(cream,(144,164,119),forest*.75)
            d = abs(height-round(height))
            major = round(height)%5==0
            c = sat((.18-d)*6.5)
            rgb = blend(rgb,ochre,c*(.78 if major else .48))
        else:
            rgb = cream
        rgb = p.colour(i,j,rgb)
        k = shade(x,z)
        crease = min(abs(a+41),abs(a-14))
        wear = sat(1.3-2*crease)
        edge = min(PW/2-abs(a),PH/2-abs(b))
        rgb = blend(rgb,(250,235,194),wear*.37)
        gain *= .81+.19*sat(edge/3)
        gain *= 1-.17*exp(-crease*.66)
        return tint(rgb,k*gain),204,0,3*t,4*l
    surface("chart",W,H,sample)


def sheet():
    def leaf(i,j,u,v):
        x,z = global_point(PW*(u-.5),PH*(v-.5),PAPER,PAGE)
        return (x,height(x,z),z),(.001+.998*u,.001+.998*v)
    m = Mesh()
    nx,ny = 88,66
    m.grid(nx,ny,leaf)
    # The folded sheet has a thin visible edge where it lifts off the table.
    # Reuse the exact border samples so the four strips meet the top panel.
    for index,n in enumerate((nx,ny,nx,ny)):
        def edge(i,j,t,d):
            u,v = ((t,1),(1,(n-i)/n),((n-i)/n,0),(0,t))[index]
            (x,y,z),(a,b) = leaf(i,j,u,v)
            du,dv = ((0,-1),(-1,0),(0,1),(1,0))[index]
            return (x,y-d*THICKNESS,z),(a+du*d*.003,b+dv*d*.003)
        m.grid(n,1,edge)
    m.save(2,"survey",(0,0,0),"chart","Folded contour survey with inked trail and a lakeside ascent")
