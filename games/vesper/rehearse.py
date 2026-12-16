"""Instrumented traversal with the real keyboard and native player protocol.

The only way into the session is a physical key. Authored landmarks and
the state samples after each move let the walker steer, aim and retry.
Use take.log with eng run or recorded.log with auteur verify-journey.
"""
import argparse
from functools import lru_cache
import heapq
import json
from math import atan2, cos, dist, floor, hypot, pi, sin
from pathlib import Path
import subprocess
import os

PLAN=[
    ["@1","remnant","letter","west","east","@2","firstvow","exit"],
    ["@1","pledge","chain","@2","ingot","anvil","exit"],
    ["@1","glass","child","mother","@2","prayer","silence","exit"],
    ["@1","mirror","boat","sisters","tide","@2","exit"],
    ["@1","ash","hand","@2","covenant","exit"],
    ["exit"]
]
EFFECT=[41,35,85,74,52,62,87,101,52,70,91]
CUT=[0,1470,720,540,720,900,201,298]


def point(d):
    return d["x"],d["z"]


def wrap(a):
    return (a+pi)%(2*pi)-pi


class Route:
    """A low-resolution map for the test visitor. No calls into game logic."""
    def __init__(self,area,stage):
        self.area=area
        self.stage=stage
        self.ground=area["ground"]
        self.walls=area["block"]
        self.door=area["doors"]
        self.exit=tuple(area["exit"])
        self.places={o["name"]:point(o) for o in area["memories"]}
        self.places.update(("@"+str(i+1),(o[0],o[2])) for i,o in enumerate(area["shrines"]))
        self.places["exit"]=self.exit
        self.done=set()
        self.pursuing=set()
        self.last=None
        self.path=[]
        self.navigation={}
        for lo,z0,hi,z1,*_ in self.walls:
            for x in range(floor(lo)-1,floor(hi)+2):
                for z in range(floor(z0)-1,floor(z1)+2):
                    self.navigation.setdefault((x,z),[]).append((lo,z0,hi,z1))

    def support(self,x,z):
        return any(a<=x<=c and b<=z<=d for a,b,c,d,_,_ in self.ground)

    def legal(self,x,z,r=.64):
        if self.stage==5 and hypot(x,z)>18.4:
            return False
        for a,b,c,d in self.navigation.get((floor(x),floor(z)),()):
            if a-r<x<c+r and b-r<z<d+r:
                return False
        return (self.support(x-r,z) and self.support(x+r,z) and
                self.support(x,z-r) and self.support(x,z+r))

    @lru_cache(maxsize=60000)
    def grid(self,x,z,closed):
        if not self.legal(x,z):
            return False
        for i,d in enumerate(self.door):
            if i in closed and abs(x-d["x"])<=d["width"]*.5+.5 and abs(z-d["z"])<=1.2:
                return False
        return True

    def visible(self,p,q,closed):
        n=1+int(dist(p,q)*2.5)
        for i in range(1,n+1):
            t=i/n
            x=p[0]+(q[0]-p[0])*t
            z=p[1]+(q[1]-p[1])*t
            if any(abs(x-self.door[j]["x"])<=self.door[j]["width"]*.5+.3 and
                   abs(z-self.door[j]["z"])<=.91 for j in closed):
                return False
            if not self.legal(x,z,.49):
                return False
        return True

    def waypoint(self,p,goal,closed):
        if self.visible(p,goal,closed):
            return goal
        start=(round(p[0]),round(p[1]))
        end=(round(goal[0]),round(goal[1]))
        fresh=(end,closed)!=self.last or not self.path or dist(self.path[0],p)>6
        if fresh:
            todo=[(0.,0.,start)]
            records={start:(0.,None)}
            best=start
            while todo:
                _,price,u=heapq.heappop(todo)
                if records[u][0]<price:
                    continue
                if dist(u,goal)<dist(best,goal):
                    best=u
                if dist(u,goal)<1.36:
                    break
                for a in range(-1,2):
                    for b in range(-1,2):
                        v=(u[0]+a,u[1]+b)
                        g=price+hypot(a,b)
                        if v in records and records[v][0]<=g:
                            continue
                        if not self.grid(*v,closed):
                            continue
                        if a*b and not(self.grid(u[0],v[1],closed) and self.grid(v[0],u[1],closed)):
                            continue
                        records[v]=(g,u)
                        heapq.heappush(todo,(g+dist(v,goal),g,v))
            path=[]
            while best!=start:
                path.append(best)
                best=records[best][1]
            self.path=path[::-1]
            self.last=end,closed
        for i in range(min(9,len(self.path))-1,-1,-1):
            if self.visible(p,self.path[i],closed):
                self.path=self.path[i:]
                return self.path[0]
        if self.path and not fresh:
            # A diagonal step can put a corner between us and the cached
            # segment. Plan once from our actual position before steering.
            self.last=None
            return self.waypoint(p,goal,closed)
        if self.path:
            return self.path[0]
        return goal

    def objective(self,h,quick):
        route=PLAN[self.stage]
        required={o["name"] for o in self.area["memories"] if o["kind"]=="bell"}
        for i,o in enumerate(self.area["memories"]):
            if int(h["read"])&(1<<i):
                self.done.add(o["name"])
        if h["lamp"]:
            self.done.add("@"+str(int(h["lamp"])))
        item=next(name for name in route if name not in self.done and
                  (not quick or name in required or name=="exit"))
        target=self.places[item]
        return item,target


    def decide(self,h,options,last_keys):
        p=point(h)
        goal,q=self.objective(h,options.quick)
        closed=tuple(i for i,_ in enumerate(self.door) if h["open"+str(i)]<.78)
        if not h["started"]:
            return "enter",6,"begin"
        if h["film"]:
            t=int(h["elapsed"])
            kind=int(h["film"])
            end=272 if self.stage and kind==1 else CUT[kind]
            if options.quick:
                return ("" if t<14 else "enter"),(14-t if t<14 else 2),"skip"
            return "",min(500,max(1,end-t)),"film"
        if h["hp"]<=0:
            return "",20,"fell"
        foes=[]
        dangers=[]
        for i,home in enumerate(self.area["enemies"]):
            f={k:h[f"e{i}_{k}"] for k in ("x","z","move","age","mode","hp","alert","mark_x","mark_z","broken")}
            if f["hp"]<=0:
                continue
            d=dist(point(f),p)
            if f["mode"]==2:
                left=EFFECT[int(f["move"])]-f["age"]
                rain=f["move"] in (2,7,10)
                reach=(3.1,4.4,1.9,4.3,4.1,6.7,6.2,2.4,7.3,7.3,2.7)[int(f["move"])]
                if (rain and dist((f["mark_x"],f["mark_z"]),p)<reach or not rain and d<reach) and left>=0:
                    dangers.append(left)
            chosen=home["watch"] and any(o["watch"]==home["watch"] and o["name"]==goal for o in self.area["memories"])
            if chosen and dist(p,q)<12:
                # The last guardian can be out of range across a courtyard.
                # Follow through even after leaving the shrine to find them.
                self.pursuing.add(i)
            mandatory=(goal=="exit" and home["watch"]==3 and self.stage==0)
            if (self.stage==5 or (f["alert"] and d<17) or d<5.4 or mandatory or i in self.pursuing) and (
                    d<3 or mandatory or self.visible(p,point(f),closed) or i in self.pursuing):
                foes.append((d,i,home["kind"],f))
        foes.sort()
        busy=h["mode"]!=0
        if not foes and not busy and dist(p,q)<2.32 and h["prompt"] in (1,3,6,7,9):
            action="q" if h["prompt"]==9 and options.second else "e"
            return ("" if action in last_keys else action),5,"use "+goal
        critical=61 if options.study else 44
        if not busy and h["flasks"]>=1 and h["hp"]<=(critical if foes else 79) and min(dangers,default=200)>73:
            return ("q" if "q" not in last_keys else ""),7,"heal"
        if foes:
            d,i,kind,f=foes[0]
            target=point(f)
            boss=kind=="cantor"
            if h["lock"]>=0 and h["lock"]!=i:
                return ("f" if "f" not in last_keys else ""),3,"switch"
            soon=min(dangers,default=200)
            if h["mode"] in (0,2,3) and h["energy"]>=19 and 1<=soon<=15 and options.dodge:
                drift="w" if options.study and boss and d>2 else "d"
                return (drift+" space" if "space" not in last_keys else drift),6,"evade"
            if options.study and 0<soon<=26 and h["mode"] in (0,2,3):
                return "",min(options.reaction,7),"read"
            if h["lock"]<0 and "f" not in last_keys and d<15 and abs(wrap(atan2(p[0]-target[0],p[1]-target[1])-h["cam_yaw"]))<1.6:
                return "f",4,"focus"
            if d<(3.82 if boss else 2.98) or (h["echo"]>=75 and d<4.2):
                if h["energy"]>=34 and h["echo"]>=75 and h["mode"] in (0,2) and (not options.study or soon>42):
                    return "k",options.reaction,"echo"
                if options.study and boss and h["energy"]<36 and not f["broken"]:
                    return "",options.reaction,"pace"
                if h["energy"]>=15 and (h["energy"]>30 or not boss or min(dangers,default=200)>32):
                    return "j",options.reaction,"attack"
                return "",options.reaction,"rest"
            q=target
            goal="duel"+str(i)
        elif h["lock"]>=0:
            return ("f" if "f" not in last_keys else ""),3,"release"
        elif busy:
            return "",8,"recover"
        if self.stage==5 and not foes and h["awoken"]!=2:
            return "",5,"ending"
        wp=self.waypoint(p,q,closed)
        yaw=atan2(p[0]-wp[0],p[1]-wp[1])
        diff=wrap(yaw-h["cam_yaw"])
        if h["lock"]<0 and abs(diff)>.46:
            return ("left" if diff>0 else "right"),min(32,max(3,round(abs(diff)/.049))),"face "+goal
        keys=[]
        if cos(diff)>.39:
            keys.append("w")
        elif cos(diff)<-.39:
            keys.append("s")
        if abs(sin(diff))>.38:
            keys.append("a" if diff>0 else "d")
        if options.quick and dist(p,wp)>4.4 and not foes:
            keys.append("shift_left")
        n=min(options.reaction if foes else 24,max(4,int(dist(p,wp)*7)))
        return " ".join(keys),n,"toward "+goal


