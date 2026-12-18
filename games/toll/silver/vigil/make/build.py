"""Run from vigil/ to build the full assets and level."""
from atelier import *
import sys
import state,stone,actors,metal,heavens,gothic,engravings,vigil,ruins,flourish,hud,bonds,after,opening,vows,prayer

def should(group):return len(sys.argv)==1 or group in sys.argv
if should('paint'):
    paints()
    stone.stone()
    stone.stone('floor',paver=True)
if should('actors'):
    actors.bones(False)
    actors.bones(True)
if should('iron'):
    metal.instruments()
if should('stone'):
    stone.masonry()
if should('sky'):
    heavens.clouds()
    heavens.solar()
if should('gothic'):
    gothic.make()
if should('gold'):
    engravings.create()
    vigil.make()
if should("ruins"):ruins.make()
if should("finish"):flourish.accessories()
if should("bonds"):bonds.make()
if should("vows"):vows.make()
if should("after"):after.make()
if should("prayer"):
    prayer.make()
    prayer.sounds()
s=Scene()
state.setup(s)
s.options('world',sun=(-.525,.254,-.851,1,.586,.291,6700),ambient=(.56,.737,1,802),skylight=.63,fog=(.553,.331,.321,.017),
          mist=(.376,.475,.536,.034,-.2,1.3,-.48,.24),weather='ash .46 -.34 -.27',halos=.25,particles='soft')
heavens.heavens(s)
metal.mechanisms(s)
stone.scenery(s)
gothic.place(s)
vigil.place(s)
ruins.place(s)
flourish.place(s)
bonds.place(s)
after.place(s)
vows.place(s)
prayer.place(s)
engravings.place(s)
actors.placeActors(s)
uib=Path("art/table.panels")
if should('hud') or not uib.exists():
    first=len(s.lines)
    hud.place(s)
    uib.write_text('\n'.join(s.lines[first:])+'\n')
else:
    s.lines.extend(uib.read_text().splitlines())
for file in sorted(Path('audio').glob('*.wav')):s.add('sound',file.stem,str(file))
opening.apply(s)
s.save()
