"""Independent check of the side view, movement, obstacles and all fifteen bell parts."""
from collections import defaultdict
import math
import re
import subprocess as sp
import tempfile
from pathlib import Path

from controls import Flight, build, cases, WIN
from course import ROOT
from geometry import fields, check_view
from proof import proof
from studio import ENG

TARGETS = (200, 210, 220)
PARTS = tuple(n+j for n in TARGETS for j in range(5))
LATCHES = ("first", "second", "third")


class Side:
    def __init__(self, path):
        self.data = fields(path)
        self.w,self.h = self.box(40)
        self.radius = self.ball(10)
        self.parts = {n:self.xy(n) for n in PARTS}

    def value(self,key):
        return float(self.data["value."+key][0])

    def xy(self,n):
        return tuple(map(float,self.data[f"{n}.position"][:2]))

    def box(self,n):
        kind,w,h,_=self.data[f"{n}.shape"]
        assert kind=="box"
        return float(w)/2,float(h)/2

    def ball(self,n):
        kind,r=self.data[f"{n}.shape"]
        assert kind=="ball"
        return float(r)

    def separation(self, basket, n):
        # Distance from a circle centre to the nearest point of the
        # basket, or axis separation between two boxes. Negative = hit.
        x,y=basket
        a,b=self.parts[n]
        if self.data[f"{n}.shape"][0]=="ball":
            px=min(max(x-self.w,a),x+self.w)
            py=min(max(y-self.h,b),y+self.h)
            return math.dist([a,b],[px,py])-self.ball(n)
        w,h=self.box(n)
        return max(abs(a-x)-self.w-w,abs(b-y)-self.h-h)

    def ring(self,row,index,t):
        n = TARGETS[index]
        group=range(n,n+5)
        basket=row[40,"position"][:2]
        stamp=row[LATCHES[index]]
        hits={}
        for i in group:
            actual=row[i,"position"][:2]
            if 0<stamp<t:
                assert actual[1]<-10
                continue
            assert math.dist(actual,self.parts[i])<1e-5
            gap=self.separation(basket,i)
            if gap<=0:
                hits[i]=-gap
        if not (0<stamp<t):
            assert bool(hits)==(stamp==t),(t,n,hits,stamp)
        return hits

    def margins(self,xy,basket):
        x,y=xy
        a,b=basket
        for n in range(100,105):
            sx,sy=self.xy(n)
            w,h=self.box(n)
            direction=-1 if n%2 else 1
            level=sy+direction*h
            dx=max(0,abs(x-sx)-w)
            gap=math.inf
            if dx<self.radius:
                gap=(y-level)*direction-math.sqrt(self.radius**2-dx**2)
            if abs(a-sx)<=w+self.w:
                gap=min(gap,(b-level)*direction-self.h)
            if min(a,x)<=sx+w and max(a,x)>=sx-w:
                assert min((y-level)*direction,(b-level)*direction)>0
            yield gap


def motion(f, side):
    changes=defaultdict(list)
    for t,p,key in f.events:
        changes[t].append((p,key))
    x,v,y,line=[side.value(k) for k in ("distance","climb","altitude","line")]
    held=set()
    for i in range(WIN):
        for p,key in changes[i]:
            (held.add if key.startswith("+") else held.remove)((p,key[1:]))
        heat=((1,"heat") in held)-((1,"vent") in held)
        reel=((2,"haul") in held)-((2,"lower") in held)
        if x or heat>0 or reel:
            x+=side.value("speed")
            v=.84*v+.16*.064*heat
            low,high=side.value("min_height"),side.value("max_height")
            y=min(high,max(low,y+v))
            if y in (low,high):
                v=0
            line=min(side.value("long_line"),max(side.value("short_line"),line-.036*reel))
        yield x,y,v,line, x+.086*math.sin(2.45*x)*(line-.94),y-line


def victory(f,side):
    limits, bounds, height = proof(f.game)
    check_view(f.game,side.data)
    samples=f.observe(f.win,range(1,WIN+1),(10,40,*PARTS))
    contacts=[]
    margins=[math.inf]*5
    gates=0
    for (t,row),(x,y,v,line,bx,by) in zip(samples.items(),motion(f,side),strict=True):
        assert math.dist([x,y],row[10,"position"][:2])<1e-5
        assert math.dist([bx,by],row[40,"position"][:2])<1e-5
        assert abs(row["climb"]-v)<1e-7 and abs(row["line"]-line)<1e-7
        if limits[0]<=x<=limits[1]:
            assert height[0]<=y<height[1]
        margins=list(map(min,margins,side.margins((x,y),(bx,by))))
        for j in range(3):
            hits=side.ring(row,j,t)
            if hits:
                contacts.append((t,line,hits))
        if gates < 5:
            n=100+gates
            right=side.xy(n)[0]+side.box(n)[0]
            if min(x-side.radius, bx-side.w)>right+1e-6:
                gates+=1
        assert gates==row["gates"] and row["bells"]==len(contacts), (t,gates,row["gates"])
        assert row["points"]==gates*100+50*len(contacts)
        assert row["outcome"]==("playing" if t<WIN else "won")
    assert len(contacts)==3 and gates==5 and row["score"]=="650"
    assert x-side.value("speed")<side.xy(150)[0]<=x+1e-6
    assert contacts[1][1]>=bounds[0] and contacts[2][1]<=bounds[1]
    assert all(0<g<math.inf for g in margins)
    print("Winning contacts",[(t,line,sorted(hits)) for t,line,hits in contacts])
    print(len(samples),"ticks. Minimum obstacle gaps (m)",[round(g,4) for g in margins],flush=True)


def boundary(f,side):
    routes=cases(f)
    for label, end, result, tip in [
        ("cap",470,"playing",None),
        ("miss",463,"lost","P1 VENT MORE"),
        ("short",465,"lost","LOWER THE BASKET"),
        ("copy",1013,"lost","P2 REEL UP"),
    ]:
        i=2 if label=="copy" else 0
        j=TARGETS[i]
        start=962 if i==2 else 416
        poses=f.observe(routes[label],range(start,end+1),(40,*range(j,j+5)))
        hits=[(t,parts) for t,row in poses.items() if (parts:=side.ring(row,i,t))]
        assert poses[end]["outcome"]==result
        print(label,"contacts",hits)
        if label=="cap":
            assert len(hits)==1 and hits[0][0]==438 and hits[0][1].keys()=={201}
            assert side.separation(poses[438][40,"position"][:2],200)>0
            assert poses[438]["bells"]==1 and poses[438]["points"]==150
            continue
        assert not hits and poses[end-1]["outcome"]=="playing"
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
            inputs=Path(folder)/"route.log"
            inputs.write_text(routes[label])
            result=sp.run([ENG,"live","game.world","--rules","rules","--inputs",inputs],
                          cwd=f.game,text=True,timeout=60,check=True,capture_output=True,
                          input=f"step {end}\nstatus\nquit\n")
            caption=re.findall('^button result "([^"]+)"',result.stdout,re.M)
            assert len(caption)==1 and tip in caption[0]
            print(label, end, caption[0])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    flight=Flight(build(),WIN)
    view=Side(flight.game)
    victory(flight,view)
    boundary(flight,view)
