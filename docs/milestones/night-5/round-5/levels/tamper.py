"""An attacker can recompute the checksum and read the hashes. Require an earned event."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys

from restart import ENG, GAME


def seal(body):
    h = 14695981039346656037
    for b in body.encode():
        h = (h ^ b) * 1099511628211 & (2**64-1)
    return f'{body}checksum {h:016x}\nprogress.complete\n'


def check(path, i, text, expect, game=GAME, extra=()):
    attempt=path/f'bad-{i}.save'
    hashes=path/f'bad-{i}.hash'
    assert not hashes.exists()
    attempt.write_text(text)
    args=[ENG,'run',game/'pines.world','--levels',game/'game.levels','--rules',game/'rules',
          '--progress',attempt,'--hashes',hashes,'--ticks','50',*extra]
    out=sp.run(args,text=True,capture_output=True,timeout=60)
    assert out.returncode!=0 and expect in out.stderr, (path,i,out.stderr)
    assert not hashes.exists() and attempt.read_text()==text


def attack(path):
    stamp=(path/'step2').read_text()
    h,controls=stamp.split('checksum ')[0].split('inputs\n')
    assert seal(h+'inputs\n'+controls)==stamp
    t=int(re.search(r'^tick (\d+)',h,re.M)[1])
    local=int(re.search(r'^local (\d+)',h,re.M)[1])
    before=(path/'full.hash').read_text().splitlines()[t-1].split()[1]
    # Give a perfectly correct replay to the very tick BEFORE the stamp.
    # Repair even the rolling proof if a sample fell exactly on the stamp.
    prev=h.replace(f'tick {t}',f'tick {t-1}').replace(f'local {local}',f'local {local-1}')
    prev=re.sub(r'^state \w+',f'state {before}',prev,flags=re.M)
    if t%60==0:
        prev=prev.rsplit(' ',1)[0]+'\n'
    early=''.join(row+'\n' for row in controls.splitlines() if int(row.split()[0]) < t-1)
    check(path,'early',seal(prev+'inputs\n'+early),'does not replay')
    check(path,'fake',seal(h.replace('event checkpoint stamped','event won')+'inputs\n'+controls),'does not replay')
    check(path,'wrong',seal(h.replace('level gorge','level summit')+'inputs\n'+controls),'does not replay')
    check(path,'proof',seal(re.sub('proof [0-9a-f]{16}','proof 0000000000000000',h)+'inputs\n'+controls),'replay differs at tick 60')
    check(path,'command',seal(h+'inputs\n'+controls.replace('+up','+down',1)),'replay differs')
    check(path,'cut',stamp[:t%len(stamp)],'incomplete')
    check(path,'empty','','incomplete')
    check(path,'tail',stamp+'\n','incomplete')
    check(path,'seek',stamp,'choose --progress',extra=('--from','1'))
    check(path,'alias',stamp,'overlaps',extra=('--trace',path/'bad-alias.save'))
    return stamp


def main():
    directory=Path(sys.argv[1])
    with ThreadPoolExecutor(max_workers=5) as pool:
        stamps=list(pool.map(attack,[directory/f'{i:02}' for i in range(20)]))
    print('20/20 refused a genuine replay ending one tick before a checkpoint')
    print('80/80 refused a re-sealed win, level swap, false witness or altered control')
    print('100/100 refused truncation, empty file, extra bytes, seek and alias')
    print('200/200 attempts preserved the supplied bytes and produced no hash file')
    other=directory/'revision'
    shutil.copytree(GAME,other)
    step=other/'summit.world'
    original=step.read_text()
    step.write_text('# Variation in a later level\n'+original)
    check(directory,'later',stamps[0],'different game',other)
    step.write_text(original)
    rule=other/'rules/post.ts'
    source=rule.read_text()
    assert 'mail * 100' in source
    rule.write_text(source.replace('mail * 100','mail * 200'))
    check(directory,'score',stamps[0],'different game',other)
    print('Changing a later world or a not-yet-reached scoring rule refused the old save')


if __name__=='__main__':
    main()
