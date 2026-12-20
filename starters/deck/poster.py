"""Draw the Alpine Cup travel poster, racing plates and workshop cards offline."""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"fixtures"/"moonwell"))
from printshop import Press, art, corners, plate, LETTERS

INK="10233c"
PAPER="fff3d4"
GOLD="ffca42"
RED="ff4121"
BLUE="0662e4"
MINT="5ad9ce"
BEND=80
LETTERS["X"]="00 46/06 40"


def rect(p,x,y,w,h,ink):
    p.fill([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],ink)


def flags(p,x,y,n):
    for i in range(6):
        for j in range(3):
            rect(p,x+i*n,y+j*n,n,n,PAPER if (i+j)%2 else INK)


def ridge(p,x,y,w,h,sun,shade):
    p.fill([(x-w,y),(x-.35*w,y-.79*h),(x,y-h),(x+w,y)],sun)
    p.fill([(x-.41*w,y),(x,y-h),(x+w,y)],shade)
    p.fill([(x-.43*w,y-.69*h),(x,y-h),(x+.36*w,y-.64*h),
            (x+.13*w,y-.74*h),(x+.12*w,y-.55*h),(x-.06*w,y-.79*h),(x-.32*w,y-.52*h),
            (x-.24*w,y-.73*h)],PAPER)


def road(name,direction):
    p=Press(680,390,INK,3)
    # Allow for bleed and a small setback behind the moving cutouts.
    rect(p,0,45,680,119,"ffab65")
    rect(p,0,45,680,21,"ff8653")
    p.round(395,88,36,"ffcf5f")
    p.round(395,88,30,"fff1ac")
    for x,y,w in [(28,57,150),(445,72,151),(353,81,90),(390,65,41),(150,68,61)]:
        p.fill([(x,y),(x+w*.74,y-3),(x+w,y)],PAPER)
    for x,h in [(25,48),(92,44),(184,63),(280,43),(477,65),(535,45),(609,57),(674,29)]:
        ridge(p,x,110,95,h,"fc976d","905573")
    for x,h in [(13,48),(132,38),(236,41),(424,28),(545,46),(620,36)]:
        ridge(p,x,119,112,h,"836886","504e79")
    rect(p,0,111,680,100,MINT)
    # Fir woods and snow alongside the pass.
    rng=Random(76)
    for side in (-1,1):
        for j,ink in enumerate(("287886","133c57",INK)):
            end=301-j*25
            for i in range(42):
                dx=rng.uniform(46+j*35,356)
                x=340+side*dx
                y=103+j*14
                h=rng.uniform(4,.13*dx+5)
                p.fill([(x-7-.15*h,y),(x,y-h),(x+8+.15*h,y)],ink)
            p.fill([(340+side*(340-end),y-6),(340+side*340,y-15),
                    (340+side*340,155),(340+side*(340-end),y)],ink)
    rect(p,0,129,680,68,"238593")
    for side in (-1,1):
        p.fill([(340+side*12+direction*BEND,100),(340+side*355,134),(340+side*355,198),(340,198)],"cbefdf")
        for i in range(42):
            x=340+side*rng.uniform(130,364)
            y=rng.uniform(140,193)
            p.line((x,y),(x+side*14,y+3),1.2,"5dc5c3")
    # Follow the same quadratic centre line as the markers and drivers.
    def point(t,back,front):
        return 340+direction*BEND*(1-t)**2+back*(1-t)+front*t,100+98*t
    for half,front,ink in [(26,278,INK),(25,267,RED),(23,239,PAPER),(21,231,"3f556b")]:
        edges=[]
        for sign in (-1,1):
            side=[point(j/36,sign*half,sign*front) for j in range(37)]
            edges.extend(side if sign==-1 else side[::-1])
        p.fill(edges,ink)
    for side in (-1,1):
        for i in range(0,12,2):
            def kerb(j,x):
                return point((j/12)**1.57,24*side,x*side)
            p.fill([kerb(i,240),kerb(i,267),kerb(i+1,267),kerb(i+1,240)],PAPER)
        for slope in (1,1.37,1.62,1.73):
            p.path([point(j/36,side*slope*9,side*slope*65) for j in range(37)],1.3,"34495f")
    # High contrast timing ribbon.
    rect(p,0,0,680,46,INK)
    rect(p,0,45,680,2,GOLD)
    p.title(108,24,"SLIPSTREAM",1.75,PAPER,1.06)
    flags(p,22,25,3)
    flags(p,176,25,3)
    for x,width in [(260,117),(381,115),(497,104),(602,95)]:
        rect(p,x-width/2,19,width,22,PAPER)
    rect(p,0,193,680,197,INK)
    rect(p,0,194,680,2,GOLD)
    for i in range(25):
        x=i*36-124
        p.line((x,365),(x+111,209),11,"162f4b")
    for side in (-1,1):
        flags(p,340+side*297-12,203,4)
        p.line((340+side*28,375),(340+side*259,375),2,"30546b")
    plate(name,p,"Alpine pass with painted spruce, sunset, timing board and striped kerbs")


