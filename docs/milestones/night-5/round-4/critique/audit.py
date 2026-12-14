from pathlib import Path
import math,sys,os,csv,itertools,subprocess,shutil,json
from statistics import mean
from hashlib import sha256
root=Path.cwd()
if not __debug__:
    raise RuntimeError("Enable assertions")
here=Path(sys.argv[1]).resolve()
here.relative_to(Path('target').resolve())
logs=root/'docs/milestones/night-5'
table=lambda file:list(csv.DictReader(file.open(),delimiter='\t'))
groups={}
for row in table(logs/'round-4/sprint/measurements.tsv'):
    groups.setdefault(row['version'],[]).append(row)
for v,rows in groups.items():
    count=lambda r:float(r['max_mm'])>50
    fail=lambda r:r['result'].startswith('FAIL')
    assert len(rows)==len(set(r['case'] for r in rows))==161
    print(v,len(set(r['case'] for r in rows)), sum(fail(r) for r in rows),sum(count(r) for r in rows),sum(not fail(r) and not count(r) for r in rows))
    assert {r['case'] for r in rows}=={r['case'] for r in groups['origin']}
    assert len(set(r['trace'] for r in rows))==len(rows)
marks=[float(r['total']) for r in table(logs/'depot/frames.tsv')]
assert len(marks)==1800
score=.8*mean(marks)+.2*mean(sorted(marks)[:90])
print('depot',score,score*.7+24,'min frame',min(marks),'min shot',min(mean(marks[i:i+60]) for i in range(0,len(marks),60)))
tests=table(logs/'depot/coverage.tsv')
print('count empty higher',sum(float(r['empty_score'])>float(r['mean_test_score']) for r in tests),'views',sum(int(r['views']) for r in tests),'min percent',min(float(r['min_changed_percent']) for r in tests))
states=(here/'fleet.hashes').read_text().splitlines()[1:]
modes={}
for name in ['run-1','run-2','run-3','lit-1','lit-2','lit-3','run-full','course']:
    file= (logs/'regatta'/f'{name}.txt') if name!='course' else here/'course.txt'
    rows=[line.split() for line in file.read_text().splitlines() if line.startswith('frame ')]
    assert len(rows)==len(set(r[3] for r in rows))==600
    assert [' '.join(r[1:3]) for r in rows]==states
    pictures=[r[3:6] for r in rows]
    if name[-1] in '123':
        mode=name[:-2]
        assert modes.setdefault(mode,pictures)==pictures
    timers=sorted(float(r[-1]) for r in rows)
    print(name,'mean p95 max',round(mean(timers),5),timers[569],timers[-1],sum(t>1000/60 for t in timers),'late, min tris',min(int(r[4]) for r in rows))
assert sum(a[0]!=b[0] for a,b in zip(modes['run'],pictures))==600
print('different pictures on fresh course',sum(a[0]!=b[0] for a,b in zip(modes['run'],pictures)))
