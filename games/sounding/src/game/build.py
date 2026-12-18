#!/usr/bin/env python3
"""Assemble The Last Sounding. Generated scene files stay editable in project/."""
import argparse, json, os, re, shutil, subprocess, sys, wave
from pathlib import Path
from tempfile import TemporaryDirectory

from systems import ACTIONS, ACTOR, AUDIO, HUD, STATE, manifest
import rigging

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'src'
HERE=SRC/'game'
SCRATCH=ROOT/'scratch'
DEMO=ROOT/'project'
sys.path.insert(0,str(SRC))


def command(*args,cwd=ROOT):
    print('+',' '.join(str(a) for a in args),flush=True)
    subprocess.run(args,cwd=cwd,check=True)

def rebuild(subsets):
    for name,prefix in [('castle','castle'),('audio','score'),('hud','folio')]:
        if name in subsets:
            command(sys.executable,'-B',SRC/prefix/'build.py',SCRATCH/name)
    if 'cast' in subsets:
        import cast
        cast.build(SCRATCH/'cast')

def literal(v):
    return json.dumps(v,separators=(',',':'),ensure_ascii=True)

def declarations(name,fields):
    body='\n'.join('  '+key+':number' for key in fields)
    return 'interface '+name+' {\n'+body+'\n}\nconst '+name.upper()+'_FIELDS:(keyof '+name+')[] = '+literal(list(fields))+'\n'

def specs(paths,units,geometry):
    # Store immutable geometry once. Coordinates come from the same world fragment
    # as the models they move, so an artist can reposition a gate in one place.
    declarations_text=declarations("Ledger",STATE)+declarations("Motion",ACTOR)
    bindings=re.findall(r'^(\d+)\.position\s+([^#\n]+)',geometry,re.M)
    origins={int(key):list(map(float,row.split())) for key,row in bindings}
    motions={n:v['parts'] for n,v in paths['gates'].items()} | paths['motion']
    for name,parts in motions.items():
        motions[name]=[p+origins[p[0]] for p in parts]
    action_rows=[dict(zip(('name','ticks','open','close','damage','posture','energy'),row)) for row in ACTIONS]
    # Format one entry per line so authored routes and numbers are diffable.
    def array(name,data,typed=''):
        return 'const '+name+typed+' = [\n'+',\n'.join('  '+literal(v) for v in data)+'\n]\n'
    rules=declarations_text+'\n'
    rules+='const Act = '+literal({v[0]:i for i,v in enumerate(ACTIONS)})+'\n'
    rules+=array('ACTIONS',action_rows)+array('ROSTER',units,':FighterInfo[]')
    # Resolve each actor's names once. Keep the same field order for reads,
    # writes and saves without allocating every name on every simulation step.
    rules+=array('MOTION_NAMES',[[f'f{i}_{key}' for key in ACTOR] for i in range(len(units))])
    rules+=array('FLOORS',paths['floors'])+array('WALLS',paths['walls'])
    rules+='const LANDMARKS = '+literal({k:dict(zip('xyz',v)) for k,v in paths['places'].items()})+'\n'
    rules+='const GATES = '+literal({k:v['wall'] for k,v in paths['gates'].items()})+'\n'
    rules+='const FEATURES = '+literal(paths['features'])+'\n'
    rules+='const PARTS:{[name:string]:number[][]} = '+literal(motions)+'\n'
    rules+='const SECTORS = '+literal(paths['names'])+'\n'
    return rules

def stub_audio(dest):
    lines=[]
    (dest/'sounds').mkdir(exist_ok=True)
    for name in AUDIO:
        path='sounds/'+name+'.wav'
        with wave.open(str(dest/path),'wb') as sound:
            sound.setparams((1,2,16000,0,'NONE',''))
            sound.writeframes(bytes(3200))
        lines.append('sound.'+name+' '+path)
    return '\n'.join(lines)

def placeholder(u):
    i=u['id']
    dye=['.57 .025 .04','.28 .14 .09','.23 .3 .35','.06 .25 .27','.15 .09 .18'][u['role']]
    return [f'{i}.body static',f'{i}.collision off',
            f'{i}.shape capsule {u["radius"]} {u["height"]-2*u["radius"]}',
            f'{i}.position {u["x"]} {u["y"]+u["height"]*.5} {u["z"]}',f'{i}.colour {dye}']

