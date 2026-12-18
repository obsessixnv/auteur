"""Check the artist's sheet against every rule selector and every cropped tile."""
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'src/folio'))
from game.systems import HUD
import build


def audit(out):
    copy=json.loads((ROOT/'src/game/text.json').read_text(encoding='utf-8'))
    assert set(HUD)==set(build.VALUES)
    cards=build.build(out,copy)
    assert len({c.name for c in cards})==len(cards)
    atlas=Image.open(out/'models/hud/folio.png').convert('RGBA')
    world=(out/'hud.world').read_text(encoding='utf-8').splitlines()
    crops={int(line.split('.')[0]):list(map(int,line.split()[1:]))
           for line in world if '.crop ' in line}
    assert sorted(crops)==list(range(50000,50000+len(cards)))
    covered=set()
    for i,card in enumerate(cards,50000):
        x,y,w,h=crops[i]
        rect=(x,y,x+w,y+h)
        assert 0<x<x+w<atlas.width and 0<y<y+h<atlas.height
        assert card.art.getchannel('A').getbbox() and atlas.crop(rect).tobytes()==card.art.tobytes()
        for u,v in ((-1,-1),(w,-1),(w,h),(-1,h),(w//2,-1),(w,h//2)):
            edge=(max(0,min(w-1,u)),max(0,min(h-1,v)))
            assert atlas.getpixel((x+u,y+v))==card.art.getpixel(edge),card.name
        for l,t,r,b in covered:
            assert rect==(l,t,r,b) or x+w+3<=l or r+3<=x or y+h+3<=t or b+3<=y
        covered.add(rect)
        left,top,w,h=card.box
        if card.condition and card.condition[0]=='caption':
            assert top>=322 and top+h<=360
        if card.condition and card.condition[0]=='hint':
            if card.name=='skip':
                assert top+h<=38
            else:
                assert top>=261 and top+h<=304
    counts={k:len(copy[k]) for k in ('zone','hint','quest','alert','end','caption')}
    for k,n in (counts|{'enemy':3,'boon':2,'bottles':4}).items():
        found=sorted(c.condition[1] for c in cards if c.condition and c.condition[0]==k)
        assert found==list(range(0 if k=='bottles' else 1,n+1)),(k,found)
    fills=sorted(c.fill for c in cards if c.fill)
    assert fills==sorted(('hp','stamina','harpoon','enemyhp','bosshp','posture','posture'))
    print(f'{len(covered)} crops and {sum(counts.values())} scripted labels checked')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        audit(Path(work))
