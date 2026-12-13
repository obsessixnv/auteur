"""Independent probes for the ten unseen briefs.

Run from the root after collecting all the games. Keep the submissions
untouched. Each counterexample is an ordinary input log in a new local
process. Pass one or more room numbers to examine a subset.
"""
import json
import math
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

from bindings import terms
from score import END, HASH
from studio import HERE, ROOT, ENG, revision, version

class Trial:
    def __init__(self,index):
        room=HERE/"new"/f"{index:02}"
        self.game=room/"game"
        self.meta=json.loads((room/"score.json").read_text())
        assert revision(version(self.game))==self.meta["delivered_revision"]
        self.winner=self.meta["observed"]["won"]
        self.win=(self.game/"win.log").read_text()
        self.loss=(self.game/"lose.log").read_text()

    def run(self,log,ticks=None,bodies=()):
        """Read the actual state back from eng, never the author's client."""
        if ticks is None:
            ticks=self.winner["ticks"]
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
            inputs=Path(folder)/"test.log"
            inputs.write_text(log)
            cmd=[Path(os.getenv("ENG",ENG)).resolve(),"live","game.world",
                 "--rules","rules","--inputs",inputs]
            get="".join(f"body {i}\n" for i in bodies)
            proc=sp.run(cmd,cwd=self.game,text=True,timeout=90,check=True,
                        capture_output=True,input=f"step {ticks}\nstatus\n{get}quit\n")
        text=proc.stdout
        assert not re.search(r"^error(?:\s|$)", text, re.M), text[-400:]
        hashes=HASH.findall(text)
        assert len(hashes)==2+len(bodies) and len(set(hashes))==1 and int(hashes[0][0])==ticks
        found=END.search(text)
        outcome=found[1] if found else "playing"
        values={name:float(n) for name,n in re.findall(r"^value (\w+) (\S+)$",text,re.M)}
        values["result"]=outcome
        values["score"]=found[2] if found else None
        values["hash"]=hashes[0][1]
        for field in ("position","rotation","velocity","angular_velocity"):
            data=[json.loads(line) for line in re.findall(rf"^{field} (.+)$",text,re.M)]
            for index,vec in zip(bodies,data,strict=True):
                values[index,field]=vec
        return values

    def pictures(self,log,ticks):
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
            inputs=Path(folder)/"test.log"
            inputs.write_text(log)
            out=Path(folder)/"film"
            cmd=[Path(os.getenv("ENG",ENG)).resolve(),"film","game.world",
                 "--rules","rules","--inputs",inputs,"--ticks",str(ticks),"--out",out]
            sp.run(cmd,cwd=self.game,text=True,timeout=120,check=True,capture_output=True)
            return [(out/f"tick_{i:06}.png").read_bytes() for i in range(ticks+1)]

    def without(self,*actions):
        lines=[]
        for t,p,*keys in terms(self.game/"win.log"):
            keep=[k for k in keys if k[1:].split("=")[0] not in actions]
            if keep:
                lines.append(" ".join([t,p,*keep]))
        return "\n".join(lines)+"\n"

def room01(g):
    ids=[600,402,422]
    fields=(g.game/"game.world").read_text().splitlines()
    def get(n,prop):
        return next(line.split()[1:] for line in fields if line.startswith(f"{n}.{prop} "))
    size=[tuple(float(f)/2 for f in get(i,"shape")[1:3]) for i in ids[1:]]
    radius=float(get(600,"shape")[1])
    count=g.winner["ticks"]
    request="step 1\n"+"".join(f"body {i}\n" for i in ids)
    p=sp.run([Path(os.getenv("ENG",ENG)).resolve(),"live","game.world","--rules","rules",
              "--inputs","win.log"],cwd=g.game,text=True,timeout=120,capture_output=True,
             input=request*count+"quit\n",check=True)
    pos=[json.loads(line) for line in re.findall(r"^position (.+)$",p.stdout,re.M)]
    rot=[json.loads(line) for line in re.findall(r"^rotation (.+)$",p.stdout,re.M)]
    assert len(pos)==len(rot)==3*count
    def clearance(t,lamp):
        k=3*t+lamp
        x=pos[3*t][0]-pos[k][0]
        y=pos[3*t][1]-pos[k][1]
        _,_,r,w=rot[k]
        c,s=1-2*r*r,2*r*w
        a,b=size[lamp-1]
        return math.hypot(max(0,abs(x*c+y*s)-a),max(0,abs(y*c-x*s)-b))-radius
    gaps=[min(clearance(t,i) for t in range(count)) for i in (1,2)]
    assert min(gaps)>0
    assert min(pos[::3])[0]<-6 and max(pos[::3])[0]>5.7
    assert pos[-3][0]<-5.8
    first=g.run(g.loss,g.meta["observed"]["lost"]["ticks"])
    assert first["result"]=="lost" and first["caught"]==1
    second=g.run(g.win.replace("350 1 +right","220 1 +right"),400)
    assert second["result"]=="lost" and second["caught"]==2
    waiting=g.run(g.without("left"))
    assert waiting["result"]!="won" and waiting["cheese"]==1
    print("01 minimum visible mouse-to-beam gaps in metres",*[round(v,4) for v in gaps],
          "lost to each lamp on separate runs, no victory on theft alone")