def coupe(p,x,y,s,body,shade):
    def poly(pts,c):
        p.fill([(x+u*s,y+v*s) for u,v in pts],c)
    def box(a,b,w,h,c):
        rect(p,x+a*s,y+b*s,w*s,h*s,c)
    poly([(-32,32),(-30,16),(-20,12),(-14,1),(14,1),(20,12),(30,16),(32,32)],INK)
    for side in [-1,1]:
        box(side*23-5,24,10,12,INK)
    poly([(-28,22),(-27,16),(-19,13),(-14,2),(14,2),(19,13),(27,16),(28,22)],body)
    poly([(-17,13),(-12,4),(12,4),(17,13)],INK)
    poly([(-14,12),(-11,5),(5,5),(-1,12)],"346483")
    poly([(-12,12),(-6,5),(0,5),(-7,12)],"79acb5")
    for sign in (-1,1):
        box(sign*23-2,9,5,4,body)
        box(sign*13-2,13,4,8,PAPER)
    box(-27,18,54,10,shade)
    box(-27,18,54,2,body)
    for sign in (-1,1):
        box(sign*18-6,21,12,5,INK)
        box(sign*18-5,21.5,10,3.5,"ff531c")
        box(sign*18-5,22,10,1.6,"fff673")
        box(sign*9-1,15,2,4,INK)
        box(sign*14-3,29,6,2.4,"9bc3c6")
    box(-5,22,10,4,GOLD)
    box(-30,14,60,2.5,INK)
    box(-30,14,60,.75,PAPER)


def driver(name,body,shade):
    p=Press(64,36,INK,6)
    coupe(p,32,0,1,body,shade)
    p.export(name)
    m=art.Mesh(name)
    edge=[(13,0),(51,0),(64,14),(64,31),(60,36),(4,36),(0,31),(0,14)]
    # The road markers advance to four times their horizon size.
    # Place the coupes on a closer plane to keep dashes below the tyres.
    m.face([((x-32)/160,(18-y)/160,0) for x,y in edge[::-1]],uv=[(x/64,y/36) for x,y in edge[::-1]])
    m.export(name,"Rear view of the roadster with glass, racing stripes and a low spoiler")


