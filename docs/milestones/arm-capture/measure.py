"""Measure the Clocktower opening. Angles in radians, positions in metres, 60 Hz.

A decision at 348+i requests a pose for picture 349+i. Hinge angles come from
the relative body quaternions. The rig has no separate hand body, so the wrist
is the distal end of the forearm link, in chest axes relative to shoulder 63.
"""
import argparse, bisect, cmath, csv, hashlib, json, math, os, subprocess, tempfile
from pathlib import Path
from math import sin,cos,pi,hypot,dist,atan2,sqrt,acos

START,STOP,END=348,510,660
N=STOP-START
REST=(0.,-.23)
def check(test,msg):
    if not test: raise ValueError(msg)

def replay(game,tmp):
    game=game.resolve()
    engine=Path(os.environ['AUTEUR_ENGINE']).resolve()
    cli=Path(os.environ.get('AUTEUR','./auteur')).resolve()
    info=json.loads(subprocess.check_output([cli,'inspect',game],timeout=10))
    case=info['cases']['lantern']
    check(not case.get('stage') and case['ticks']>=END,"Need full campaign case lantern")
    env=os.environ.copy()
    tsc=next((cli.parent/'node_modules/@typescript').glob('*/lib/tsc'),None)
    if tsc: env.setdefault('ENG_TSC',str(tsc))
    rules=tmp/'rules'
    rules.mkdir()
    (rules/'_bundle.ts').write_text(''.join(f'/// <reference path="{os.path.relpath(game/f,rules)}" />\n' for f in info['sources']))
    cmd=[engine,'run',game/'platform.world','--levels',game/'game.levels','--rules',rules,
         '--inputs',game/case['inputs'],'--ticks',str(END),'--trace',tmp/'trace.tsv',
         '--hashes',tmp/'hashes','--requests','401']
    log=subprocess.check_output(cmd,cwd=game,env=env,text=True,timeout=120)
    hashes=(tmp/'hashes').read_text().splitlines()
    with (tmp/'trace.tsv').open() as f:
        check(hashes==[f"{r['tick']} {r['hash']}" for r in csv.DictReader(f,delimiter='\t')],'Trace and campaign hashes differ')
    return tmp/'trace.tsv',log

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def inv(q):
    x,y,z,w=q
    return -x,-y,-z,w
def mul(q,r):
    x,y,z,w=q
    a,b,c,d=r
    return (w*a+x*d+y*c-z*b,w*b+y*d+z*a-x*c,w*c+z*d+x*b-y*a,w*d-x*a-y*b-z*c)
def rot(q,v): return mul(mul(q,(*v,0)),inv(q))[:3]
def hinge(parent,child):
    x,y,z,w=mul(inv(parent),child)
    return math.remainder(2*atan2(x,w),2*pi)
def endpoint(s,e):
    return 0,-.32*cos(s)-.34*cos(s+e),-.32*sin(s)-.34*sin(s+e)
def pose(row):
    words=row['bodies'].split()
    ids=(10,11,12,22,32,33,34)
    p,q={},{}
    for i in range(0,len(words),8):
        k=int(words[i])
        if k not in ids: continue
        p[k]=tuple(map(float,words[i+1:i+4]))
        q[k]=tuple(map(float,words[i+4:i+8]))
        check(all(map(math.isfinite,p[k])) and abs(hypot(*q[k])-1)<.0001,'Invalid pose')
    check(len(p)==len(ids),'Missing actor body')
    arm=hinge(q[10],q[33]),hinge(q[33],q[34])
    # Capsule half-length 0.225/2 + radius 0.055 ≈ authored 0.17 m anchor.
    tip=sub(p[34],rot(q[34],(0,.17,0)))
    local=sub(rot(inv(q[10]),sub(tip,p[10])),(.327,.144,0))
    tilt=acos(max(-1,min(1,rot(q[10],(0,1,0))[1])))
    def horizontal(k): return p[k][0],p[k][2]
    return dict(arm=arm,wrist=local,head=tip[1]-p[11][1],
        hip_y=p[12][1],tilt=tilt,hip=horizontal(12),left=horizontal(22),right=horizontal(32),
        closure=dist(local,endpoint(*arm)))

def ease(x):
    x=min(1,max(0,x))
    return x**3*(10-15*x+6*x*x)
def blend(a,b,w): return tuple(x+(y-x)*w for x,y in zip(a,b))

