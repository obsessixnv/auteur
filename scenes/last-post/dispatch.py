"""Assemble Last Post from the C5 deck and the original physical carrier."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SCENES = HERE.parent
YARD = SCENES/'look/yard'
START, TRAVEL = -1.6, 4.8


def cast(start):
    sys.path.insert(0,str(SCENES/'body'))
    from porter.build import fit
    source = (SCENES/'body/tandem.world').read_text().splitlines()
    rows = [r for r in source if r.startswith('value.') and not r.startswith('value.steps ')]
    for actor, dye in enumerate(('1 .80 .14','1 .21 .16')):
        base=100*actor
        local=[]
        for row in source:
            ident, sep, rest=row.partition('.')
            if not ident.isdigit():
                continue
            part=int(ident)-base
            if part < 10 or part > 64:
                continue
            key, *data=rest.split()
            if key in ('joint','skin'):
                data[1:]=[str(int(n)-base) for n in data[1:]]
            if part==10 and key=='colour':
                data=dye.split()
            local.append(f"{part}.{key} {' '.join(data)}")
        fitted=fit('\n'.join(local),'cast/mara.gltf',(-.495 if actor==0 else .495,.985,start))
        for row in fitted.splitlines():
            part,field=row.split('.',1)
            key,*data=field.split()
            if key in ('joint','skin'):
                data[1:]=[str(int(n)+base) for n in data[1:]]
            rows.append(f"{base+int(part)}.{key} {' '.join(data)}")
    rows.append(f'value.departure {start}')
    for name in ('lift_at','lower_at','landed','loaded','supported','walked','steps','call'):
        rows.append(f'value.{name} 0')
    rows.extend(f'value.print{i} 0' for i in range(11))
    return rows


def scenery(out, deck):
    if deck is None:
        subprocess.run([sys.executable,'-B',YARD/'build.py','--out',out,'--style','stylised'],check=True)
    else:
        out.mkdir(parents=True)
        for sub in ('alps','cast','goods','models'):
            shutil.copytree(deck/sub,out/sub)
        shutil.copyfile(deck/'yard.world',out/'yard.world')
    ground=[]
    for row in (out/'yard.world').read_text().splitlines():
        ident=row.partition('.')[0]
        if (row.startswith('world.') and row!='world.complete') or (ident.isdigit()
           and (int(ident)==1 or 400<=int(ident)<9000)):
            ground.append(row)
    sounds=out/'audio'
    sounds.mkdir()
    for name in ('bell','finish','miss','stamp','valley','waltz','d','fs','a'):
        source=SCENES/('story/switchback/sounds' if name in ('bell','finish','miss','stamp') else 'echo/wav')
        shutil.copyfile(source/(name+'.wav'),sounds/(name+'.wav'))
        ground.append(f'sound.{name} audio/{name}.wav')
    shutil.copyfile(HERE/'play.keys',out/'play.keys')
    return ground


def header(stage,order=0,posted=0):
    return [f'value.stage {stage}',f'value.order {order}',f'value.posted {posted}',
            'value.arrived 0','value.delivered 0','90.view 52',
            '90.position -1 3.8 1.8','90.target -1.3 .8 -3.8']


def write(out, name, rows):
    (out/name).write_text('\n'.join(rows+['world.complete','']))
    print(name,sum('.body ' in row for row in rows),'bodies')


def bell_tower(out):
    tower=SCENES/'echo'
    shutil.copytree(tower/'models',out/'tower')
    for f in (tower/'wav').glob('*.wav'):
        shutil.copyfile(f,out/'audio'/f.name)
    rows=[line.replace(' models/',' tower/').replace(' wav/',' audio/')
          for line in (tower/'game.world').read_text().splitlines() if line!='world.complete']
    rows.extend(['value.stage 3','value.order 0','value.posted 0','value.played 0',
                 'value.errors 0','value.west_call 0','value.east_call 0','value.last_bar 0',
                 'sound.finish audio/finish.wav'])
    return rows


def assemble(out,deck):
    import props
    import walk
    ground=scenery(out,deck)
    rack=props.build(out,START,TRAVEL)+props.receiver(START,TRAVEL)
    walk_view=header(1)[:-2]+['90.position -.27 2.57 -7.203','90.target -1.24 .93 -4.3']
    write(out,'yard.world',ground+rack+walk.build(out,START)+walk_view)
    freight=header(2,1)[:-2]+['90.position 2.266451 1.69 2.257987','90.target 0 1.02 -.878']
    write(out,'freight.world',ground+rack+cast(START)+freight)
    write(out,'tower.world',bell_tower(out))
    shutil.copyfile(HERE/'post.levels',out/'post.levels')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--yard',type=Path)
    opt=parser.parse_args()
    if not opt.out.resolve().is_relative_to(Path('target').resolve()) or opt.out.exists():
        parser.error('choose a new destination beneath target')
    assemble(opt.out,opt.yard)
