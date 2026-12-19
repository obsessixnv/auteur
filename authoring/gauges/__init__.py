"""Bake the sun wheel, two gauges and an optional named opponent strip."""

from pathlib import Path
from re import fullmatch
from tempfile import TemporaryDirectory

from .letters import inscription
from .plate import SCALE, sheet
from .sun import BOSS, BREATH, HUB, LIFE, Brass, enamel


def gauges(folder, *, life="life", breath="breath", guard=None, names=None,
           locked="locked", threat="threat", opacity=None, first=810,
           origin=(10, 7), bars=(100, 76), strip=(532, 32, 148),
           colours=("d3a762", "bd3937", "49a781", "c04b32"), base=None):
    """Write gauges.png beside the world. Return world.atlas and the panel records.

    Bind life, breath and threat to fractions of capacity. A nonzero guard raises
    the shield. Map each positive locked value to an inscription with names.
    Use base=source_png.read_bytes() to keep an existing RGBA8 sheet's crops.
    """
    names = {} if names is None else names
    fields = [life, breath]
    if names:
        fields.extend((locked, threat))
    for field in fields+[s for s in (opacity, guard) if s is not None]:
        if not isinstance(field, str) or not fullmatch("[a-z_][a-z_0-9]*", field):
            raise ValueError(f"Invalid world value name {field!r}")
    if not isinstance(names, dict) or len(names) > 32 or any(
            type(key) is not int or not 1 <= key < 2**53 or not isinstance(text, str)
            for key, text in names.items()):
        raise ValueError("Supply at most 32 names keyed by positive integer values below 2**53")
    if type(first) is not int or first < 1 or first+2+int(guard is not None)+3*len(names) >= 2**64:
        raise ValueError("Panel IDs must fit the world's positive integer range")
    if len(colours) != 4 or any(not isinstance(c, str) or not fullmatch("[0-9a-fA-F]{6}", c)
                                for c in colours):
        raise ValueError("Provide four six-digit RGB colours for metal, life, breath and threat")
    metal, red, green, copper = [tuple(bytes.fromhex(c))+(255,) for c in colours]
    x, y = origin
    hp, wind = bars
    cx, cy, span = strip
    if not all(type(v) is int for v in (*origin, *bars, *strip)):
        raise ValueError("Use whole logical units for origin, bars and strip")
    if not all(24 <= width <= 640 for width in (*bars, span)):
        raise ValueError("Gauge widths must be between 24 and 640 logical units")

    metalwork = Brass(metal)
    panels = []

    def place(left, top, tile, *bindings):
        w, h = tile.width/SCALE, tile.height/SCALE
        if not (0 <= left <= 640-w and 0 <= top <= 360-h):
            raise ValueError(f"Panel at {left}, {top} with size {w} × {h} is outside 640 × 360")
        panels.append((tile, (f"panel {left:g} {top:g} {w:g} {h:g}", *bindings)))

    place(x, y, metalwork.player(hp, wind))
    for (dx, dy, height), length, colour, key in (
            (LIFE, hp, red, life), (BREATH, wind, green, breath)):
        place(x+dx, y+dy, enamel(length, height, colour), f"fill {key} x")
    if guard is not None:
        shield = metalwork.guard()
        place(x+HUB[0]-shield.width/(2*SCALE), y+HUB[1]-shield.height/(2*SCALE),
              shield, f"show {guard}")
    if names:
        frame = metalwork.strip(span)
        bar = enamel(span, BOSS[2], copper)
        for key, text in sorted(names.items()):
            show = f"show {locked} {key}"
            name = inscription(text, span)
            place(cx-name.width/(2*SCALE), cy-22, name, show)
            place(cx-span/2-BOSS[0], cy-BOSS[1]-2, frame, show)
            place(cx-span/2, cy-2, bar, show, f"fill {threat} x")

    png, crops = sheet(dict.fromkeys(tile for tile, _ in panels), base)
    lines = ["world.atlas gauges.png"]
    for i, (tile, fields) in enumerate(panels, first):
        lines.extend(f"{i}.{command}" for command in fields)
        lines.append(f"{i}.crop " + " ".join(map(str, crops[tile])))
        if opacity is not None:
            lines.append(f"{i}.opacity {opacity}")
    with TemporaryDirectory(dir=folder) as temp:
        target = Path(temp)/"gauges.png"
        target.write_bytes(png)
        target.replace(Path(folder)/target.name)
    return "\n".join(lines)+"\n"