def write_game(dest,stand_ins):
    units=manifest()
    castle=SCRATCH/'castle'
    geometry=(castle/'castle.world').read_text()
    paths=json.loads((castle/'route.json').read_text())
    (dest/'rules').mkdir(exist_ok=True)
    (dest/'takes').mkdir(exist_ok=True)
    (dest/'models').mkdir(exist_ok=True)
    for name in ('castle','cast','hud'):
        if name not in stand_ins and (SCRATCH/name/'models').is_dir():
            shutil.copytree(SCRATCH/name/'models',dest/'models',dirs_exist_ok=True)
    if 'audio' in stand_ins:
        audio=stub_audio(dest)
    else:
        audio=(SCRATCH/'audio/audio.world').read_text()
        shutil.copytree(SCRATCH/'audio/sounds',dest/'sounds',dirs_exist_ok=True)
    if 'hud' in stand_ins:
        hud='\n'.join(f'value.ui_{key} 0' for key in HUD)
    else:
        hud=(SCRATCH/'hud/hud.world').read_text()
    if 'cast' not in stand_ins:
        import cast
        shutil.copy2(SCRATCH/'cast/rules/cast.ts',dest/'rules/cast.ts')
    else:
        shutil.copy2(ROOT/'tests/game/actors/standin.ts',dest/'rules/cast.ts')
    defs=specs(paths,units,geometry)
    lines=['# The Last Sounding · Saltwake', 'world.focus dof iris',
           '1.view 53','1.position 3.65 2.56 108.1','1.target -.95 5.48 99.3',
           '# Persistent game state']
    lines.extend('value.'+k+' '+str(v) for k,v in STATE.items())
    lines.extend(rigging.make(dest))
    for index,u in enumerate(units):
        lines.append('# '+u['kind']+' '+str(index))
        data=ACTOR | {k:u[k] for k in ('x','y','z','yaw')} | {'hp':u['maxhp']}
        lines.extend(f'value.f{index}_{k} {v}' for k,v in data.items())
        if 'cast' not in stand_ins:
            lines.extend(cast.figure(*(u[k] for k in ('id','kind','x','y','z','yaw'))))
        else:
            lines.extend(placeholder(u))
    lines.extend([geometry,audio,hud,'world.complete'])
    (dest/'scene.world').write_text('\n'.join(lines)+'\n')
    (dest/'game.levels').write_text('levels 1\nlevel saltwake scene.world\ncheckpoint saltwake save\nlevels.complete\n')
    (dest/'rules/course.ts').write_text('// Generated from systems.py and route.json.\n'+defs)
    shutil.copy2(castle/'saltwind.ts',dest/'rules/saltwind.ts')
    for src in (HERE/'rules').glob('*.ts'):
        shutil.copy2(src,dest/'rules'/src.name)
    for src in (HERE/'takes').glob('*.log'):
        shutil.copy2(src,dest/'takes'/src.name)
    for name in ('PLAY.md','play.keys','auteur.json'):
        shutil.copy2(HERE/name,dest/name)
    for name in ('game','AGENTS.md','GUIDE.md','CLAUDE.md','engine.d.ts','.gitignore'):
        shutil.copy2(DEMO/name,dest/name)

def fresh_tree(temp,dest):
    """Replace only files made by this builder. Keep local Auteur project history."""
    dest.mkdir(parents=True,exist_ok=True)
    for name in ('models/tide','models/cast','models/stone','models/hud','sounds','rules','takes'):
        src,dst=temp/name,dest/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.is_dir():
            shutil.rmtree(dst)
        if src.is_dir():
            shutil.move(src,dst)
    for p in temp.iterdir():
        if p.is_file(): os.replace(p,dest/p.name)

def stage(tag,out):
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]*',tag):
        raise SystemExit('Use a short release tag')
    target=ROOT/'exports'/tag
    if target.exists(): raise SystemExit(f'Use a fresh tag. {target} already exists.')
    command(os.environ['AUTEUR_ENGINE'],'build','scene.world','--levels','game.levels',
            '--rules','rules','--keys','play.keys','--render','pbr','--size','1280x720',
            '--target','native','--out',target,cwd=out)
    shutil.copy2(out/'PLAY.md',target/'linux/PLAY.md')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild',nargs='+',choices=['all','castle','cast','audio','hud'],default=[],
                        help='regenerate the selected production assets first')
    parser.add_argument('--draft',action='store_true',help='assemble in scratch/game/logic with simple silent stand-ins')
    parser.add_argument('--include',nargs='+',choices=['cast','audio','hud'],default=[],
                        help='use the specified real production assets in a draft')
    parser.add_argument('--check',action='store_true',help='check first editable case in native engine')
    parser.add_argument('--tag',help='build a new offline Linux release in exports/TAG')
    args=parser.parse_args()
    if args.tag and args.draft: parser.error('Publish from a full build')
    if args.rebuild:
        opts=args.rebuild if 'all' not in args.rebuild else ['castle','cast','audio','hud']
        rebuild(opts)
    out=SCRATCH/'game/logic' if args.draft else DEMO
    stand_ins={'cast','audio','hud'}-set(args.include) if args.draft else set()
    (SCRATCH/'game').mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=SCRATCH/'game') as tmp:
        write_game(Path(tmp),stand_ins)
        fresh_tree(Path(tmp),out)
    print('Assembled',out,'temporary assets',sorted(stand_ins))
    if args.check: command('./game','check',cwd=out)
    if args.tag: stage(args.tag,out)

if __name__=='__main__': main()
