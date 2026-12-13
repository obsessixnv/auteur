from pathlib import Path
import subprocess
root=Path('game')
events=[line.split() for line in (root/'win.log').read_text().splitlines() if not line.startswith('#')]
keymap={ln.split()[1] for ln in (root/'play.keys').read_text().splitlines()}
for route in ['win','lose']:
    assert all(ln.split()[2][1:] in keymap for ln in (root/(route+'.log')).read_text().splitlines() if not ln.startswith('#'))
def run(name,lines,args,required):
    fn=root/(name+'.log')
    fn.write_text(''.join(f'{t} {seat} {key}\n' for t,seat,key in lines))
    proc=subprocess.run(['python3','-B','check.py',name,*args],text=True,stdout=subprocess.PIPE,check=True)
    for line in proc.stdout.splitlines():
        if line.startswith(('ok tick','outcome','Server exit','value served','value sent','value waste','value mixed','value wrong','value misses','value seconds','value clock')):print(name,line,flush=True)
    for phrase in [*required,'Server exit 0']: assert phrase in proc.stdout,phrase
    fn.unlink()
for seat in ['1','2']:
    run('seat'+seat,[e for e in events if e[1]==seat],['1800'],['outcome lost 0'])
shared=[(t,1,key) for t,seat,key in events]+[(1100,1,'+restart'),(1104,1,'-restart')]
# Different order and different send pace after the restart
for i,(food,pot) in enumerate([('onion','blush'),('leek','garden'),('tomato','blush'),('leek','sunset'),('onion','garden'),('tomato','sunset')]):
    t=1170+104*i
    shared.extend([(t,1,'+'+food),(t+50,1,'-'+food),(t+60,1,'+send'),(t+64,1,'-send'),(t+238,1,'+'+pot),(t+243,1,'-'+pot)])
run('shared',sorted(shared,key=lambda row:int(row[0])),['1091','status','1101','status','1947'],['outcome won 3','outcome playing 0','ok tick 1947'])
