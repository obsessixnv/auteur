"""Verify standalone carrier programs against a two-level game and its source."""
from pathlib import Path
from random import Random
import subprocess as sp
import shutil
import sys
import os

root=Path(__file__).parent.resolve()
dest=Path(sys.argv[1]).resolve()
src=dest/'author'
(src/'rules').mkdir(parents=True)
engine=Path(os.environ.get('ENG','target/release/eng')).resolve()
old=Path(sys.argv[2]).resolve()
keys=(root/'split.keys').read_text()
(src/'play.keys').write_text(keys)
(src/'rules/duo.ts').write_text("""
rule("pair",w=>{
  if (w.outcome) return;
  const a=w.player(1), b=w.player(2);
  if (!a.held("grab") || !b.held("grab")) return;
  const n=w.value("work");
  if (w.value("floor")===1) {
    if (!a.held("forward") || !b.held("forward")) return;
    w.set("work", n+1);
    if(n===6) w.set("gate",1);
  } else if (a.held("left") && b.held("right")) {
    w.set("work", n+1);
    if(n===13) w.report("won",n+1);
  }
});
""")
for n in [1,2]:
    (src/f'room{n}.world').write_text(f"""1.body static
1.shape box 2 0.1 2
1.position 0 -0.05 0
2.view 45
2.position 0 2 4
2.target 0 0 0
value.floor {n}
value.work 0
value.gate 0
world.complete
""")
(src/'game.levels').write_text("""levels 1
level dock room1.world
level summit room2.world
carry work
exit dock gate summit
levels.complete
""")
def run(args,expect=None):
    out=sp.run(args,text=True,capture_output=True,timeout=60)
    if expect is not None:
        assert out.returncode==1 and expect in out.stderr,(args,out.stderr)
    else:
        assert out.returncode==0,(args,out.stdout,out.stderr)
    return out.stdout

direct=[src/'room1.world','--rules',src/'rules']
levels=['--levels',src/'game.levels']
build=[engine,'build',*direct,'--target','native']
for i,extra in enumerate([[],levels]):
    p=dest/f'bad-{i}'
    run([*build,*extra,'--out',p,'--linux',old], 'missing the numbered keys format marker')
    assert not p.exists()
    print('Old runner refused numbered play.keys, levels',bool(i))
(src/'explicit-one.keys').write_text('w forward 1\n')
run([*build,'--out',dest/'bad-1-explicit','--linux',old,'--keys',src/'explicit-one.keys'],'missing the numbered keys format marker')
(src/'old.keys').write_text('w forward\n')
run([*build,*levels,'--out',dest/'old-valid','--linux',old,'--keys',src/'old.keys'])
run([*build,*levels,'--out',dest/'new-valid'])
print('Prior runner accepted with ordinary keys and refused explicit player 1')
game=dest/'moved game'
(dest/'new-valid/linux').rename(game)
assert (game/'data/play.keys').read_text()==keys
tests=[]
for seed in range(54101,54121):
    r=Random(seed)
    timing=[r.randint(1,12),r.randint(1,12),r.randint(25,34),r.randint(25,34)]
    for missing in [0,1+seed%2]:
        path=dest/f'{seed}-{missing}'
        path.mkdir()
        t1,t2,u1,u2=timing
        rows=[(t1,1,'+grab +forward'),(t2,2,'+grab +forward'),(u1,1,'-forward +left'),(u2,2,'-forward +right')]
        lines=''.join(f'{t} {p} {action}\n' for t,p,action in sorted(rows) if p!=missing)
        log=path/'both.log';log.write_text(lines)
        result=run([engine,'run',*direct,*levels,'--inputs',log,'--ticks','50','--hashes',path/'original.hash','--trace',path/'original.tsv'])
        assert ('outcome won 14' in result)==(missing==0)
        tests.append((seed,missing,path))
(src).rename(dest/'unavailable')
total=0
for seed,missing,path in tests:
    status=run([game/'game','--verify','50','--inputs',path/'both.log','--hashes',path/'actual.hash','--trace',path/'actual.tsv'])
    assert ('outcome won 14' in status)==(missing==0)
    for ext in ['hash','tsv']:
        assert (path/f'actual.{ext}').read_bytes()==(path/f'original.{ext}').read_bytes()
    if not missing:
        print(seed,status.splitlines()[-1])
    total+=51
print(f'20/20 wins, 20/20 missing players failed to deliver, {total} source and standalone states and full traces identical')
path=tests[0][2]
run([game/'game','--audio','off','--pad','off','--for','50','--size','480x270','--inputs',path/'both.log','--record',path/'window.log','--trace',path/'window.tsv'])
assert (path/'window.tsv').read_bytes()==(path/'original.tsv').read_bytes()
run([game/'game','--verify','50','--inputs',path/'window.log','--hashes',path/'replay.hash'])
assert (path/'replay.hash').read_bytes()==(path/'original.hash').read_bytes()
assert (game/'progress.save').is_file()
print('Muted window, recorded controls, 51/51 traces and replay hashes, created progress.save')