def poster(index):
    label,ground,light=[
        ("COAST","047b7f","90efd2"),("REV","b22526","ff8352"),("APEX","00469c","70cefa"),
        ("TOW","9d3e60","ff976d"),("NITRO","ab2c34","ffd139"),("ICE","12607c","9cf4fc")][index]
    p=Press(138,106,INK,4)
    for d,c in [(0,PAPER),(2,INK),(4,ground)]:
        p.fill(corners(p.w,p.h,d,6),c)
    for i in range(18):
        x=10+i*7
        p.line((x,68),(69,20),1.3,light)
    p.round(69,43,35,light)
    if index==0:
        p.round(78,28,12,PAPER)
        for x,h in [(42,19),(92,27),(61,39)]:
            ridge(p,x,59,32,h,"218985",INK)
        for j in range(4):
            p.path([(x,60+4*j+2*cos(.14*x+j)) for x in range(11,128,3)],2,PAPER)
    elif index==1:
        for r,c in [(31,INK),(27,PAPER),(24,INK)]:p.round(69,44,r,c)
        for i in range(13):
            a=tau*(.395+.06*i)
            p.line((69+24*cos(a),44+24*sin(a)),(69+18*cos(a),44+18*sin(a)),2,RED if i>=9 else PAPER)
        p.fill([(61,53),(70,41),(100,24),(74,47),(66,56)],RED)
        p.round(69,44,4,GOLD)
    elif index==2:
        for width,c in [(19,PAPER),(15,INK)]:
            arc=[(29,76),(80,43),(83,34),(81,26),(73,24),(57,29),(30,28)]
            p.path(arc,width,c)
            for x,y in arc[1:-1]:
                p.round(x,y,width/2,c)
        for u in (81,95):
            p.path([(u,51),(u+9,60),(u,69)],5,GOLD)
    elif index==3:
        coupe(p,89,13,.75,BLUE,"0d42b5")
        coupe(p,53,35,1.12,RED,"bd291d")
        for j in range(3):
            p.line((13,32+j*4),(39+j*4,32+j*4),1.5,PAPER)
    elif index==4:
        p.fill([(26,69),(45,39),(62,13),(113,13),(77,39),(96,39),(42,74),(57,48)],INK)
        p.fill([(48,42),(65,19),(95,19),(65,44),(80,44),(54,62),(64,42)],PAPER)
    else:
        for i in range(6):
            a=i*tau/6
            def pt(x,y):
                return 69+x*cos(a)-y*sin(a),42+x*sin(a)+y*cos(a)
            p.line(pt(0,0),pt(0,31),4,INK)
            p.path([pt(-9,23),pt(0,14),pt(9,23)],3,INK)
        p.round(69,42,7,INK)
        p.round(69,42,4,PAPER)
    rect(p,5,76,128,23,INK)
    p.title(69,81,label,2.14,PAPER,1.04)
    for x in (11,119):
        rect(p,x,86,8,2,light)
    plate(label.lower(),p,"Rally card with a two-ink illustration of "+label.lower())
    return label.lower()


def render(root,world):
    art.MODELS=root/"models"
    art.MODELS.mkdir()
    art.SEED=76
    art.palette()
    for name,direction in [("pass",0),("right",1),("left",-1)]:
        road(name,direction)
    driver("scarlet",RED,"bb2118")
    driver("cobalt",BLUE,"003994")
    names=[poster(i) for i in range(6)]
    def body(key,x,y,z,size,model):
        world.extend([f"{key}.body static",f"{key}.shape box {size} .06",
                      f"{key}.position {x} {y} {z}",f"{key}.model models/{model}.gltf"])
    world.append(f"value.radius {BEND}")
    body(2,0,0,-.5,"17 9.75","pass")
    body(5,0,0,-6,"17 9.75","left")
    body(6,0,0,-7,"17 9.75","right")
    body(3,-1.525,1.075,0,".4 .225","scarlet")
    body(4,1.525,1.075,0,".4 .225","cobalt")
    for i in range(24):
        body(10+i,0,0,-5,"3.45 2.65",names[i%6])
    for key,(x,caption) in enumerate([(260,"LEG {leg}/9"),(381,"BLUE +{pace}"),
                                      (497,"LEAD {lead}"),(602,"HEAT {heat}/5")],40):
        world.extend([f"{key}.label {caption}",f"{key}.position {(x-340)/40} {165/40} -0.44",
                      f"{key}.size .246"])
    dash=Press(4,6,PAPER,5)
    post=Press(4,9,INK,5)
    rect(post,0,0,4,5,PAPER)
    rect(post,0,1,4,2,RED)
    for name,p in [("post",post),("dash",dash)]:
        p.export(name)
        m=art.Mesh(name)
        m.face([(-.05,-p.h/80,0),(.05,-p.h/80,0),(.05,p.h/80,0),(-.05,p.h/80,0)],
               uv=[(0,1),(1,1),(1,0),(0,0)])
        m.export(name,"Hand-painted road marker")
    for i in range(15):
        body(50+i,0,0,-5,".1 .2","dash" if i<5 else "post")
