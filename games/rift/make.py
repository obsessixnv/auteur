"""Generate a fresh editable Auteur project and its recorded flights."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from random import Random

import displays
import districts
import foundry
import score
import ship
import terrain

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/"scenes"))
from look.stylised import build as art

SCALE = .33
DISTANCE = 1080
PICKUP = 656
DEADLINE = 75*60
INITIAL = dict(x=0,y=4.5,vx=0,vy=0,speed=0,range=0,elapsed=0,after=0,boost=0,heat=0,
               locked=0,hull=3,broken=0,stun=0,crew=0,end=0)
COURSE = [
    (72,0,0,0),(129,0,3.2,1),(182,-5,0,0),(182,5,0,0),
    (234,0,4.85,1),(234,0,7,1),(272,0,0,1),(272,0,2.1,1),(320,0,0,0),(320,5,0,0),
    (388,-5,0,0),(388,0,0,0),(442,0,3.9,1),(498,0,0,0),
    (551,0,2.4,1),(595,0,0,0),
    (PICKUP,-4.7,3,2),(PICKUP,4.7,6.4,2),
    (709,0,3.6,1),(750,0,0,0),(795,0,4.7,1),(795,0,6.85,1),(840,0,0,1),(840,0,2.1,1),
    (886,-5,0,0),(886,5,0,0),(933,0,0,0),(933,-5,0,0),
    (990,0,4.3,1),(990,0,6.45,1),(1032,0,0,0)
]


def dynamics():
    constants = dict(unit=SCALE,initial=INITIAL,course=COURSE,pickup=PICKUP,
                     deadline=DEADLINE,distance=DISTANCE,
                     nozzle=ship.ENGINE_X,jetDepth=ship.EXHAUST_Z)
    return ''.join(f'function {k}() {{ return {json.dumps(v)} }}\n' for k,v in constants.items()) + (HERE/'flight.ts').read_text()


class Scaled(art.Mesh):
    def face(self,points,*args,**kwargs):
        super().face([art.mul(p,SCALE) for p in points],*args,**kwargs)


def generate(root):
    subprocess.run([ROOT/'auteur','new',root,'--template','empty'],check=True)
    (root/'play.keys').write_text("""w up
