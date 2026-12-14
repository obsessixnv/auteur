"""Printed scenery for the switchboard and the signal cabin."""
from math import cos,sin,tau
from pathlib import Path
from random import Random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from moonwell.printshop import Press,plate,art,corners

NIGHT="10152b"
INK="1b2036"
GOLD="efb96d"
CREAM="fff2b2"
RED="d64c42"
VIOLET="562e55"


def rect(p,x,y,w,h,ink):
    p.fill([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],ink)


def clock(p,x,y,r):
    for size,ink in [(1,NIGHT),(.94,GOLD),(.91,INK),(.84,CREAM),(.8,"ffd799")]:
        p.round(x,y,r*size,ink)
    for i in range(60):
        a=tau*i/60
        b=.62 if i%5==0 else .75
        p.line((x+cos(a)*r*b,y+sin(a)*r*b),(x+cos(a)*r*.8,y+sin(a)*r*.8),
               1.7 if i%5==0 else .6,NIGHT)
    p.line((x,y+5),(x-3,y-.68*r),2.4,NIGHT)
    p.line((x+2,y+5),(x-6,y-.49*r),3,NIGHT)
    p.round(x,y,3,RED)


def city(name,blue):
    rng=Random(892 if blue else 743)
    p=Press(680,390,NIGHT,3)
    sky=["0f273c","174157","216676","388c87","79b6a2","f6c26b"] if blue else [
        "241938","392044","6a2e56","ab4056","f37558","f7ac69"]
    for i,c in enumerate(sky):
        rect(p,0,i*27,680,27,c)
    for i in range(165):
        x,y=rng.uniform(0,680),rng.uniform(10,92)
        p.star(x,y,rng.choice([.5,.75,1,1.8]),CREAM)
    sun=493 if blue else 458
    for r,c in [(39,sky[3]),(35,sky[4]),(31,CREAM)]:
        p.round(sun,84,r,c)
    for i in range(24):
        x,y=rng.uniform(0,680),rng.randint(56,131)
        w=rng.randint(9,113)
        p.fill([(x,y),(x+w*.65,y-3),(x+w*.84,y-2),(x+w,y),(x+w*.4,y+1)],sky[rng.choice([2,3,4])])
    for layer,color in enumerate([sky[2],VIOLET if not blue else "19364b",INK]):
        x=0
        while x<680:
            w=rng.randint(12,40)
            y=rng.randint(98+layer*11,124+layer*11)
            rect(p,x,y,w,172-y,color)
            if rng.random()<.54:
                p.fill([(x,y),(x+w*.5,y-w*.62),(x+w,y)],color)
                rect(p,x+w*.25,y-14,4,10,color)
            for k in range(x+4,x+w-2,6):
                for v in range(y+4,164,9):
                    if rng.random()<.32:
                        rect(p,k,v,2,4,CREAM if rng.random()<.48 else GOLD)
            x+=w
    # The descending trusses and lit platforms frame the city.
    for x in (4,151,572,669):
        rect(p,x,34,4,150,NIGHT)
        p.line((x-19,66),(x+22,66),3,NIGHT)
        p.line((x-18,65),(x+1,81),2,NIGHT)
        p.line((x+20,65),(x+1,81),2,NIGHT)
    for h in [61,69]:
        p.path([(20+i*8,h+20*sin(i/80*tau*.5)) for i in range(81)],.85,NIGHT)
    for x in range(-60,790,114):
        p.round(x,18,57,NIGHT)
        p.round(x,17,54,GOLD)
        p.round(x,16,53,INK)
        rect(p,x-53,15,106,38,sky[0])
    rect(p,0,0,680,45,NIGHT)
    for y,c in [(40,"5d3950"),(42,GOLD),(44,INK)]:
        rect(p,0,y,680,1,c)
    for x in [57,209,538,637]:
        p.line((x,44),(x,79),2,NIGHT)
        p.fill([(x-7,75),(x,68),(x+7,75),(x+5,91),(x-5,91)],NIGHT)
        rect(p,x-4,76,8,11,GOLD)
        rect(p,x-2,77,4,9,CREAM)
        p.star(x,81,3)
    # Independent title plaque and brass timepiece.
    rect(p,230,30,220,36,NIGHT)
    for d,c in [(0,GOLD),(1,NIGHT),(3,"b87b4c"),(4,NIGHT)]:
        p.fill([(230+x,30+y) for x,y in corners(220,36,d,7)],c)
    p.title(340,41,"LINE TWELVE",2.32,CREAM,.8)
    for x in [245,435]:
        p.star(x,48,4,GOLD)
    rect(p,100,30,8,34,NIGHT)
    clock(p,104,88,36)
    for x in (171,195,509,550,616):
        rect(p,x,144,2,38,NIGHT)
        p.round(x+1,141,5,NIGHT)
        p.round(x+1,141,3,RED if x<300 else "89e4ba")
    rect(p,0,175,680,8,NIGHT)
    for x in range(0,680,12):
        rect(p,x,175,1.5,8,GOLD)
    rect(p,0,173,680,2,GOLD)
    rect(p,0,182,680,15,"31213b")
    rect(p,0,185,680,1,GOLD)
    for x in range(0,680,20):
        p.round(x,191,1.6,"c88862")
    # Brass route diagram on the console, revealed when the dialogue closes.
    rect(p,0,201,680,189,NIGHT)
    for d,c in [(0,"755149"),(2,NIGHT),(6,"71474a"),(7,"161d32")]:
        p.fill([(57+x,210+y) for x,y in corners(566,151,d,15)],c)
    for x in [69,611]:
        for y in [222,349]:
            p.round(x,y,2,GOLD)
    if blue:
        for i in [97,340,583]:
            p.star(i,334,4,GOLD)
        p.line((110,334),(324,334),.6,GOLD)
        p.line((356,334),(570,334),.6,GOLD)
        plate(name,p,"Signal cabin overlooking the orchard viaduct")
        return
    for sign,colour,label in [(-1,"f26d4b","COPPER"),(1,"77d9d3","BLUE")]:
        x=340+sign*210
        p.title(x,255,label,1.64,colour)
        p.path([(x,282),(x-sign*92,282),(340+sign*64,324),(340,324)],4,colour)
        for t in (x,x-sign*92):
            p.round(t,282,7,colour)
            p.round(t,282,4,NIGHT)
    p.round(340,324,12,GOLD)
    p.round(340,324,9,NIGHT)
    p.star(340,324,6,CREAM)
    p.title(340,229,"NIGHT DISPATCH",2.2,GOLD)
    plate(name,p,"Midnight station in brass and enamel")


