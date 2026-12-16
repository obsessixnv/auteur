"""Perturb drives without changing the editable project. Output machine-readable bounds."""
import json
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


def stress(source):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'yard'
        shutil.copytree(source,path,ignore=shutil.ignore_patterns('.auteur','review','.git'))
        spec=path/'auteur.json'
        data=json.loads(spec.read_text())
        data['cases']={}
        for name,log in drives():
            filename='takes/'+name+'.log'
            (path/filename).write_text('\n'.join(log)+'\n')
            data['cases'][name]=dict(ticks=1080,inputs=filename,expect='unfinished',
                                     measure=[*LIMITS,'end','cleared','snags'],physics=PHYSICS)
        spec.write_text(json.dumps(data))
        result=subprocess.run([CLI,'batch',path,'--jobs','4'],capture_output=True,
                              text=True,timeout=480)
        if result.returncode not in (0,1):
            raise RuntimeError(result.stderr+result.stdout[:600])
        reports=json.loads(result.stdout)['reports']
        if not reports or any('physics' not in r for r in reports):
            raise RuntimeError(str([r.get('error') for r in reports if 'physics' not in r])[:1200])
        return {r['case']:r for r in reports}


if __name__=='__main__':
    runs=stress(Path(sys.argv[1]))
    failed=[name for name,r in runs.items() if not r['passed'] or
            any(r['peaks'][k]>bound for k,bound in LIMITS.items())]
    cases={name:r['peaks'] for name,r in runs.items()}
    physics={name:r['physics'] for name,r in runs.items()}
    print(json.dumps(dict(limits=LIMITS,failed=failed,
          maxima={k:max(r[k] for r in cases.values()) for k in LIMITS},cases=cases,
          physics=physics),indent=2))
    sys.exit(bool(failed))
