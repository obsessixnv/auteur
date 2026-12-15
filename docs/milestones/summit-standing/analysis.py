"""Report every result and preserve both the movement and standing judgements."""
import csv
from pathlib import Path
from statistics import median

def read(name):
    with (Path(__file__).parent / (name+'.tsv')).open()as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    assert len(rows)==12
    return rows

def longest(row):
    return max(float(row[foot+'_path_mm'])for foot in ('left','right'))

def passed(row):
    return row['physics']==row['rest_grip']=='pass'

def main():
    before,after=map(read,('reference','equal'))
    print('seed family early_slip_mm body_before_mm body_after_mm sole_before_mm sole_after_mm movement_before/after rest_before/after')
    for a,b in zip(before,after,strict=True):
        assert (a['seed'],a['ticks'],a['group'])==(b['seed'],b['ticks'],b['group'])
        start=a['grip_mm']if a['grip_mm']==b['grip_mm']else a['grip_mm']+'/'+b['grip_mm']
        print(a['seed'],a['group'],start,a['rest_drift_mm'],b['rest_drift_mm'],longest(a),longest(b),
              a['physics']+'/'+b['physics'],a['rest_grip']+'/'+b['rest_grip'])
    print('verified states',sum(int(r['ticks'])+1 for r in before+after))
    for label,rows in [('reference',before),('equal',after)]:
        print(label,'movement',sum(r['physics']=='pass'for r in rows),
              'stationary grip',sum(r['rest_grip']=='pass' for r in rows),
              'both',sum(map(passed,rows)), 'median sole mm',round(median(map(longest,rows)),3))
    print('gains',*[b['seed']for a,b in zip(before,after)if passed(b) and not passed(a)])
    print('losses',*[b['seed']for a,b in zip(before,after)if passed(a) and not passed(b)])
    return int(not all(map(passed,after)))

if __name__=='__main__':
    raise SystemExit(main())