def play(options,session,out):
    standalone=sum(row.startswith("level ") for row in (options.project/"game.levels").read_text().splitlines())==1
    with (out/"samples.tsv").open() as stream,(out/"visit.txt").open("w") as log:
        area=json.loads((options.project/"rules/main.ts").read_text().splitlines()[0].split("=",1)[1][:-1])
        assert stream.readline().startswith("tick\t")
        last=-1
        passed=0
        status=None
        previous=""
        stuck=[]
        while True:
            sample=stream.readline().rstrip("\n").split("\t")
            tick=int(sample[0])
            h={k:float(v) for term in sample[9].split() for k,v in [term.split("=")]}
            stage=int(h["stage"])
            if stage!=last:
                route=Route(area[stage],stage)
                print("arrival",stage,tick,"time",round(tick/3600,2),"min",flush=True)
                last=stage
                stuck=[]
            msg="%06d %d %6.2f %6.2f %3d %2d %2d %2d %d %d %d %d %4d"%(
                tick,stage,h["x"],h["z"],h["hp"],h["kills"],h["deaths"],h["bells"],h["lamp"],
                h["read"],h["mode"],h["prompt"],h["e0_hp"])
            now=(stage,h["kills"],h["deaths"],h["lamp"],h["read"],h["awoken"],h["film"])
            if status!=now:
                print(msg,"film",int(h["film"]),"form",int(h["awoken"]),flush=True)
                status=now
                stuck=[]
            complete=bool(h["finish"] or (standalone and h["next"]))
            if complete or tick>=options.ticks or h["deaths"]>options.max_deaths:
                break
            key,n,what=route.decide(h,options,previous)
            n=min(options.ticks-tick,n)
            print(msg,what,n,key,file=log,flush=True)
            stuck.append((point(h),h["hp"],h["e0_hp"]))
            if len(stuck)>168:
                stuck.pop(0)
                if all(dist(p,point(h))<2.8 and b==h["hp"] and c==h["e0_hp"] for p,b,c in stuck):
                    print("stuck",msg,what,flush=True)
                    break
            command=f"hold {n} {key}" if key else f"wait {n}"
            print(command,file=session.stdin,flush=True)
            response=session.stdout.readline().strip()
            if response!=f"picture {tick+n}":
                raise ValueError(f"{command} at {tick}, received {response}")
            previous=key.split()
        print("finish",file=session.stdin,flush=True)
        assert session.stdout.readline().strip()==f"done {tick}"
        (out/"recorded.log").write_bytes(f"# played with Auteur: {tick} ticks\n".encode()+
                                         (out/"take.log").read_bytes())
        print(msg,"complete",complete,"active min",round(h["active"]/3600,3),
              "total min",round(tick/3600,3),"choice",int(h["mercy"]),flush=True)
        return complete


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--ticks",type=int,default=120000)
    cli.add_argument("--quick",action="store_true")
    cli.add_argument("--dodge",action="store_true")
    cli.add_argument("--study",action="store_true")
    cli.add_argument("--second",action="store_true")
    cli.add_argument("--reaction",type=int,default=9)
    cli.add_argument("--max-deaths",type=int,default=10)
    cli.add_argument("--engine",default=os.getenv("AUTEUR_ENGINE","eng"))
    options=cli.parse_args()
    options.dodge|=options.study
    out=options.out.absolute()
    out.mkdir()
    cmd=[options.engine,"player","scene.world","--levels","game.levels","--rules","rules",
         "--keys","play.keys","--render","state","--out",out,"--ticks",str(options.ticks)]
    with subprocess.Popen(cmd,cwd=options.project,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as session:
        try:
            assert session.stdout.readline().strip()=="ready 0"
            passed=play(options,session,out)
        except BaseException:
            session.kill()
            raise
        assert session.wait()==0
    return 0 if passed else 1


if __name__=="__main__":
    raise SystemExit(main())
