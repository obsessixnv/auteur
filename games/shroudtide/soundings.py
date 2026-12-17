"""Bake walking directions for the compass from the actual decks and obstructions."""
from heapq import heappop, heappush
from itertools import combinations
from math import dist


def gaps(floors):
    """Cover the missing floor with rectangles. A boot can straddle two slabs."""
    cuts=sorted({p[key] for p in floors for key in ("z0","z1")})
    lows=min(p["x0"] for p in floors)-1
    high=max(p["x1"] for p in floors)+1
    out=[]
    for a,b in zip(cuts,cuts[1:]):
        x=lows
        for lo,hi in sorted((p["x0"],p["x1"]) for p in floors if p["z0"]<=a and p["z1"]>=b):
            if lo>x:out.append([x,lo,a,b])
            x=max(x,hi)
        if x<high:out.append([x,high,a,b])
    return out


def touches(start,end,wall,r):
    a,b=0.,1.
    for p,q,i in zip(start,end,(0,2)):
        lo,hi=wall[i]-r,wall[i+1]+r
        if p==q:
            if p<lo or p>hi:return False
        else:
            c,d=(lo-p)/(q-p),(hi-p)/(q-p)
            a,b=max(a,min(c,d)),min(b,max(c,d))
            if a>b:return False
    return True


def bake(level):
    spaces=gaps(level["floors"])
    walls=spaces+[[p[k] for k in ("x0","x1","z0","z1")]
                  for p in level["walls"]+level["fixtures"]]
    gates=[[g["x"]-g["w"]/2,g["x"]+g["w"]/2,g["z"]-.49,g["z"]+.49,g["key"]]
           for g in level["gates"]]
    tasks={3:tuple(level["exit"])}
    chapter=level["level"]
    for x,z,name,key in level["tools"]:
        if name=="wheel":tasks[dict(wreck=2,close=7,dock=10)[chapter]]=x,z
        if name=="shortcut":
            # The diagonal handle juts across the middle of its use circle.
            tasks[6]=x-.8,z-.8
        if name=="chain":tasks[7+key]=x,z
    a,b=(tuple(p)for p in level["links"][0].values())
    points=set(tasks.values())|{a,b}
    # Convex corners of the missing floor are the inside bends of a passage.
    # Leave space for the 0.346 m radius of the diver and a small turning error.
    for x0,x1,z0,z1 in walls+[(g[0],g[1],g[2],g[3])for g in gates]:
        for x in (x0-1.11,x1+1.11):
            for z in (z0-1.11,z1+1.11):
                p=round(x,3),round(z,3)
                if not any(r["x0"]<=x<=r["x1"] and r["z0"]<=z<=r["z1"] for r in level["floors"]):
                    continue
                if not any(touches(p,p,r,.61)for r in walls+gates):points.add(p)
    points=sorted(points)
    edges={p:[] for p in points}
    for p,q in combinations(points,2):
        crossing=p in (a,b) and q in (a,b)
        if not crossing and any(touches(p,q,w,.54)for w in walls):continue
        needed=0
        for w in gates:
            if touches(p,q,w,.54):needed|=w[-1]
        cost=dist(p,q)+(4 if crossing else 0)
        edges[p].append((q,cost,needed))
        edges[q].append((p,cost,needed))

    def solve(goal,mask):
        best={goal:0}
        queue=[(0,goal)]
        after={}
        while queue:
            cost,p=heappop(queue)
            if best[p]!=cost:continue
            for q,step,needed in edges[p]:
                new=step+cost
                if needed&~mask or new>=best.get(q,1e6):continue
                best[q]=new
                after[q]=p
                heappush(queue,(new,q))
        # Open water is the only edge that takes a deliberate button press.
        # All other suggestions must be reachable by walking the shown line.
        return [[*p,round(cost,3),int((p,after.get(p)) in ((a,b),(b,a)))]
                for p,cost in sorted(best.items(),key=lambda item:item[1])]
    routes=[]
    for task,goal in sorted(tasks.items()):
        masks=[0]
        if task==3:
            masks={"wreck":[1],"close":[2,3],"dock":[7]}[chapter]
        if task==7:masks=[0,1]
        if task==10:masks=[3]
        for mask in masks:
            candidates=solve(goal,mask)
            if len(candidates)<2:raise ValueError(f"No approach to {goal}")
            routes.append(dict(task=task,flags=mask,nodes=candidates))
    return dict(blocks=[w+[0] for w in walls]+gates,routes=routes)


def charts(levels):
    return [bake(level)for level in levels if level["links"]]
