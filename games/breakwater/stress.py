"""Perturb drives without changing the editable project. Output machine-readable bounds."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

CLI=Path(__file__).resolve().parents[2]/'auteur'
LIMITS=dict(peak=18,stretch=.12,altitude=10.4,drift=.02)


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
                                     measure=[*LIMITS,'end','cleared','snags'])
        spec.write_text(json.dumps(data))
        result=subprocess.run([CLI,'batch',path,'--jobs','4'],capture_output=True,
                              text=True,timeout=480)
        if result.returncode:
            raise RuntimeError(result.stderr+result.stdout[:600])
        reports=json.loads(result.stdout)['reports']
        return {r['case']:r['peaks'] for r in reports}


if __name__=='__main__':
    runs=stress(Path(sys.argv[1]))
    failed=[name for name,r in runs.items() if any(r[k]>bound for k,bound in LIMITS.items())]
    print(json.dumps(dict(limits=LIMITS,failed=failed,
          maxima={k:max(r[k] for r in runs.values()) for k in LIMITS},cases=runs),indent=2))
    sys.exit(bool(failed))
