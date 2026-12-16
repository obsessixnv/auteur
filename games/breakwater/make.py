"""Generate Breakwater from the empty Auteur project."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

if __package__:
    from .stress import PHYSICS
else:
    from stress import PHYSICS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/'scenes'),str(HERE.parent/'rift')]
RIG = dict(height=10.4,length=7.8,start=-7.2,guard_z=-3.3,limit=1800,guard=9.7,rows=7,width=4,depth=2,
           goal=14,gravity=9.81)
METRICS = ['elapsed','cleared','danger','speed','hits','stretch','end','load','peak','impact','snags','altitude','drift']


def build(path):
    subprocess.run([ROOT/'auteur','new',path,'--template','empty'],check=True)
    (path/'play.keys').write_text("""enter start
c angle
space brake
a left
d right
w back
s front
r retry
left left
right right
up back
down front
pad_left left
pad_right right
pad_up back
pad_down front
pad_south start
pad_east brake
pad_north retry
""")
    (path/'game.levels').write_text('levels 1\nlevel scene scene.world\nexit scene reset scene\nlevels.complete\n')
    c=RIG
    lines=[f"world.gravity 0 -{c['gravity']} 0",'world.substeps 18','world.joint_inertia axial','90.view 40','90.position 0 5.95 20','90.target 0 4.95 0']
    for k in METRICS+['reset','side','vx','vz','grit','rumble','settle','shake','last']:
        lines.append('value.'+k+' 0')
    def body(i,shape,x,y,z,model,mass=None):
        lines.extend([f'{i}.body '+('dynamic' if mass else 'static'),f'{i}.shape {shape}',
                      f'{i}.position {x:.6f} {y:.6f} {z:.6f}'])
        if mass:
            lines.append(f'{i}.mass {mass}')
        if model:
            lines.append(f'{i}.model models/{model}.gltf')
    body(1,'box 35 .6 16',0,-.3,0,'deck')
    body(2,'ball .12',c['start'],c['height'],0,'trolley',72000)
    body(3,'ball 1.04',c['start'],c['height']-c['length'],0,'iron',3600)
    body(4,'box 1.13 3.6 1.65',c['guard'],1.801,c['guard_z'],'relay',1820)
    # Three collision capsules connect the carriage to the ball eye.
    span=(c['length']-1.05)/3
    for j in range(3):
        body(40+j,f'capsule .145 {span-.59:.2f}',c['start'],c['height']-span*(j+.5),0,'cable',270)
    for j,(a,b) in enumerate([(2,40),(40,41),(41,42),(42,3)]):
        k=50+j
        lines.extend([f'{k}.joint distance {a} {b}',f'{k}.anchor1 0 {0 if j==0 else -span/2} 0',
                      f'{k}.anchor2 0 {1.05 if j==3 else span/2} 0',f'{k}.limits 0 .002'])
    i=100
    for level in range(c['rows']):
        for row in range(c['depth']):
            for col in range(c['width']):
                x=1.15+(col-1.5)*1.375+.25*(level%2)
                z=(row-.5)*1.085
                body(i,'box 1.36 1.04 1.07',x,.521+level*1.042,z,'block'+str(3 if level in (3,6) else (level+col+row)%3),330)
                i+=1
    import yard
    yard.make(path,lines,body,c)
    import sound
    sound.build(path,lines)
    (path/'scene.world').write_text('\n'.join(lines)+'\nworld.complete\n')
    (path/'rules/main.ts').write_text('function rig(){return '+json.dumps(c)+'}\n'+(HERE/'crane.ts').read_text())
    manifest=json.loads((path/'auteur.json').read_text())
    manifest['title']='Breakwater'
    (path/'takes/smoke.log').unlink()
    manifest['cases']={}
    for take in sorted(HERE.glob('*.log')):
        ticks,result=take.read_text().splitlines()[0].split()[1:]
        shutil.copy(take,path/'takes')
        manifest['cases'][take.stem]=dict(inputs='takes/'+take.name,ticks=int(ticks),expect=result,measure=METRICS,physics=PHYSICS)
    manifest['cases']['reset']['require']=['exit scene reset scene']
    if (HERE/'PLAY.md').exists():
        shutil.copy(HERE/'PLAY.md',path)
    (path/'auteur.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    build(Path(sys.argv[1]).absolute())