s down
a left
d right
up up
down down
left left
right right
enter launch
space boost
x brake
r retry
pad_up up
pad_down down
pad_left left
pad_right right
pad_south launch
pad_east boost
pad_west brake
pad_north retry
""")
    (root/'game.levels').write_text('levels 1\nlevel scene scene.world\nexit scene reset scene\nlevels.complete\n')
    lines = ['world.gravity 0 0 0','90.view 54','90.position 0 1.98 1.65','90.target 0 1.88 .65']
    lines.extend(['world.reflections on','world.skylight .43','world.particles soft',
                  'world.sun .2 .29 -1 1 .56 .26 5550',
                  'world.ambient .61 .82 1 270','world.fog .68 .36 .235 .029'])
    for k,v in dict(INITIAL,reset=0,fractures=0,strike=0,strike_x=0,strike_y=0).items():
        lines.append(f'value.{k} {v}')
    score.build(root/'sounds')
    for wav in sorted((root/'sounds').glob('*.wav')):
        lines.append(f'sound.{wav.stem} sounds/{wav.name}')
    art.MODELS = root/'models'
    art.MODELS.mkdir()
    art.SEED = 139
    art.Mesh = Scaled
    art.inks.clear()
    for texture in (HERE/'art').glob('*.png'):
        shutil.copy(texture,art.MODELS)
    assert ship.build(art)==['kestrel']
    foundry.build(art)
    terrain.build(art)
    terrain.airlock(art)
    districts.build(art)
    art.palette()
    def place(i,model,x,y,d):
        lines.extend([f'{i}.body static',f'{i}.shape ball .02',
                      f'{i}.position {x*SCALE:.6f} {y*SCALE:.6f} {-d*SCALE:.6f}',
                      f'{i}.model models/{model}.gltf'])
        if 500<=i<700 or model=='front':
            lines.append(f'{i}.unlit on')
        if model=='inlet':
            lines.append(f'{i}.flow 0 -.034')
        if model in ('pier','stack','gallery','truss','bulkhead','bay','column','panel','rib','cooler','vent'):
            lines.append(f'{i}.emission 5.2 2.4 1.2 mask')
        if model=='kestrel':
            lines.append(f'{i}.emission 1 2.5 3 mask')
        if model in ('idle','burn'):
            power=540 if model=='burn' else 145
            lines.extend([f'{i}.emission .24 1.65 4.7',f'{i}.light .16 .62 1 {power} 1.8'])
        if model=='cinder':
            lines.append(f'{i}.emission 12 4 1')
        if model=='collar':
            lines.extend([f'{i}.emission .04 .95 1.6',f'{i}.light .12 .93 1 3600 3'])
        if model=='gallery':
            lines.append(f'{i}.light 1 .42 .16 13800 4')
        if model=='vent':
            lines.append(f'{i}.light 1 .19 .025 16200 3.8')
    displays.build(art,place)
    districts.populate(place)
    place(1,'kestrel',0,INITIAL['y'],0)
    place(2,'front',0,19,98)
    for i in range(4):
        place(3+i,'idle' if i<2 else 'burn',0,-15,0)
    for i,(d,x,y,kind) in enumerate(COURSE):
        place(100+i,['pier','truss','collar'][kind],x,y,d)
    rng = Random(87)
    for i,d in enumerate(range(-30,DISTANCE+130,48)):
        base = 200+10*i
        low=1 if i<7 or 10<=i<=14 else 2
        for j,name in enumerate(['inlet','west'+str(low if i%3 else 0),
                                 'east'+str(low if i%3!=1 else 0)]):
            place(base+j,name,0,0,d)
        for j,side in enumerate([-1,1]):
            x,y,z=side*rng.uniform(11.9,14),rng.uniform(-9,0),d+rng.uniform(7,33)
            if i<2 or i%4!=j:
                place(base+3+j,'stack',x,y,z)
            if i%4==0 or i%3==j:
                place(base+5+j,'pier',side*10,-rng.uniform(0,6),d+37)
        if i%3==0 and not 260<d<430:
            place(base+7,'truss',0,10.6,d+46)
    place(820,'bulkhead',0,0,DISTANCE-12)
    place(821,'seal',0,12,DISTANCE-10)
    for i in range(9):
        place(700+i,'gallery',0,0,290+16*i)
    for i,d in enumerate([36,96,164,477,489,620,672,733,902,1014]):
        place(720+i,'lines',0,0,d)
    for i in range(52):
        place(750+i,'cinder',0,-12,0)
    for i,part in enumerate(['bay']*5+['column']*5+['panel']*7):
        place(850+i,part,0,-12,0)
    (root/'scene.world').write_text('\n'.join(lines)+'\nworld.complete\n')
    (root/'rules/main.ts').write_text(dynamics()+(HERE/'main.ts').read_text()+(HERE/'collapse.ts').read_text())
    manifest=json.loads((root/'auteur.json').read_text())
    manifest['title']='Rift Courier'
    (root/'takes/smoke.log').unlink()
    manifest['cases']={}
    for path in sorted(HERE.glob('*.log'),key=lambda p:(p.stem!='pumps',p.stem)):
        ticks,result=path.read_text().splitlines()[0].split()[1:]
        shutil.copy(path,root/'takes')
        manifest['cases'][path.stem]=dict(inputs='takes/'+path.name,ticks=int(ticks),expect=result,
            measure=['elapsed','crew','hull','end','heat','range','fractures'])
    manifest['cases']['retry']['require']=['exit scene reset scene']
    manifest['cases']['held']['require']=['exit scene reset scene']
    if (HERE/'PLAY.md').is_file():
        shutil.copy(HERE/'PLAY.md',root)
    (root/'auteur.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    generate(Path(sys.argv[1]).absolute())