def room02(g):
    ids=[100,110,120,130]
    answers=[]
    for result in ("won","lost"):
        row=g.meta["observed"][result]
        s=g.run((g.game/row["input"]).read_text(),row["ticks"],[12,*ids])
        assert s["result"]==result and s["thrown"]==3 and s["moving"]==0
        assert not any(s[f"v{a}{i}"] for a in ("x","z") for i in range(4))
        x,_,z=s[12,"position"]
        def distance(n):
            u,_,v=s[n,"position"]
            return math.hypot(u-x,v-z)*100
        rival=distance(100)
        best=min(map(distance,ids[1:]))
        assert (best<rival)==(result=="won")
        assert abs(float(s["score"])-(rival-best))<=0.501
        assert s["rival"]==round(rival) and s["best"]==round(best)
        answers.append((round(best,2),round(rival,2)))
    lines=list(terms(g.game/"win.log"))
    t=max(int(t) for t,_,*actions in lines if "+throw" in actions)
    held=g.run(g.win,t)
    while_sliding=g.run(g.win,t+5)
    assert held["result"]==while_sliding["result"]=="playing"
    assert held["thrown"]==2 and while_sliding["thrown"]==3 and while_sliding["moving"]==1
    print("02 measured cm after all four stones stopped",answers,"two throws or three still sliding gave no result")

def room03(g):
    species={"CRAB","OCTOPUS","TURTLE"}
    labels=re.findall(r"^\d+\.label (.+)$",(g.game/"game.world").read_text(),re.M)
    for word in species:
        assert any(w!=word and sorted(word)==sorted(w) for w in labels)
    def submit(*guesses):
        lines=[]
        def pulse(t,text):
            lines.append(f"{t} 1 "+text)
        for n,guess in enumerate(guesses):
            t=10+80*n
            pulse(t,"+pointer_inside +pointer_x=218 +pointer_y=290 +pointer_click")
            pulse(t+1,"-pointer_click")
            for j,c in enumerate(guess+"\n"):
                code={"\n":-2,"\b":-1}.get(c,ord(c))
                pulse(t+4*j+4,f"+text_0={code}")
                pulse(t+4*j+5,"-text_0")
        return g.run("\n".join(lines)+"\n",len(guesses)*80)
    repeat=submit(*(["Crab"]*5))
    assert repeat["result"]=="lost" and repeat["solved"]==1 and repeat["left"]==0
    last=submit("TURTLE","Crab","Crab","eel","Octopx\bus")
    assert last["result"]=="won" and last["left"]==0
    assert all(last[f"tank{i}"]==1 for i in range(3))
    print("03 three different anagrams, five copies score 1 and lose, corrected last answer on guess five wins")

def room04(g):
    win=g.run(g.win)
    loss=g.run(g.loss,g.meta["observed"]["lost"]["ticks"])
    assert win["catches"]==3 and win["falls"]<2 and win["result"]=="won"
    assert loss["falls"]==2 and loss["catches"]<3 and loss["result"]=="lost"
    assert g.run(g.without("release"))["catches"]==0
    assert g.run(g.without("left","right"))["result"]!="won"
    joined="".join(f"{t} 1 {' '.join(inputs)}\n" for t,p,*inputs in terms(g.game/"win.log"))
    shared=g.run(joined)
    assert shared["result"]=="won" and shared["hash"]==win["hash"]
    single=g.run("0 1 +session_players=2\n"+joined)
    assert single["result"]!="won"
    print("04 catches and falls",int(win["catches"]),int(win["falls"]),
          "then",int(loss["catches"]),int(loss["falls"]),
          "both roles required, shared keyboard works, host alone cannot take guest controls")

