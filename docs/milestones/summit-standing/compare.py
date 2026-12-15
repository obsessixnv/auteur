"""Reproduce the two frozen Summit variants under thirty seconds of rest."""
from argparse import ArgumentParser
from contextlib import chdir
import csv
from dataclasses import replace
import hashlib
from itertools import pairwise
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'docs/milestones/summit-balance'))
import check
from courses import observe, replay, demand
from interruptions import stage, actions, grade
from plant import planted_distance, stances
from starts import more

def samplekeys():
    for family,first,count in [('pause',181001,6),('hold',182001,3),('pad',183001,3)]:
        for index in range(first,first+count):
            play=actions(family,index)
            yield family,index,''.join(f"{n} 1 {a}\n" for n,a in play),play[-1][0]

def extended(t,group,boards):
    rows,stats=observe([t],jobs=1)[t.seed]
    _,second=replay(t)
    assert second==(stats['hash'],stats['trace'])
    status=[]
    try:more.grade(t,rows,stats)
    except ValueError as ex:status.append('physical '+str(ex))
    try:grade(group,t,rows,stats,boards)
    except ValueError as ex:status.append('motion '+str(ex))
    mm=math.inf
    try:
        mm=1000*max(sum(parts)for side in ('left','right')for tick,parts,_ in stances(rows,side)if tick<=312 and tick+len(parts)>=144)
        if mm>50:status.append('skid')
    except ValueError as ex:status.append(str(ex))
    rest=rows[t.release+119:]
    assert len(rest)==1801
    lost=sum(not r['left']or not r['right'] for r in rest)
    peak=max(1000*math.dist([rest[0][k+d]for d in 'xyz'],[row[k+d]for d in 'xyz'])for row in rest for k in ['p','chest_'])
    def path(k):
        try:return 1000*sum(planted_distance(a,b,k) for a,b in pairwise(rest))
        except ValueError:return math.inf
    l,r=path('l'),path('r')
    def displacement(k):
        return 1000*math.dist([rest[0][k+d]for d in 'xz'],[rest[-1][k+d]for d in 'xz'])
    return (group,t.seed,t.ticks,stats['hash'],stats['trace'],*map(lambda n:round(n,6),(mm,peak,l,r,displacement('l'),displacement('r'))),lost,', '.join(status)or 'pass','pass' if max(l,r)<=50 and not lost else 'fail')

def run(arm):
    boards=check.stage(False)
    expected='2267f031300155db6836cb70da98bf08421b263716aed7b91c3680affdc82823'
    if arm=='equal':
        patch=HERE/'equal.patch'
        demand(hashlib.sha256(patch.read_bytes()).hexdigest()=='f96d5ecec6834c5e3e891fbf2e862665180f3c3b8d03c583832c6da9027add01','patch changed')
        subprocess.run(["patch","-s","-F","0","-p1","-i",patch],check=True)
        expected='c05b62771bd8f67db218ccf983ff08ab2fd0c16297575320a6401100c813133d'
    rule=Path('scenes/body/summit/sprint/rules/run.ts')
    demand(hashlib.sha256(rule.read_bytes()).hexdigest()==expected,'controller changed')
    trials=list(samplekeys())
    controls=''.join(f"{f} {i} {n+1920} {k.replace(chr(10),'|')}\n"for f,i,k,n in trials)
    assert controls==(HERE/'independent.txt').read_text()
    assert hashlib.sha256(controls.encode()).hexdigest()=='d87758d8421a65fdc9e430fb03e2f2953efacef16e294cb7c213e349ef358b7e'
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow("group seed ticks final trace grip_mm rest_drift_mm left_path_mm right_path_mm left_offset_mm right_offset_mm missing physics rest_grip".split())
    for group,n,record,stop in trials:
        t=stage(Path('validate'),group,n)
        assert t.release==stop and record==(t.path/'play.log').read_text()
        out.writerow(extended(replace(t,ticks=stop+1920),group,boards))
        sys.stdout.flush()

if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('arm',choices=('reference','equal'))
    arm=parser.parse_args().arm
    if not __debug__:parser.error('assertions required')
    if 'ENG_TSC' not in os.environ:
        os.environ['ENG_TSC']=str(next(ROOT.glob('node_modules/@typescript/*/lib/tsc')))
    os.environ['ENG_TSC']=str(Path(os.environ['ENG_TSC']).resolve())
    with tempfile.TemporaryDirectory() as tmp,chdir(tmp):
        os.environ['TMPDIR']=tmp
        run(arm)