def express():
    p=Press(404,46,NIGHT,4)
    rect(p,1,2,402,41,RED)
    rect(p,1,4,402,3,GOLD)
    rect(p,1,8,402,20,"f3cc89")
    rect(p,1,29,402,1,CREAM)
    rect(p,1,37,402,3,"8f2638")
    rng=Random(12)
    for i in range(16):
        x=6+24*i
        rect(p,x,9,20,17,INK)
        rect(p,x+2,11,16,14,"ffa841")
        rect(p,x+3,12,14,10,"ffdf73")
        if i%4==0:
            rect(p,x,2,3,42,NIGHT)
        if i%2==1 or i==6:
            u=x+rng.randint(8,12)
            p.round(u,17,3,NIGHT)
            p.fill([(u-5,25),(u-3,20),(u+3,20),(u+5,25)],NIGHT)
    for x in range(16,398,49):
        p.round(x,41,5,INK)
        p.round(x,41,2,GOLD)
    rect(p,388,8,15,20,INK)
    p.round(396,32,4,CREAM)
    p.title(340,30.5,"TWELVE",.8,CREAM,1)
    plate("express",p,"The concert train, including passengers and a baggage van")


def paint(root):
    art.MODELS=root/"models"
    art.MODELS.mkdir()
    art.SEED=12
    art.palette()
    city("wire",False)
    city("points",True)
    express()
