from pathlib import Path
import math,sys,os,csv,itertools,subprocess
root=Path.cwd()
if not __debug__:
    raise RuntimeError("Enable assertions")
here=Path(sys.argv[1]).resolve()
here.relative_to(Path('target').resolve())
logs=root/'docs/milestones/night-5'
sys.path.insert(0,str(logs/'regatta'))
import inspect_fleet as check
course=here/'course'
timeline=course/'cuts.timeline'
timeline.write_text('timeline 1\n'+''.join(f'cut {i} {31001+i}\n' for i in range(20))+'timeline.complete\n')
for name in ['fleet','sky','full']:
    subprocess.run([here/'eng','film',course/(name+'.world'),'--timeline',timeline,'--ticks','19','--size','1920x1080','--render','judge','--out',here/name,'--hashes',here/(name+'.hashes-cuts')],check=True)
assert (here/'fleet.hashes-cuts').read_bytes()==(here/'full.hashes-cuts').read_bytes()
scene={line.split()[0]:list(map(float,line.split()[1:])) for line in (course/'fleet.world').read_text().splitlines() if line.strip() and line.split()[0].endswith(('.position','.velocity','.view'))}
for t in range(20):
    eye=scene[f'{31001+t}.position']
    f=540/math.tan(math.radians(scene[f'{31001+t}.view'][0]/2))
    sky,fleet,full=[check.read(here/name,t) for name in ['sky','fleet','full']]
    mae,count=check.absolute_error(fleet,full)
    counts=[]
    for b in range(1,157):
        x,y,z=[p+v*t/60-w for p,v,w in zip(scene[f'{b}.position'],scene[f'{b}.velocity'],eye)]
        y+=.56
        norm=math.hypot(4,45)
        u=round(960+f*x*norm/(-45*z-4*y))
        v=round(540-f*(45*y-4*z)/(-45*z-4*y))
        assert 4<=u<1916 and 4<=v<1076
        counts.append(sum(check.visible(fleet,sky,i,j) for i in range(u-4,u+5) for j in range(v-4,v+5)))
    print('cut',t,len(counts),min(counts),max(mae),count,flush=True)
    assert min(counts)>=41 and all(0<a<3 for a in mae)
