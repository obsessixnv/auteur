"""Offline screen printing for the game's own bevelled cards and night table."""
from math import cos, sin, tau, sqrt
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scenes"))
from look.stylised import build as art

CREAM="fff1b7"
GOLD="ffc568"
TEAL="40dfbf"
NAVY="0b1c36"
ROSE="fa8b9b"

# Single-stroke lettering drawn on the printed surface.
LETTERS={
"A":"06 20 46/14 34","B":"00 30 41 42 33 03/33 44 45 36 06 00",
"C":"41 30 10 01 05 16 36 45","D":"06 00 20 41 45 26 06",
"E":"40 00 06 46/03 33","F":"40 00 06/03 33","G":"41 30 10 01 05 16 36 45 43 23",
"H":"00 06/40 46/03 43","I":"10 30/20 26/16 36","J":"20 40 45 36 16 05",
"K":"00 06/40 03 46","L":"00 06 46","M":"06 00 23 40 46",
"N":"06 00 46 40","O":"10 30 41 45 36 16 05 01 10","P":"06 00 30 41 42 33 03",
"R":"06 00 30 41 42 33 03/23 46","S":"41 30 10 01 02 13 33 44 45 36 16 05",
"T":"00 40/20 26","U":"00 05 16 36 45 40","V":"00 26 40","W":"00 16 23 36 40",
"Y":"00 23 40/23 26"
}


class Press:
    def __init__(self,width,height,base,scale=3):
        self.w,self.h=width,height
        self.s=scale
        self.rows=[bytearray.fromhex(base)*(width*scale) for _ in range(height*scale)]

    def export(self,name):
        art.png(name,self.w*self.s,self.h*self.s,self.rows)

    def fill(self,points,color):
        ink=bytes.fromhex(color)
        pts=[(x*self.s,y*self.s) for x,y in points]
        low,high=min(y for x,y in pts),max(y for x,y in pts)
        for j in range(max(0,int(low)),min(len(self.rows),int(high)+1)):
            y=j+.5
            crossings=sorted(round(a+(y-b)*(x-a)/(v-b))
                       for (a,b),(x,v) in zip(pts,pts[1:]+pts[:1]) if (b<=y<v or v<=y<b))
            for l,r in zip(crossings[::2],crossings[1::2]):
                l,r=max(l,0),min(r,self.w*self.s)
                if r>l:
                    self.rows[j][3*l:3*r]=ink*(r-l)

    def line(self,a,b,width,color):
        x,y=a
        u,v=b
        size=max(.001,2*((u-x)**2+(v-y)**2)**.5)
        dx,dy=(v-y)*width/size,(x-u)*width/size
        self.fill([(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)],color)

    def path(self,pts,width,color):
        for a,b in zip(pts,pts[1:]):
            self.line(a,b,width,color)

    def round(self,x,y,r,color):
        self.fill([(x+r*cos(a*tau/56),y+r*sin(a*tau/56)) for a in range(56)],color)

    def star(self,x,y,r,color=CREAM):
        self.fill([(x+cos(i*tau/8)*(r if i%2==0 else .28*r),
                    y+sin(i*tau/8)*(r*1.35 if i%2==0 else .28*r)) for i in range(8)],color)

    def leaf(self,x,y,a,h,w,color):
        pts=[(0,0),(-w,.35*h),(-.7*w,.65*h),(0,h),(.8*w,.68*h),(w,.3*h)]
        self.fill([(x+u*cos(a)+v*sin(a),y+u*sin(a)-v*cos(a)) for u,v in pts],color)

    def title(self,x,y,text,size,ink=CREAM,width=.72):
        x-=(len(text)*7-3)*size*.5
        for c in text:
            if c!=" ":
                for stroke in LETTERS[c].split("/"):
                    self.path([(x+int(a)*size,y+int(b)*size) for a,b in stroke.split()],width*size,ink)
            x+=7*size


def corners(w,h,d,s):
    return [(d+s,d),(w-d-s,d),(w-d,d+s),(w-d,h-d-s),(w-d-s,h-d),(d+s,h-d),(d,h-d-s),(d,d+s)]


def plate(name,p,description,thickness=.06):
    p.export(name)
    m=art.Mesh(name)
    w,h=p.w,p.h
    outline=corners(w,h,0,6)
    face=[((x-w/2)/40,(h/2-y)/40,0) for x,y in outline[::-1]]
    back=[(.986*x,.986*y,-thickness) for x,y,z in face]
    uv=[(x/w,y/h) for x,y in outline[::-1]]
    m.face(face,uv=uv)
    m.face(back[::-1],uv=uv[::-1])
    for i in range(8):
        m.face([face[i-1],back[i-1],back[i],face[i]],uv=[(.01,.01),(.01,.02),(.02,.02),(.02,.01)])
    m.export(name,description)