def room05(g):
    win=g.run(g.win)
    lost=g.run(g.loss,g.meta["observed"]["lost"]["ticks"])
    def docked(a):
        return a["diver_y"]<=a["surface"] and abs(a["diver_x"]-a["dock_x"])<=a["dock_radius"]
    assert win["result"]=="won" and docked(win) and win["air"]>0
    assert win["haul"]>=win["quota"] and win["air"]+win["elapsed"]==win["capacity"]
    assert lost["result"]=="lost" and lost["air"]==0
    below=g.run(g.without("rise"),int(win["capacity"])+60)
    assert below["haul"]>=win["quota"] and below["result"]=="lost" and not docked(below)
    light=g.run("0 1 +dive\n20 1 -dive +rise\n60 1 -rise\n",90)
    assert docked(light) and light["haul"]<light["quota"] and light["result"]!="won"
    print("05 docked with",int(win["haul"]),"pearls and",int(win["air"]),"ticks of air",
          "no ascent lost with",int(below["haul"]),"pearls, early return below quota gave no win")

def room06(g):
    ids=[200,210,220]
    def trial(log,ticks):
        return g.run(log,ticks,[12,13,14,15,*ids])
    win=trial(g.win,g.winner["ticks"])
    loss=trial(g.loss,g.meta["observed"]["lost"]["ticks"])
    assert win["result"]=="won" and win["home"]==3 and not win["escaped"]
    assert win["elapsed"]<win["round_time"]*60
    assert {win[f"slot{i}"] for i in range(3)}=={1,2,3}
    assert all(win[i,"position"][0]<win[12,"position"][0] and
               win[12,"position"][2]<win[i,"position"][2]<win[13,"position"][2] for i in ids)
    assert loss["result"]=="lost" and loss["escaped"]==1
    assert any(loss[i,"position"][0]>loss[14,"position"][0] and
               loss[14,"position"][2]<loss[i,"position"][2]<loss[15,"position"][2] for i in ids)
    before=trial("",1)
    after=trial("",90)
    walks=[math.dist(before[i,"position"],after[i,"position"]) for i in ids]
    assert min(walks)>.01 and after["home"]==0
    idle=trial("",int(win["round_time"]*60))
    assert idle["result"]=="lost"
    guard=trial((g.game/"watch.log").read_text(),int(win["round_time"]*60))
    assert guard["result"]=="lost" and guard["elapsed"]==win["round_time"]*60
    assert not guard["escaped"] and guard["home"]<3
    print("06 three distinct stalls before sunset, escape past broken rail, idle lost, guarding alone timed out",
          "unprompted motion in 89 ticks, metres",*[round(v,3) for v in walks])

def room07(g):
    ids=[402,406,433,436]
    before_next=g.run(g.win,600,ids)
    finished=g.run(g.win,g.winner["ticks"],ids)
    for result,orders,neck,belly,on,off in [
        (before_next,1,2,6,(402,436),(406,433)),
        (finished,2,6,3,(406,433),(402,436))]:
        assert (result["orders"],result["neck"],result["belly"])==(orders,neck,belly)
        assert result["temp"]==result["cracks"]==0
        assert all(abs(result[i,"position"][0])<1 for i in on)
        assert all(result[i,"position"][0]>10 for i in off)
    broken=g.run(g.loss,g.meta["observed"]["lost"]["ticks"])
    assert broken["cracks"]==2 and broken["result"]=="lost"
    assert g.run(g.loss,300)["cracks"]==1
    assert g.run(g.without("cool"))["orders"]==0
    assert g.run(g.without("heat"))["orders"]==0
    assert g.run(g.without("neck","belly"))["orders"]==0
    print("07 visible cooled neck/belly meshes 2/6 then 6/3, second crack lost, removing any stage denied both orders")

def room08(g):
    # Each row of the game shows the plot's auction number. Construct
    # a diagonal of three vs a connected pair, then swap their hands.
    order=[0,2,6,8,1,3,5,7,4]
    def bids(layout):
        rows=[]
        for i,k in enumerate(order):
            for side,name in enumerate(("poppy","iris"),1):
                key=name+("_one" if layout[k]==side else "_zero")
                t=5+i*30+side*7
                rows.extend([f"{t} {side} +{key}",f"{t+1} {side} -{key}"])
        return "\n".join(rows)+"\n"
    for a,b in [(1,2),(2,1)]:
        expected=[3,3,a,3,a,3,a,b,b]
        trial=g.run(bids(expected),300)
        assert [trial[f"bed{i}"] for i in range(9)]==expected
        assert (trial["poppy_patch"],trial["iris_patch"])==(a,b)
        assert trial["result"]==("lost" if a==1 else "won")
        assert trial["poppy_seeds"]==9-expected.count(1)
        assert trial["iris_seeds"]==9-expected.count(2)
    ties=g.run(bids([3]*9),300)
    assert ties["result"]=="lost" and ties["poppy_patch"]==ties["iris_patch"]==0
    # A different sealed bid must not change any visible pixel. The
    # author's debugging state is deliberately inspectable over MCP.
    sealed=[]
    for n,key in [(1,"one"),(3,"three")]:
        log=f"5 1 +poppy_{key}\n6 1 -poppy_{key}\n9 1 +poppy_two\n10 1 -poppy_two\n"
        state=g.run(log,20)
        assert state["poppy_sealed"]==n and state["poppy_seeds"]==9 and state["plot"]==1
        sealed.append(g.pictures(log,24))
        revealed=g.run(log+"25 2 +iris_two\n26 2 -iris_two\n",30)
        assert revealed["bed0"]==(2 if n==1 else 1)
        assert revealed["poppy_seeds"]==9-n and revealed["iris_seeds"]==7
    assert sealed[0]==sealed[1] and sealed[0][0]!=sealed[0][-1]
    print("08 connected pair beats diagonal triple either way, tie denies P1, sealed 1 and 3 cannot change, all 25 pictures identical before reveal")

