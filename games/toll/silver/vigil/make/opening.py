"""Bake only the initial transforms from an idle tick of the actual rig.
The scene's input clock, gameplay values, health and saved state stay untouched.
Run after changing articulation, before using make/build.py again.
"""
from pathlib import Path
import tempfile, json, os, subprocess

def record():
    eng=os.environ.get('AUTEUR_ENGINE','eng')
    with tempfile.TemporaryDirectory() as tmp:
        text=subprocess.check_output([eng,'run','scene.world','--levels','game.levels','--rules','rules',
             '--ticks','1','--hashes',tmp+'/picture.hash','--requests','1'],text=True)
    data={}
    for line in text.splitlines():
        terms=line.split()
        if len(terms)<4 or terms[0]!='request' or terms[1] not in ('look','place','turn'): continue
        _,verb,id,*coords=terms
        if id!='1' and int(id)>=500: continue
        values=[float(q) for q in coords]
        if verb=='look':
            data[id+'.position']=values[:3]; data[id+'.target']=values[3:6]
        else:
            data[id+('.position' if verb=='place' else '.rotation')]=values
    assert len(data)>80
    Path('make/first.json').write_text(json.dumps(data,indent=1)+'\n')

def apply(s):
    file=Path('make/first.json')
    if not file.exists():return
    values=json.loads(file.read_text())
    lines=[]
    for line in s.lines:
        key=line.partition(' ')[0]
        if key in values: line=key+' '+' '.join(str(v) for v in values.pop(key))
        lines.append(line)
    for k,v in values.items():
        assert k.endswith('.rotation')
        lines.append(k+' '+' '.join(str(q) for q in v))
    s.lines=lines

if __name__=='__main__':record()
