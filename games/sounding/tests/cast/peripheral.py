"""Inspect the Keeper’s porcelain, eyelids and gold inlay in isolation."""
import argparse
from cast.effigy import bake, porcelain
from cast.geometry import Mesh
from pathlib import Path
from castle.sky import LIGHTING, prepare
import subprocess as sp
import os
parser=argparse.ArgumentParser()
parser.add_argument('label')
args=parser.parse_args()

target=Path('scratch/cast/porcelain')
target.mkdir(exist_ok=True,parents=True)
bake(target)
m=Mesh('face')
porcelain(m)
print(m.export(target,'mask'))
prepare(target)
lines=list(LIGHTING)
lines+=['1.view 33','1.position 0 .04 -.563','1.target 0 .04 0','2.body static','2.model face.gltf',
         '2.position 0 0 0','2.collision off','2.shape ball .07','value.cast_1000_wrath .093','2.emission 1.48 5.27 6.181 mask','2.fade cast_1000_wrath','world.complete']
(target/'show.world').write_text('\n'.join(lines)+'\n')
(target/'rules').mkdir(exist_ok=True)
(target/'rules'/'show.ts').write_text('''rule('test',w=>{
 const a=-(w.tick+1)*.177;
 w.body(2)!.turn(0,Math.sin(a),0,Math.cos(a))
})
''')
sp.run([os.environ['AUTEUR_ENGINE'],'film',str(target/'show.world'),'--rules',str(target/'rules'),'--ticks','5','--render','pbr',
        '--size','880x960','--out','capture/cast/'+args.label],check=True)
