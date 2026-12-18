#!/usr/bin/env python3
"""Prove a lantern save in a second process against uninterrupted native play."""
import argparse,hashlib,json,re,subprocess,tempfile,time
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('game',type=Path,help='Trusted Linux executable')
parser.add_argument('project',type=Path)
parser.add_argument('output',type=Path)
parser.add_argument('--case',default='open')
parser.add_argument('--at',type=int,required=True,help='Lantern activation picture from instrumented events')
parser.add_argument('--after',type=int,default=610)
args=parser.parse_args()
root=args.project.resolve()
manifest=json.loads((root/'auteur.json').read_text())
case=manifest['cases'][args.case]
log=root/case['inputs']
exe=args.game.resolve()
assert exe.is_file() and args.at>1 and args.after>=1 and args.at+args.after<=case['ticks']
assert not args.output.exists(), 'Choose a new report file'

def sha(path):
    d=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(262144): d.update(b)
    return d.hexdigest()

def continuation(log,cut):
    held={}
    lines=[]
    for row in log.read_text().splitlines():
        terms=row.split('#',1)[0].split()
        if not terms: continue
        tick,seat,*changes=terms
        assert seat=='1'
        for change in changes:
            if int(tick)<cut:
                key=change[1:].split('=')[0]
                if change[0]=='+': held[key]=change
                else: held.pop(key,None)
        if int(tick)>=cut: lines.append(' '.join([str(int(tick)-cut),seat,*changes]))
    if held: lines.insert(0,'0 1 '+' '.join(held.values()))
    return '\n'.join(lines)+'\n'

info=dict(game=sha(exe),inputs=sha(log),case=args.case,activation=args.at,continuation=args.after,runs=[])
with tempfile.TemporaryDirectory() as work:
    work=Path(work)
    checkpoint=work/'lantern.save'
    tail=work/'resume.log'
    tail.write_text(continuation(log,args.at))
    def run(name,count,inputs,save=False):
        file=work/(name+'.hashes')
        cmd=[exe,'--verify',str(count),'--inputs',inputs,'--hashes',file]
        if save: cmd.extend(['--progress',checkpoint])
        start=time.monotonic()
        result=subprocess.run(cmd,cwd=work,capture_output=True,text=True)
        elapsed=time.monotonic()-start
        if result.returncode:
            raise RuntimeError(result.stdout[-1600:]+result.stderr[-1600:])
        states={int(a):b for a,b in (line.split() for line in file.read_text().splitlines())}
        events=[line for line in result.stdout.splitlines() if re.match('checkpoint |restored |level |ok tick |outcome ',line)]
        info['runs'].append(dict(name=name,ticks=count,states=len(states),from_tick=min(states),to_tick=max(states),
                                 elapsed_s=round(elapsed,4),hashes_sha256=sha(file),events=events))
        return states
    expected=run('uninterrupted',args.at+args.after,log)
    prefix=run('earn',args.at,log,True)
    assert checkpoint.is_file(), 'No progress file at the requested lantern'
    header=checkpoint.read_text().split('proof ',1)[0].splitlines()
    info['save_header']=header
    assert 'tick '+str(args.at) in header
    info['save_digest']=sha(checkpoint)
    suffix=run('resume',args.after,tail,True)
    assert set(prefix)==set(range(args.at+1)), (min(prefix),max(prefix))
    assert set(suffix)==set(range(args.at,args.at+args.after+1)), (min(suffix),max(suffix))
    combined=prefix|suffix
    info['differing_pictures']=[i for i in expected if expected[i]!=combined.get(i)]
    info['passed']=not info['differing_pictures'] and prefix[args.at]==suffix[args.at]
args.output.parent.mkdir(exist_ok=True,parents=True)
args.output.write_text(json.dumps(info,indent=2)+'\n')
print(json.dumps(info))
raise SystemExit(0 if info['passed'] else 1)