def card(k):
    rng=Random(550+k)
    name=("TIDE","EMBER","MOSS","STORM","FLARE","ORBIT")[k]
    shadow,mid,bright,rim=[
        ("0b264b","17539a","43dcff","a4f6ff"),
        ("4a1834","b53c44","ff9932","ffe38b"),
        ("092e35","09665b","43d598","d7ff9a"),
        ("151f50","4539ab","818cff","e0dfff"),
        ("5b1039","be2255","ff745b","ffd486"),
        ("35154d","773498","f189ea","fff2be")][k]
    p=Press(142,186,shadow,4)
    for d,ink in [(1,GOLD if k>2 else rim),(3,shadow),(6,mid),(7,shadow)]:
        p.fill(corners(p.w,p.h,d,6),ink)
    # A night sky in an eight-sided window.
    for i in range(85):
        x,y=rng.uniform(12,130),rng.uniform(10,144)
        p.round(x,y,rng.uniform(.25,.78),mid if i%4 else rim)
    cx,cy=71,77
    for i in range(44):
        a=tau*i/44
        r=58 if i%2 else 52
        p.line((cx+24*cos(a),cy+24*sin(a)),(cx+r*cos(a),cy+r*sin(a)),.63,mid)
    for r,ink in [(48,rim),(47,shadow),(45,mid),(41,shadow),(39,mid)]:
        p.round(cx,cy,r,ink)
    if k%3==0:
        for dy,ink in ((0,rim),(5,bright),(12,mid)):
            p.round(71,86+dy*.35,25-dy,ink)
            p.fill([(46+dy,86),(48+dy,75),(71,31+dy*1.65),(94-dy,75),(96-dy,86)],ink)
        p.leaf(58,84,.34,21,2.1,CREAM)
        for i in range(4):
            y=107+8*i
            p.path([(x,y+3*sin(.11*x+i*2)) for x in range(15,129,2)],4,shadow)
            p.path([(x,y+3*sin(.11*x+i*2)) for x in range(15,129,2)],1.2,bright)
        if k==3:p.fill([(76,49),(55,85),(71,85),(63,105),(90,72),(75,72)],CREAM)
    elif k%3==1:
        for i in range(16):
            p.leaf(cx,cy,i*tau/16,46 if i%2 else 52,4.3,GOLD if i%2 else bright)
        for r,ink in [(30,shadow),(28,rim),(26,bright),(21,rim),(18,CREAM)]:
            p.round(cx,cy,r,ink)
        if k==4:
            p.round(cx,cy,15,shadow)
            p.star(cx,cy,11,CREAM)
        for i,ink in enumerate((bright,mid,shadow)):
            p.fill([(12,125),(12,104+9*i),(34,100+10*i),(75,119+4*i),(104,107+8*i),
                    (130,103+7*i),(130,135),(12,135)],ink)
    else:
        p.round(cx,cy,38,shadow)
        for count,length,width,ink in [(12,39,7,mid),(8,31,9,bright),(6,20,7,rim)]:
            for i in range(count):
                p.leaf(cx,cy,i*tau/count+.22,length,width,ink)
        p.round(cx,cy,9,shadow)
        p.star(cx,cy,6,CREAM)
        if k==5:
            for a in range(12):
                p.star(cx+46*cos(a*tau/12),cy+46*sin(a*tau/12),3,GOLD)
    for sign in (-1,1):
        for j in range(6):
            x,y=71+sign*(18+7*j),144-j*5
            p.leaf(x,y,sign*(.2+.13*j),18,4,mid)
            p.leaf(x,y,sign*(1.9-.11*j),11,3,bright)
        p.star(71+sign*50,22,4,rim)
        p.line((71+sign*5,150),(71+sign*52,150),.8,rim)
    p.star(71,150,3,GOLD)
    p.title(71,160,name,2.05)
    for offset in range(1 if k<3 else 3):p.star(71+(offset-(0 if k<3 else 1))*13,17,5,GOLD)
    plate(name.lower(),p,"Screen printed "+name.lower()+" botanical card with engraved border")
    return name.lower()


def table():
    p=Press(680,390,NAVY,2)
    rng=Random(882)
    for i in range(31):
        p.round(340,173,358-8*i,
                bytes(art.blend("11112b","184850",i/30)).hex())
    for i in range(540):
        x,y=rng.randrange(20,660),rng.randrange(10,380)
        if i%14:p.round(x,y,rng.uniform(.2,.8),"628b96")
        else:p.star(x,y,rng.uniform(1,2.8),GOLD)
    for side in (-1,1):
        for i in range(18):
            x=340+side*(317-2*sin(i))
            y=350-16*i
            p.leaf(x,y,side*(-.9+.08*(i%4)),28,6,"125260")
            p.leaf(x,y,side*.44,21,4,"147580")
        for i in range(12):
            p.leaf(340+side*(294-10*i),379,-side*(i/10+.15),31,7,"155264")
    p.title(340,30,"MOONWELL",2.65,GOLD)
    for side in (-1,1):
        p.star(340+side*89,38,5,GOLD)
        p.line((340+side*102,38),(340+side*265,38),.86,GOLD)
    for x,w in [(131,137),(268,108),(398,108),(545,164)]:
        for d,ink in [(1,GOLD),(2,NAVY),(4,CREAM)]:
            pts=corners(w,32,d,6)
            p.fill([(x+u-w/2,58+v) for u,v in pts],ink)
    for x in (136,340,544):
        p.star(x,98,3,GOLD)
    plate("night_table",p,"Brass and dark velvet table at the moonwell")


def render(root,world):
    art.MODELS=root/"models"
    art.MODELS.mkdir()
    art.SEED=663
    art.palette()
    names=[card(i) for i in range(6)]
    table()
    world.extend(["2.body static","2.shape box 17 9.75 0.06","2.position 0 0 -0.5",
                  "2.model models/night_table.gltf"])
    for i in range(18):
        world.append(f"{10+i}.model models/{names[i%6]}.gltf")
    for n,(x,text) in enumerate([(131,"TURN {turn}/{limit}"),(268,"DEW {dew}"),(398,"SUN {sun}"),
                                 (545,"BLOOM {blooms}/{target}")],40):
        world.extend([f"{n}.label {text}",f"{n}.position {(x-340)/40} {121/40} -0.45",f"{n}.size 0.255"])
