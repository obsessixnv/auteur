"""Perturb drives without changing the editable project. Output machine-readable bounds."""
import argparse
import json
import random
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

CLI=Path(__file__).resolve().parents[2]/'auteur'
LIMITS=dict(peak=18,stretch=.12,altitude=10.4,drift=.02)
PHYSICS=dict(spin=90,anchor_error=.12)


def drives():
    for delay in (80,100,110,120,125,130,140,155,185):
        for depth in ('','back','front'):
            moves=['60 1 +start +right'+(' +'+depth if depth else ''),'61 1 -start']
            if depth:
                moves.append('85 1 -'+depth)
            moves.extend([f'{60+delay} 1 -right +brake',f'{110+delay} 1 -brake'])
            yield 'brake'+str(delay)+depth,moves
    for delay in (80,100,135):
        moves=['60 1 +start +right','61 1 -start']
        for k in range(1,7):
            moves.append(f'{60+k*delay} 1 '+('-right +left' if k%2 else '-left +right'))
        yield 'reverse'+str(delay),moves


def irregular(seed, *, full_shift=False):
    """Mix short taps and long reversals on both axes with independent braking."""
    rng=random.Random(seed)
    held={'right'}
    log=['60 1 +start +right','61 1 -start']
    tick=60+rng.randrange(18,166)
    # Start on tick 60. Leave the final tick to resolve the 1,800-tick shift.
    until=1859 if full_shift else 1030
    while tick<until:
        horizontal=rng.choice(('left','right','right',''))
        depth=rng.choice(('front','back','',''))
        brake=rng.choice(('brake','','','',''))
        keys={horizontal,depth,brake}-{''}
        changes=['-'+k for k in sorted(held-keys)]+['+'+k for k in sorted(keys-held)]
        if changes:
            log.append(f'{tick} 1 ' + ' '.join(changes))
        tick+=rng.choice((1,2,7,17,30,44,68,90,120,165))
        held=keys
    return log


def stress(source, routes=None, out=None, *, full_shift=False):
    if out is not None and (out.resolve().is_relative_to(source.resolve()) or out.exists() or out.is_symlink()):
        raise ValueError("Choose a new folder outside the game")
    routes=dict(drives() if routes is None else routes)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'yard'
        shutil.copytree(source,path,ignore=shutil.ignore_patterns('.auteur','review','.git'))
        spec=path/'auteur.json'
        data=json.loads(spec.read_text())
        data['cases']={}
        for name,log in routes.items():
            filename='takes/'+name+'.log'
            (path/filename).write_text('\n'.join(log)+'\n')
            data['cases'][name]=dict(ticks=1920 if full_shift else 1080,inputs=filename,expect='unfinished',
                                     measure=[*LIMITS,'end','cleared','snags'],physics=PHYSICS)
        spec.write_text(json.dumps(data))
        result=subprocess.run([CLI,'batch',path,'--jobs','4'],capture_output=True,
                              text=True,timeout=480)
        if result.returncode not in (0,1):
            raise RuntimeError(result.stderr+result.stdout[:600])
        reports=json.loads(result.stdout)['reports']
        if not reports or any('physics' not in r for r in reports):
            raise RuntimeError(str([r.get('error') for r in reports if 'physics' not in r])[:1200])
        runs={r['case']:r for r in reports}
        if runs.keys()!=routes.keys() or len(reports)!=len(routes):
            raise RuntimeError('Incomplete drive batch')
        if out is not None:
            subprocess.run([CLI,'experiment',path,out],stdout=subprocess.DEVNULL,check=True,timeout=60)
        return runs


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--rough',type=int,metavar='SEED',help="Begin an irregular drive batch with this seed")
    parser.add_argument('--count',type=int,help="Number of consecutive irregular drives, default 64")
    parser.add_argument('--full-shift',action='store_true',
                        help="Play through the entire shift and check a further second of motion")
    parser.add_argument('--out',type=Path,help="Save an editable experiment with every tested input")
    args=parser.parse_args()
    if args.count is not None and (args.rough is None or not 1<=args.count<=64):
        parser.error('Use --count 1–64 with --rough')
    if args.rough is not None and args.rough<0:
        parser.error('Use a nonnegative seed')
    routes=dict(drives()) if args.rough is None else {
        'rough'+str(i):irregular(i,full_shift=args.full_shift) for i in range(args.rough,args.rough+(args.count or 64))}
    runs=stress(args.project,routes,args.out,full_shift=args.full_shift)
    failed=[name for name,r in runs.items() if not r['passed'] or
            (args.full_shift and r['peaks']['end'] not in (1,2,3)) or
            any(r['peaks'][k]>bound for k,bound in LIMITS.items())]
    cases={name:r['peaks'] for name,r in runs.items()}
    physics={name:r['physics'] for name,r in runs.items()}
    print(json.dumps(dict(limits=LIMITS,failed=failed,ticks=1920 if args.full_shift else 1080,
          maxima={k:max(r[k] for r in cases.values()) for k in LIMITS},cases=cases,
          physics=physics,failed_inputs={name:routes[name] for name in failed}),indent=2))
    sys.exit(bool(failed))
