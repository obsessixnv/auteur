from pathlib import Path
import math,sys,os,csv,itertools,subprocess,shutil,json
from hashlib import sha256
root=Path.cwd()
if not __debug__:
    raise RuntimeError("Enable assertions")
here=Path(sys.argv[1]).resolve()
here.relative_to(Path('target').resolve())
sys.path.insert(0,str(root/'scenes/look/regatta'))
import build
folder=here/'course'
shutil.copytree(here/'regatta',folder)
build.SEED=68559
poses,keys=build.route()
for f in ['full.world','fleet.world','sky.world']:
    path=folder/f
    path.write_text(path.read_text().split('31001.view')[0]+'\n'.join(poses+['world.complete','']))
(folder/'tour.timeline').write_text('\n'.join(keys)+'\n')
