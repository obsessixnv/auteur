"""Score observed movement without relying on the planner's footholds."""
from itertools import groupby
import math
from courses import demand
from plant import check_run, rest_motion


def runs(rows,predicate):
    return [list(group) for match,group in groupby(rows, predicate) if match]


def airborne(r):
    return r['left']==r['right']==0


def steps(rows):
    results = []
    for side in ['left','right']:
        toe = side[0]
        for group in runs(rows,lambda r:r[side]==0):
            start,end = int(group[0]['t'])-2,int(group[-1]['t'])
            if start<0 or end>=len(rows) or len(group)<3:
                continue
            advance = rows[end][toe+"z"]-rows[start][toe+"z"]
            if advance>.14 and max(r[toe+'sole'] for r in group)>.025:
                results.append((end+1,side))
    return sorted(results)


def alternations(plant):
    # Landing on both feet cannot earn a change of support.
    distinct = []
    for _,tracks in groupby(plant,lambda p:p[0]):
        pair = list(tracks)
        if len(pair)==1:
            distinct.append(pair[0])
    return sum(a[1]!=b[1] for a,b in zip(distinct,distinct[1:]))


def turn(trial,frame):
    requests = [s.split()[-1] for s in (trial.path/"play.log").read_text().splitlines()]
    side = next(i for i in requests if i in ("+left","+right") or i.startswith("+steer="))
    sign = 1 if side == "+left" or side.startswith("+steer=-") else -1
    dx = frame["px"] - trial.origin[0]
    demand(dx*sign>.03,f"no directed turn for {side}, lateral movement {dx:.4f}")
    return dx


def landings(rows):
    return [(t,side) for t,side in steps(rows) if 144<t<=312 and
            all(r[side] and not (r["left"] and r["right"]) for r in rows[t-1:t+1])]


def sprint(trial,rows,boards,control):
    """Check cadence in isolation. Actual runs must also pass planted_run."""
    del boards,control
    # More than 4 m of displacement at a run, while steering. Measure
    # the whole interval including the slow portions of each step.
    first,last = rows[143],rows[311]
    distance = math.hypot(last['px']-first['px'],last['pz']-first['pz'])
    average = 60*distance/(last['t']-first['t'])
    flights = [g for g in runs(rows[143:312],airborne) if len(g)>=2 and
               any(min(r["lsole"],r["rsole"])>.001 for r in g)]
    legs = landings(rows)
    forward = last["pz"]-first["pz"]
    changes = alternations(legs)
    delta = turn(trial,last)
    info = f"stride_m {distance:.5f} forward_m {forward:.5f} m/s {average:.5f} flights {len(flights)} changes {changes} turn_m {delta:.4f}"
    demand(average>=1.5 and distance>=4. and forward>=4. and len(flights)>=4 and changes>=4,info)
    return info


def planted_run(trial,rows,boards,control):
    cadence = sprint(trial,rows,boards,control)
    grip = check_run(rows,landings(rows),alternations)
    return f"{cadence} {grip}"


def gap(trial,rows,boards,control):
    del control
    near,far = boards[0].end,boards[1].start
    for side in ["left","right"]:
        support(rows,side,2)
    before = rows[trial.start-1]
    demand(before['left']==before['right']==1 and max(before['lfront'],before['rfront'])<=near,"not on approach")
    spans = [g for g in runs(rows,airborne) if len(g)>=5]
    demand(len(spans)==1,f"long flight count {len(spans)}")
    air = spans[0]
    take,land = int(air[0]['t'])-2,int(air[-1]['t'])
    demand(take>=trial.start and land<len(rows),"incomplete jump")
    clearance = max(min(r['lsole'],r['rsole']) for r in air)
    margin = min(min(r["lback"],r["rback"])-far for r in rows[-60:])
    vz = rows[take]['cvy']
    # Also check that vertical velocity changes under normal gravity in
    # the middle of the flight. A temporary support cannot earn a jump.
    gravity = (air[-2]['cvy']-air[1]['cvy'])*60/(len(air)-3)
    info = (f"unsupported {len(air)} clearance {clearance:.4f} margin {margin:.5f} "
            f"launch {vz:.4f} gravity {gravity:.4f} crossing {rows[take]['cz']:.4f} {rows[land]['cz']:.4f}")
    demand(rows[take]["cz"]<=near and rows[land]["cz"]>=far and
           max(rows[take]["left"],rows[take]["right"])==1 and
           max(rows[land]["left"],rows[land]["right"])==2 and
           clearance>.03 and margin>0. and vz>.25 and abs(gravity+9.81)<.1,info)
    return info


def support(rows,side,count):
    """Track both ends of a seam contact, including the higher ID."""
    last = first = 0
    previous = set()
    for r in rows:
        mask = int(r[side[0]+"boards"])
        ids = [i for i in range(1,count+1) if mask & (1<<i)]
        demand(sum(1<<i for i in ids)==mask and (ids[0] if ids else 0)==r[side],
               f"{side} contact mask {mask} at {r['t']}")
        if ids:
            lo,hi = ids[0],ids[-1]
            demand(first<=lo and last<=hi<=last+1 and hi-lo<=1
                   and all(i>=last or i in previous for i in ids),
                   f"{side} boards {ids} after {first}..{last} at {r['t']}")
            first,last=lo,hi
        previous=set(ids)
    demand(last==count,f"{side} ended on {last}")


