from pathlib import Path
import math,sys,os,csv,itertools,subprocess,shutil,json
from hashlib import sha256
root=Path.cwd()
if not __debug__:
    raise RuntimeError("Enable assertions")
here=Path(sys.argv[1]).resolve()
here.relative_to(Path('target').resolve())
logs=root/'docs/milestones/night-5'
sys.path.insert(0,str(logs/'round-4/portable'))
import pair
files,digest,outcomes=pair.read(logs/'round-4/portable/receipt.txt','linux')
for file in [logs/'round-4/portable/recheck.txt',logs/'portable/ci-windows.txt']:
    rows=[line.split(' ',1)[1] for line in file.read_text().splitlines() if 'hashes matched through' in line]
    assert len(rows)==len(set(rows))==22 and rows==outcomes
    print(file.name,'matched 22 terminal rows')
    try:
        pair.read(file,'windows')
    except AssertionError as e:
        print('incomplete witness rejected',e)
    else: raise RuntimeError('accepted incomplete witness')
os.chdir(here)
folder=here/'portable'
folder.mkdir(exist_ok=True)
pair.portable.WORLD=root/pair.portable.WORLD
pair.portable.RULES=root/pair.portable.RULES
pair.portable.GAME=root/pair.portable.GAME
h=sha256()
for i,(label,input) in enumerate(pair.portable.cases()):
    _,rows,status=pair.portable.reference(here/'eng',folder,label,input)
    h.update((label+'\n'+'\n'.join(rows)+'\n').encode('ascii'))
    assert f"{label} {status} {len(rows)} hashes matched through {rows[-1].split()[1]}"==outcomes[i]
    print(i,label,status,rows[-1],flush=True)
assert h.hexdigest()==digest
print('matched',digest)