def room09(g):
    def snap(t,x,y):
        return f"{t} 1 +pointer_inside +pointer_x={x} +pointer_y={y} +pointer_click\n{t+1} 1 -pointer_click\n"
    # Two clicks on opposite sides of the same bullrush in frame 119.
    behind=g.run(snap(119,419,194),120)
    visible=g.run(snap(119,424,194),120)
    assert behind["notice"]==6 and behind["goldfinch"]==behind["album"]==0
    assert visible["goldfinch"]==visible["album"]==1
    assert visible["film"]==behind["film"]==4
    repeats="".join(snap(50+2*i,180+3*i,119+2*i) for i in range(5))
    denied=g.run(repeats,61)
    assert denied["cardinal"]==denied["album"]==1 and denied["film"]==0
    assert denied["result"]=="lost"
    log=snap(3,350,55)+snap(5,350,55)+g.win
    ready=g.run(log,290)
    assert ready["album"]==2 and ready["film"]==1 and ready["result"]=="playing"
    last=g.run(log,291)
    assert last["album"]==3 and last["film"]==0 and last["result"]=="won"
    assert last["cardinal"]==last["kingfisher"]==last["goldfinch"]==1
    print("09 goldfinch blocked at 419 and visible at 424, five cardinal photos lost, third species on last exposure won")

def room10(g):
    ids=[120,150,160,170,180]
    count=g.winner["ticks"]
    req="step 1\n"+"".join(f"body {i}\n" for i in ids)
    p=sp.run([Path(os.getenv("ENG",ENG)).resolve(),"live","game.world","--rules","rules",
              "--inputs","win.log"],cwd=g.game,text=True,timeout=120,capture_output=True,
             input=req*count+"quit\n",check=True)
    pos=[json.loads(line) for line in re.findall(r"^position (.+)$",p.stdout,re.M)]
    rot=[json.loads(line) for line in re.findall(r"^rotation (.+)$",p.stdout,re.M)]
    assert len(pos)==len(rot)==len(ids)*count
    def point(v):
        x,y,z=v
        return x*960/(24-z),y*960/(24-z)
    # Recover socket positions from the centres of the four rendered
    # weights and the rotation of the beam, independently of w.value.
    angles=[]
    for i in range(0,len(pos),len(ids)):
        x,y=point(pos[i])
        _,_,r,w=rot[i]
        angles.append(2*math.atan2(r,w))
        c,s=1-2*r*r,2*r*w
        slots=[]
        for j in range(1,5):
            a,b=point(pos[i+j])
            slot=((a-x)*c+(b-y)*s)/38
            assert abs(slot-round(slot))<.001 and 1<=abs(round(slot))<=6
            slots.append(round(slot))
        assert len(set(slots))==4
        if len(angles)>count-120:
            assert sum(k*slot for k,slot in enumerate(slots,1))==0
    assert max(map(abs,angles))>.1
    tilt=max(map(abs,angles[-120:]))
    speed=max(abs(a-b) for a,b in zip(angles[-121:-1],angles[-120:],strict=True))
    assert tilt<.004 and speed<.00085
    before=g.run(g.win,count-1)
    assert before["result"]=="playing" and before["hold"]==119
    altered=g.run(g.win+f"{count-1} 1 +left\n",count)
    assert altered["result"]=="playing" and altered["hold"]==0
    late=g.run(g.loss,1235)
    assert late["arm_left"]==16 and late["arm_right"]==13 and late["result"]=="lost"
    print(f"10 balanced moments in each of 120 rendered poses, max tilt {tilt:.6f} rad and change {speed:.6f} rad/tick, interruption at 119 reset progress, 16 vs 13 lost")

def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for n in map(int,sys.argv[1:] or range(1,11)):
        globals()[f"room{n:02}"](Trial(n))

if __name__=="__main__":
    main()
