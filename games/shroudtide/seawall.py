"""Generate and place the sea fortress from the same structural drawings."""
from pathlib import Path
from shutil import copyfile

from seawall_catalogue import SeaYard
from seawall_needles import sea_distant
from seawall_quays import sea_floors
from seawall_ships import sea_wreck
from seawall_portals import sea_barriers, sea_gates
from seawall_edges import sea_shores, sea_landings
from seawall_coast import sea_causeway
from seawall_close import sea_close
from seawall_dock import sea_dock
from seawall_crown import sea_crown
from seawall_lamps import sea_lamps
from seawall_rescue import sea_relay
from seawall_wrack import sea_debris
from seawall_salvage import sea_fall, sea_shelter
from shoal import chapters


def sea_arrange(yard, layout):
    level=layout['level']
    sea_floors(yard, layout)
    sea_barriers(yard, layout)
    sea_gates(yard, layout)
    sea_shores(yard, layout)
    sea_landings(yard, layout)
    sea_lamps(yard, layout)
    sea_fall(yard, layout)
    if level=="wreck":
        sea_wreck(yard)
        sea_debris(yard)
        sea_shelter(yard)
        sea_causeway(yard)
    if level=="close":
        sea_close(yard)
    if level=="dock":
        sea_dock(yard)
    if level=="crown":
        sea_crown(yard)
    if level in ('wreck','close','dock'):
        sea_distant(yard, {'wreck':(4,11,-260),'close':(10,11,-217),
                           'dock':(1,11,-240)}[level])
    sea_relay(yard,layout)


def art(models: Path):
    models.mkdir(exist_ok=True,parents=True)
    for pic in Path(__file__).with_name('seawall_maps').glob('sea_*.png'):
        copyfile(pic,models/pic.name)
    yard=SeaYard(models=models)
    for layout in chapters():
        sea_arrange(yard,layout)


def place(site, layout: dict):
    if site.level!=layout['level']:
        raise ValueError('District and scenery disagree')
    sea_arrange(SeaYard(site=site),layout)
