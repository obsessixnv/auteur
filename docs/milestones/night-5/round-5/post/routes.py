"""Run the approach, carry and dispatch on unassisted recorded controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import subprocess as sp
import sys

KIT=Path(__file__).resolve().parents[5]/'scenes/last-post'
sys.path.insert(0,str(KIT))
import players

ENG=Path(os.environ.get('ENG','target/release/eng')).resolve()


def read(path):
    with path.open() as f:
        yield from csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE)


def value(row, key):
    return float(dict(kv.split('=') for kv in row['values'].split())[key])


def run(opt,folder,seed):
    folder.mkdir()
    controls=players.complete(seed)
    (folder/'pair.log').write_text(controls)
    cmd=[ENG,'run',opt.stage/'yard.world','--levels',opt.stage/'post.levels',
         '--rules',KIT/'rules','--inputs',folder/'pair.log','--ticks','3130',
         '--trace',folder/'pair.tsv','--hashes',folder/'pair.hash','--progress',folder/'pair.save']
    out=sp.run(cmd,capture_output=True,text=True,timeout=240)
    (folder/'output.txt').write_text(out.stdout+out.stderr)
    events=[]
    for row in read(folder/'pair.tsv'):
        if row['event']:
            events.append(row)
        if row['level']=='freight':
            load=row
    print(seed,[(r['event'],r['tick']) for r in events],out.returncode,
          out.stdout.splitlines()[-3:] if out.returncode==0 else out.stderr[-280:],flush=True)
    if out.returncode or [r['level'] for r in events]!=['freight','tower','tower']:
        return False
    arrival,transfer,win=events
    assert win['event']=='won' and 'outcome won 160' in out.stdout
    assert value(arrival,'order')==1 and value(transfer,'posted')==1 and value(win,'played')==6
    assert value(load,'landed')>=44 and value(load,'steps')==20
    t=int(arrival['tick'])
    assert int(transfer['tick'])==players.signal_time(seed) and value(load,'supported')>480
    local=''.join(f'{int(n)-t} {event}\n' for n,event in (s.split(' ',1)
                 for s in controls.splitlines()) if t<=int(n)<int(transfer['tick']))
    (folder/'hands.log').write_text(local)
    assert 'event won\n' in (folder/'pair.save').read_text()
    assert len((folder/'pair.hash').read_text().splitlines())==3131
    return True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--jobs',type=int,default=3)
    parser.add_argument('--seeds',type=int,default=20)
    opt=parser.parse_args()
    opt.out.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=opt.jobs) as pool:
        results=list(pool.map(lambda i:run(opt,opt.out/f'{i:02}',i),range(opt.seeds)))
    print('full routes',sum(results),'/',len(results),'including',sum(results)*3131,'states')
    if not all(results):
        raise SystemExit(1)


if __name__=='__main__':
    main()
