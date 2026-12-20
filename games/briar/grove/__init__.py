"""Offline planting plan for The Sable Orchard."""

import subprocess
from collections import defaultdict
from math import floor
from pathlib import Path

from .carve import Yard
from .bank import moss, reeds, vine
from .fallen import grass, litter
from .massif import cliffs, haze
from .mother import mother
from .orchard import pear
from .thaw import blow, pressed, tread, weather, wrack
from .trained import espalier, thorn
from .rime import caps, corners, margin
from .runoff import heel

GROWERS = {'mother': mother, 'pear': pear, 'espalier': espalier, 'thorn': thorn,
           'grass': grass, 'litter': litter, 'moss': moss, 'vine': vine, 'reeds': reeds,
           'wrack': wrack, 'tread': tread, 'blow': blow, 'pressed': pressed,
           'caps': caps, 'corners': corners, 'heel': heel, 'margin': margin}


def plant(yard, instances):
    plots = defaultdict(list)
    for item in instances:
        x, y, z = item['at']
        origin = tuple(24 * floor(v/24 + .5) for v in (x, y, z))
        plots[origin].append(item)
    for origin, plants in plots.items():
        for item in plants:
            yard.place(origin, item['at'], item.get('yaw', 0), item.get('scale', 1))
            GROWERS[item['kind']](yard, item.get('seed', 1))
        yard.finish()


def build(out: Path, instances: list[dict], *, draft: bool) -> str:
    where = out / 'grove'
    where.mkdir(parents=True, exist_ok=True)
    yard = Yard(where, draft)
    plant(yard, instances)
    if yard.want:
        subprocess.run(['node', Path(__file__).with_name('bast.mjs'), where,
                        'draft' if draft else 'full', *sorted(yard.want)], check=True)
    return yard.mounts()