def swing(row,t):
    # Reconstruct the small residual stride from the committed footprint
    # history visible *after* this decision, as in steer.ts / footwork.ts.
    v={k:float(n) for k,n in (s.split('=') for s in row['values'].split())}
    period=v['period']
    phase=t+v['lead']-v['ready']
    step=math.floor(phase/period)
    newest=math.floor((phase+v['preview'])/period)
    i=6+step%2
    u=i+phase/period-step
    def mark(j):
        k=min(10,max(0,newest-step+i+2-j))
        return tuple(v[f'p1_{axis}{k}'] for axis in 'xza')
    def foot(k):
        x,z,a=mark(k+2)
        d=(-1 if k%2 else 1)*v['plant']
        return x+d*cos(a),z-d*sin(a)
    def support(k):
        if k<0: return mark(0)[:2]
        if mark(k)==mark(k+2): return blend(foot(k-2),foot(k-1),.5)
        return foot(k-1)
    def ref(p):
        x,z=support(i-7)
        for j in range(i-6,i+8):
            dx,dz=sub(support(j),support(j-1))
            a=.5*math.exp(-v['omega']*period/60*abs(p-j))
            weight=a if p<j else 1-a
            x+=dx*weight
            z+=dz*weight
        return x,z
    walk=min(1,dist(ref(u+.005),ref(u-.005))*12000/period)
    return -v['arm']*cos(pi*u)*walk,-.23

def old(row,i):
    a=ease(i/52)*ease((158-i)/45)
    f=sin((i-46)*2*pi/32)
    return blend(swing(row,START+i),(-2.2-.08*f,-1.02-.62*f),a)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def markers(path,c):
    # Reconstruct angles independently with complex vectors. In image
    # coordinates down is rest. A rightward swing has a negative hinge angle.
    check(digest(path)==c['pose_sha256'],'Different marker file')
    width,height=map(int,c['size'].split('x'))
    def bone(p,q):
        return complex(height*(q[1]-p[1]),-width*(q[0]-p[0]))
    times,angles=[],[]
    for frame in json.loads(path.read_text())['frames']:
        a,b,d=(frame['joints'][name] for name in ('shoulder','elbow','wrist'))
        if min(a[2],b[2],d[2])<c['confidence']: continue
        arm=bone(a,b)
        angles.append((cmath.phase(arm),cmath.phase(bone(b,d)/arm)))
        times.append(frame['ms'])
    check(2<=len(times)==c['observed'] and times[0]==0,'Unexpected marker sequence')
    errors=[]
    for i,raw in enumerate(c['targets']):
        ms=min(i*1000/60,times[-1])
        j=min(len(times)-2,bisect.bisect_right(times,ms)-1)
        ref=blend(angles[j],angles[j+1],(ms-times[j])/(times[j+1]-times[j]))
        errors.extend(map(abs,sub(ref,raw)))
    check(max(errors)<=.000000051,'Wrong marker-to-angle fit')
    return max(errors)

def targets(rows,args):
    if not args.clip:
        check(not args.markers,'Supply --clip with --markers')
        goals=[old(rows[t+1],t-START) for t in range(START,STOP)]
        return goals,[(None,None,None)]*N,{}
    c=json.loads(args.clip.read_text())
    check(c['joints']==[63,64] and c['facing']=='right' and c['ticks']==N,'Different rig')
    check(digest(args.project/'platform.world')==c['world_sha256'],'Different platform')
    helper=args.project/'rules/arm.ts'
    check(digest(helper)==c['helper_sha256'],'Different arm helper')
    table=json.loads(helper.read_text().split('const armSamples = ',1)[1].split(';',1)[0])
    check(len(table)==N and table==[[*p,w] for p,w in zip(c['targets'],c['weights'],strict=True)],
          'Different arm samples')
    goals=[blend(REST,(s,e),w) for s,e,w in table]
    delta=max(dist(goal,blend(swing(rows[START+1+i],START+i),(s,e),w))
              for i,(goal,(s,e,w)) in enumerate(zip(goals,table)))
    check(delta<=.001,'Residual stride exceeds the rest approximation')
    fit=dict(rest_approximation_rad=delta)
    if args.markers:
        fit['marker_error_nanorad']=markers(args.markers,c)*1e9
    return goals,table,fit

def error(actual,desired):
    # Fit one shift to all 162 samples at 0.1 tick resolution. Linear
    # interpolation is used only for the lag diagnostic, never for a pass.
    def stats(offset):
        ticks,n=divmod(offset,10)
        miss=[]
        for i,goal in enumerate(desired):
            t=START+1+i+ticks
            p=actual[t] if not n else blend(actual[t],actual[t+1],n/10)
            miss.append(dist(p,goal))
        return sqrt(sum(x*x for x in miss)/N),max(miss)
    now=stats(0)
    lag=min(range(151),key=lambda d:stats(d)[0])
    return dict(rmse=now[0],peak=now[1],lag_ticks=lag/10,aligned_rmse=stats(lag)[0])

