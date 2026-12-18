#!/usr/bin/env python3
"""Refresh the canonical takes only after verifying a full authored route set."""
from pathlib import Path
import argparse, json, shutil

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('prefix',help='Path prior to -seal.log, -open.log, -rematch.log and -defeat.log')
options=parser.parse_args()
root=Path(__file__).resolve().parents[2]
game=root/'src/game'
recordings={}
paths={}
for name,score in [('open',2),('seal',1),('defeat',0),('rematch',1)]:
    path=Path(f'{options.prefix}-{name}.log')
    data=json.loads(path.with_suffix('.json').read_text())
    assert path.is_file() and not data['failed'] and data['route']==name
    assert 60<=data['ticks']<=36000
    if score:
        assert data['outcome']==dict(result='won',score=score)
        for k in ('hauls','crossings','interrupts','escapes','relic','shortcut','heals','breaks'):
            assert data[k]>0, (name,k)
        assert data['bells']==3 and data['phase']==3
    if name in ('rematch','defeat'):
        assert data['deaths'] and data['returns']
    if name=='seal': assert data['passages']>=2
    if name=='rematch': assert data['attempts']>=2
    inputs='takes/'+name+'.log'
    recordings[name]=dict(inputs=inputs,ticks=data['ticks'],expect='won' if score else 'unfinished',
                          require=['checkpoint save']+(['won tick'] if score else []))
    paths[game/inputs]=path
for name,ticks in [('helm',930),('rail',420),('wake',420),('smoke',60)]:
    recordings[name]=dict(inputs='takes/'+name+'.log',ticks=ticks,expect='unfinished')
for dest,src in paths.items(): shutil.copy2(src,dest)
manifest=dict(format=1,title='The Last Sounding',extensions={},cases=recordings)
(game/'auteur.json').write_text(json.dumps(manifest,indent=2)+'\n')
