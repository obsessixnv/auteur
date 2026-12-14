"""Cross-check response forces and replay state against the campaign clock."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import csv
import subprocess as sp
import sys
from routes import KIT, read

PROBE=Path('target/release/examples/porter_load')


def exam(opt, root):
    hands=root/'hands.log'
    out=sp.run([PROBE,opt.world,opt.rules],input=f'{hands} 2020\n',text=True,
               capture_output=True,timeout=210)
    (root/(opt.tag+'.log')).write_text(out.stderr)
    assert out.returncode in (0,1) and out.stdout, (root,out.stderr)
    row,=list(csv.DictReader(out.stdout.splitlines(),delimiter='\t'))
    hashes=row.pop('states').split()
    if not opt.isolated:
        seen=[r['state'] for r in read(root/'pair.tsv') if r['level']=='freight']
        assert seen==hashes[:-1], (root, len(seen),len(hashes), next((i for i,(a,b) in enumerate(zip(seen,hashes)) if a!=b),None))
        row['matched']=len(seen)
    row['seed']=int(root.name)
    row.pop('file')
    print(root.name,row['status'],row['strict'],row['plant'],row['skid'],row['reason'],flush=True)
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('world',type=Path)
    parser.add_argument('runs',type=Path)
    parser.add_argument('--rules',type=Path,default=KIT/'rules')
    parser.add_argument('--tag',default='load')
    parser.add_argument('--jobs',type=int,default=3)
    parser.add_argument('--isolated',action='store_true')
    parser.add_argument('--seeds',type=int,default=20)
    opt=parser.parse_args()
    roots=[opt.runs/f'{i:02}' for i in range(opt.seeds)]
    with ThreadPoolExecutor(max_workers=opt.jobs) as pool:
        rows=list(pool.map(lambda p:exam(opt,p),roots))
    with (opt.runs/(opt.tag+'.tsv')).open('w') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('matched',sum(row.get('matched',0) for row in rows))
    for k in ('flight','both','advance','upright','residual','residual_four','a_n','b_n',
              'a_low_n','b_low_n','gap','torque_ratio','skid','skid_total'):
        col=[float(row[k]) for row in rows]
        print(k,min(col),max(col))
    print('support, forearms only, plant',*(sum(row[k]=='pass' for row in rows)
           for k in ('status','strict','plant')))
    if any(row[k]!='pass' for row in rows for k in ('status','strict','plant')):
        raise SystemExit(1)


if __name__=='__main__':
    main()