def calc(trace,log,args):
    with trace.open() as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    check(len(rows)==END+1 and all(int(row['tick'])==i for i,row in enumerate(rows)),'Incomplete native replay')
    check(all(r['level']=='platform' and int(r['local'])==i for i,r in enumerate(rows[:END]))
          and rows[END]['event']=='exit platform depart yard','Unexpected opening or cut')
    for t in range(START,STOP+2):
        buttons={k:int(a or '1') for k,_,a in (word.partition('=') for word in rows[t]['input'].split())}
        gesture='1:stage_gesture_wave' in buttons
        motion='1:stage_clip' in buttons
        check((gesture or motion)==(START<t<=STOP),f'Incorrect gesture span at picture {t}')
        if gesture or motion:
            key='1:stage_clip_age' if motion else '1:stage_gesture_age'
            check(buttons.get(key,0)==t-START-1,f'Incorrect cue age at picture {t}')
    poses=[pose(r) for r in rows[:END]]
    target,table,fit=targets(rows,args)
    span=poses[START+1:STOP+1]
    window=poses[START:]
    measured=[p['arm'] for p in poses]
    wrist=[p['wrist'] for p in poses]
    # One independent native request sample at age 52.
    sample=[float(s.split()[3]) for k in (63,64) for s in log.splitlines() if s.startswith(f"request motor {k} ")]
    check(len(sample)==2 and 'requests 401 platform 400 ' in log,'Missing request sample')
    sample_error=max(map(abs,sub(sample,target[52])))
    arms=[error([(p[k],) for p in measured],[(p[k],) for p in target]) for k in (0,1)]
    hand=error(wrist,[endpoint(*goal) for goal in target])
    peak=max(range(START+1,STOP+1),key=lambda t:wrist[t][1])
    hand.update(peak_picture=peak,peak_xyz=wrist[peak],peak_above_head_center=max(p['head'] for p in span),
                reach_y=max(p['wrist'][1] for p in span)-min(p['wrist'][1] for p in span))
    def drift(key): return max(dist(p[key],window[0][key]) for p in window)
    def fall(p): return p['hip_y']<.65 or p['tilt']>pi/3
    minimum=min(p['hip_y'] for p in poses)
    stability=dict(min_hip_y=minimum,peak_tilt_deg=math.degrees(max(p['tilt'] for p in window)),
                   hip_drift=drift('hip'),shoe_drift=max(drift('left'),drift('right')),
                   fall_pictures=sum(fall(p) for p in poses),wrist_closure=max(p['closure'] for p in window))
    def neutral(t): return max(map(abs,sub(measured[t],REST)))
    settle=dict(at_end=measured[STOP],at_30=measured[STOP+30],final=measured[-1],
                peak_after_30=max(neutral(t) for t in range(STOP+30,END)),
                ticks_to_rest=1+max((t-STOP for t in range(STOP,END) if neutral(t)>.06),default=-1))
    # Provisional opening-specific regression budgets. All physical errors
    # are unshifted. These are engineering checks, not a verdict on acting.
    gates=dict(request_401=(sample_error,.002),shoulder_rmse=(arms[0]['rmse'],.20),
               elbow_rmse=(arms[1]['rmse'],.20),wrist_rmse=(hand['rmse'],.15),
               peak_angle_error=(max(a['peak'] for a in arms),.70),
               rest_error=(settle['peak_after_30'],.06),falls=(stability['fall_pictures'],0),
               hip_drift=(drift('hip'),.10),shoe_drift=(stability['shoe_drift'],.03),
               tilt_deg=(stability['peak_tilt_deg'],15),closure=(stability['wrist_closure'],.003))
    failed=[name for name,(value,limit) in gates.items() if not value<=limit]
    if wrist[peak][1]<0: failed.append('wrist_never_reaches_shoulder')
    if args.tsv:
        with args.tsv.open('x') as out:
            print('picture\tage\tweight\traw63\traw64\ttarget63\ttarget64\tmeasured63\tmeasured64\twrist_x\twrist_y\twrist_z',file=out)
            for i,(a,b,weight) in enumerate(table):
                t=START+i+1
                values=[weight,a,b,*target[i],*measured[t],*wrist[t]]
                print(t,i,*('' if x is None else f'{x:.7f}' for x in values),sep='\t',file=out)
    return dict(passed=not failed,failed=failed,reference='weighted clip' if args.clip else 'analytic greet',fit=fit,
                pictures=[START+1,STOP],samples=N,last_platform_hash=rows[END-1]['hash'],cut_hash=rows[END]['hash'],
                request_401=dict(native=sample,reference=target[52],max_error=sample_error),
                shoulder_rad=arms[0],elbow_rad=arms[1],wrist_m=hand,stability=stability,
                recovery_rad=settle,limits={k:v for k,(_,v) in gates.items()},min_peak_wrist_y=0)

def compact(o):
    if isinstance(o,float): return round(o,6)
    if isinstance(o,(tuple,list)): return [compact(x) for x in o]
    if isinstance(o,dict): return {k:compact(v) for k,v in o.items()}
    return o

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--clip',type=Path,help='arm.json exported by games/clocktower/act.py')
    parser.add_argument('--markers',type=Path,help='Cross-check the right-facing clip against tracked.json')
    parser.add_argument('--tsv',type=Path,help='New table for all 162 wave samples')
    args=parser.parse_args()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            trace,requests=replay(args.project,Path(tmp))
            result=calc(trace,requests,args)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as err:
        parser.error(str(err))
    print(json.dumps(compact(result),indent=2,allow_nan=False))
    raise SystemExit(0 if result['passed'] else 1)