def ascent(trial,rows,boards,control):
    del control
    delta = turn(trial,rows[-1])
    demand(not any(map(airborne,rows)), "jumped over a board")
    contacts=[]
    ramps=[]
    heights=[]
    for side in ["left","right"]:
        support(rows,side,4)
        history=[int(b) for b,_ in groupby(int(r[side]) for r in rows if r[side])]
        demand(history==[1,2,3,4], f"{side} boards {history}")
        supported = [r for r in rows if r[side]]
        first = next(i for i,r in enumerate(supported) if r[side]==2)
        low, high = supported[first-1:first+1]
        height = high[side[0]+"sole"]-low[side[0]+"sole"]
        demand(high["t"]-low["t"]>2 and .28<=height<=.32,f"{side} did not step up {height:.5f}")
        heights.append(height)
        slope = [r[side[0]+"z"] for r in supported if r[side]==3]
        ramps.append(slope[-1]-slope[0])
        demand(ramps[-1]>=1,f"{side} ramp {ramps[-1]:.5f}")
        for i,b in enumerate(boards,1):
            # Reject a mere brush against the end of a board. Each shoe
            # has to support the hiker well inside each level.
            stance = [r for r in rows if r[side]==i and b.start+.07<r[side[0]+"z"]<b.end-.07]
            demand(len(stance)>=8,f"board {i} {side} {len(stance)} contact ticks")
            contacts.append(len(stance))
    top = boards[-1].low
    demand(all(abs(r[key]-top)<.02 for key in ["lsole","rsole"] for r in rows[-60:]),"top shoe height")
    return "stance "+" ".join(map(str,contacts))+f" top_m {top:.6f} lateral_m {delta:.5f} step_m {min(heights):.5f} slope_m {min(ramps):.5f}"


def shove(trial,rows,boards,control):
    del boards
    plant = steps(rows)
    response=[]
    for start,direction in trial.pushes:
        perturbation=max(direction*(r["px"]-q["px"]) for r,q in
                         zip(rows[start:start+45],control[start:start+45],strict=True))
        moved = rows[start+179]['pz']-rows[start+14]['pz']
        prior = rows[start-1]['pz']-rows[start-61]['pz']
        after = [(t,side) for t,side in plant if start+15<t<=start+180]
        changes = alternations(after)
        info = f"push {direction*100}@{start} x {perturbation:.5f} before {prior:.4f} after {moved:.4f} changes {changes}"
        demand(perturbation>.02 and moved>.5 and prior>.14 and changes>=2,info)
        response.append(info)
    demand(max((len(g) for g in runs(rows,airborne)),default=0)<=2,"lost support")
    return " ".join(response)


def score(trial,boards,observed,idle,control):
    rows,stats=observed
    stationary,s=idle
    demand(not int(s['bad']) and not int(s['judges']), "counterfactual fell")
    displacement=max(math.hypot(r["px"]-trial.origin[0],r["pz"]-trial.origin[1]) for r in stationary)
    demand(displacement<.15 and max(r['left']+r['right'] for r in stationary)<=2,
           f"moved without request {displacement:.4f}")
    demand(stats["trace"]!=s["trace"],"same outcome without input")
    demand(not int(stats["bad"]) and not int(stats["judges"]),f"fall at {stats['bad']} judges {stats['judges']}")
    demand(float(stats["height"])>1.0 and float(stats["up"])>.8, "upright torso")
    demand(float(stats["torque"])<=1. and float(stats["anchor"])<.01,
           f"torque {stats['torque']} joint separation {stats['anchor']}")
    if trial.name in ("sprint","ascent"):
        straight,reference=control
        demand(not int(reference['bad']) and not int(reference['judges']),"failed straight run")
        i = 311 if trial.name=="sprint" else -1
        dx = turn(trial,rows[i])
        response = math.copysign(1,dx)*(rows[i]["px"]-straight[i]["px"])
        demand(response>.03,f"only {response:.4f} m against straight control")
    if trial.name=="shove":
        empty,reference=control
        demand(not int(reference['bad']) and not int(reference['judges']),"failed no-load run")
        demand(empty[:trial.pushes[0][0]]==rows[:trial.pushes[0][0]],"moved before impact")
    checks={"sprint":planted_run,"gap":gap,"ascent":ascent,"shove":shove}
    info=checks[trial.name](trial,rows,boards,control[0] if control else None)
    if trial.name in ("sprint","ascent"):
        info += f" against_straight {response:.4f}"
    stop = (trial.start+80 if trial.name=="gap" else trial.release)+120
    return f"{info} {stopped(rows,stop,len(boards))} idle {displacement:.4f}"


def stopped(rows,stop,board):
    rest = rows[stop-1:]
    demand(len(rest)>=61,"short stop")
    demand(all(r["left"]==r["right"]==board for r in rest),"unsupported stop")
    peak=drift=0.
    for x,z,vx,vz in [('px','pz','vx','vz'),('chest_x','chest_z','chest_vx','chest_vz')]:
        peak=max(peak,max(math.hypot(r[vx],r[vz]) for r in rest[1:]))
        drift=max(drift,max(math.hypot(r[x]-rest[0][x],r[z]-rest[0][z]) for r in rest[1:]))
    demand(peak<.15 and drift<.05,f"stop speed {peak:.5f} drift {drift:.5f}")
    peak3,drift3 = rest_motion(rest)
    return f"stopped {peak:.5f} drift {drift:.5f} speed3 {peak3:.5f} drift3 {drift3:.5f}"
