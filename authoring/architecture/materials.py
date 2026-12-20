"""Seeded tileable PBR maps. Height, slope, finish and occlusion share the same cuts."""

from array import array
from dataclasses import dataclass
from math import sin, sqrt, tau
from pathlib import Path
from random import Random
from re import fullmatch
from struct import pack, unpack
from zlib import compress, crc32, decompressobj, error as ZlibError

from .space import count, fields, scalar, vector

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _byte(value):
    return 0 if value < 0 else 255 if value > 255 else int(value+.5)


def _clamp(value):
    return 0. if value < 0 else 1. if value > 1 else value


def _colour(code):
    if not isinstance(code, str) or not fullmatch("[0-9a-fA-F]{6}", code):
        raise ValueError(f"expected a six-digit sRGB colour, got {code!r}")
    return tuple(bytes.fromhex(code))


def _chunk(tag, data):
    return pack(">I", len(data)) + tag + data + pack(">I", crc32(tag+data))


def png(w, h, data, channels=3):
    """Unfiltered, opaque, 8-bit RGB or greyscale PNG."""
    if channels not in (1, 3) or len(data) != w*h*channels:
        raise ValueError("invalid PNG raster size")
    stride = w*channels
    rows = bytearray().join(b"\0"+data[i:i+stride] for i in range(0, len(data), stride))
    ihdr = pack(">2I5B", w, h, 8, 2 if channels == 3 else 0, 0, 0, 0)
    return SIGNATURE + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", compress(rows, 5)) + _chunk(b"IEND", b"")


@dataclass(frozen=True)
class Material:
    slot: int
    span: float
    kind: str = "stone"
    base: str = "897f71"
    patina: str = "524737"
    roughness: float = .68
    wear: float = .65
    wet: float = 0.
    depth: float = .008
    relief: bool = False
    resolution: int = 512
    emission: tuple = (0., 0., 0.)
    maps: dict | None = None
    panes: dict | None = None
    deposits: dict | None = None

    def __post_init__(self):
        count(self.slot, 0, 31)
        scalar(self.span, .02, 100)
        if self.kind not in ("stone", "metal", "timber", "heartwood", "enamel", "maps",
                             "flagstone", "stained"):
            raise ValueError(f"unknown material kind {self.kind!r}")
        _colour(self.base)
        _colour(self.patina)
        scalar(self.roughness, 0, 1)
        scalar(self.wear, 0, 1)
        scalar(self.wet, 0, 1)
        scalar(self.depth, 0, .5)
        vector(self.emission, 3, 0, 65504)
        if type(self.relief) is not bool:
            raise ValueError("relief must be true or false")
        if self.relief:
            scalar(self.depth/self.span, .0001, .05)
        if count(self.resolution, 16, 2048) & (self.resolution - 1):
            raise ValueError("resolution must be a power of two")
        if self.deposits is not None:
            if self.kind not in ("stone", "flagstone"):
                raise ValueError("deposits need stone or flagstone")
            fields(self.deposits, ("amount", "colour"))
            scalar(self.deposits["amount"], 0, 1)
            _colour(self.deposits["colour"])
        if self.kind == "maps":
            fields(self.maps, self.channels())
        elif self.maps is not None:
            raise ValueError("only a maps material accepts map filenames")
        if self.kind == "stained":
            from .glazing import validate
            validate(self.panes)
        elif self.panes is not None:
            raise ValueError("only stained glass accepts panes")

    def channels(self):
        return ("base", "normal", "finish", "occlusion") if self.relief else ("base", "normal", "finish")


def _blend(x, n, cells):
    f = x*cells / n
    i = int(f)
    t = f-i
    return i, t*t*(3-2*t)


def _noise(n, rng, width, height=None, rows=None):
    """Bicubic smoothstep interpolation on a periodic random lattice."""
    width, height = min(n, width), min(n, height or width)
    grid = []
    for _ in range(height):
        row = [rng.random()*2-1 for _ in range(width)]
        grid.append(row + row[:1])
    grid.append(grid[0])
    xmap = [_blend(x, n, width) for x in range(n)]
    values = array("f")
    for y in range(rows or n):
        j, s = _blend(y, n, height)
        line = [a+s*(b-a) for a, b in zip(grid[j], grid[j+1])]
        values.extend(line[i]+t*(line[i+1]-line[i]) for i, t in xmap)
    return values


def _grains(spec, seed):
    """Yield height, pigment mix, value, roughness and metallic fraction per texel."""
    if spec.kind == "heartwood":
        from .heartwood import grains
        yield from grains(spec, seed)
        return
    if spec.kind == "flagstone":
        from .paving import grains
        yield from grains(spec, seed)
        return
    n = spec.resolution
    rng = Random(seed)
    wear, rough = spec.wear, spec.roughness
    scale = spec.span
    macro = _noise(n, rng, 3, 4)
    layer = _noise(n, rng, 6, 14)
    bloom = _noise(n, rng, 16)
    flake = _noise(n, rng, 37, 45)
    grit = _noise(n, rng, 101)
    streak = _noise(n, rng, 39, 3)
    pock = _noise(n, rng, 211)
    grain = rng.random
    for i, (a, b, c, d, e, f, g) in enumerate(zip(macro, layer, bloom, flake, grit, streak, pock)):
        v = (i//n)/n
        speck = grain()-.5
        weather = .45*a + .28*b + .41*c + .16*d + .18*e + .24*f + .14*g
        wet = spec.wet*_clamp(.57+1.6*weather+.37*d)
        if spec.kind == "stone":
            # Mineral bands split around an iron stain. Hairline faults widen
            # into pits only where a second field has already weakened the rock.
            strata = sin(tau*(v*9+.38*a+.17*c+.08*d+.03*e))
            fault = _clamp((.032-abs(b*.75+.42*a+.22*c+.06*d+.017*g))*30)
            crack = fault*_clamp(.25+c*1.6+.5*d)*wear
            pore = _clamp((.73*g+.4*e+.28*d+.27*speck-.46)*2.6)
            vein = _clamp((strata+.28*g+.17*e-.85)*3)*_clamp(.62-a)
            chip = _clamp((d*.58+e*.49+g*.35-speck*.16-.54)*2.5)*wear
            dress = sin(tau*(v*max(8, round(34*scale))+.2*b+.35*f+.08*e))
            dye = _clamp((weather+.17+.18*strata+.08*speck)*wear*1.55)
            h = (.64+.09*b+.055*c+.082*d+.054*e+.041*g+.042*speck+
                 .018*strata+.018*dress-.23*pore-.24*chip-.31*crack)
            value = (1+.14*a+.096*b+.10*c+.086*d+.07*e+.104*g+.13*speck+
                     .19*vein-.19*chip-.38*crack-.27*pore)
            sheen = rough+.085*c+.058*e+.12*pore+.08*dye
            metal = 0.
        elif spec.kind == "metal":
            # Tarnish breaks the conducting surface into oxidised islands.
            # Hairline scratches disturb the reflection along the rolling axis.
            brush = sin(tau*(v*max(24, round(104*scale))+.21*b+.11*c+.08*g))
            scratch = _clamp((.022-abs(b*.12+f+.035*d+.015*e))*46)*_clamp(.5+a)
            rust = _clamp((weather+wear*.92-.87)*3.1)
            pore = _clamp((e*.35+.71*g+.48*d+.3*speck-.46)*3)
            dye = _clamp(.88*rust+.35*pore*wear+.08*speck)
            h = (.58+.055*b+.078*c+.09*d+.025*e+.026*g+.038*speck+
                 .035*brush+.12*rust-.33*pore-.19*scratch)
            value = 1+.115*a+.09*c+.09*d+.074*g+.115*speck+.046*brush-.28*pore+.2*scratch
            sheen = rough+.28*dye+.08*d-.09*scratch+.056*brush+.077*g
            metal = _clamp(.955-.88*dye-.25*pore)
        elif spec.kind == "timber":
            u = (i % n)/n
            ring = (u*round(42*scale)+a*1.23+b*.19+f*.42+.026*e)
            band = (.5+.5*sin(tau*ring))**4
            split = _clamp((.045-abs(f+.22*a+.03*d))*19)*_clamp(.35+b)*wear
            dye = _clamp(.31+.37*f+.23*c+.21*band-.08*g+.44*split)
            h = .68+.095*f+.043*d+.029*g-.14*band-.4*split
            value = 1+.17*a+.28*f+.11*c+.1*g+.08*speck-.14*band-.4*split
            sheen = rough+.134*f+.1*band+.08*split
            metal = 0.
        else:
            dye = _clamp((weather+.26)*wear)
            h = .56+.08*a+.12*c+.14*d+.06*e+.021*g
            value = 1+.12*b+.13*c+.18*d+.07*g+.08*speck
            sheen = rough+.12*d+.05*e
            metal = 0.
        yield (_byte(255*h), dye, value*(1-.18*wet), _byte(255*(sheen-.40*wet)), _byte(255*metal))


def _surface(spec, height, finish):
    """Differentiate the same height in metres. Wrap every sample across tile edges."""
    n = spec.resolution
    normal = bytearray()
    ao = bytearray()
    slope = spec.depth*n/(2*255*spec.span)
    m = n-1
    for y in range(n):
        at = n*y
        up, down = n*((y-1)&m), n*((y+1)&m)
        above, below = n*((y-5)&m), n*((y+5)&m)
        for x in range(n):
            i = at+x
            l, r = height[at+((x-1)&m)], height[at+((x+1)&m)]
            t, b = height[up+x], height[down+x]
            dx, dy = slope*(l-r), slope*(b-t)
            k = 127.5/sqrt(1 + dx*dx + dy*dy)
            normal.extend((_byte(127.5+dx*k), _byte(127.5+dy*k), _byte(127.5+k)))
            # Positive curvature at two scales approximates cavity occlusion.
            h = height[i]
            small = max(0, l+r+t+b-4*h)
            wide = max(0, height[above+x]+height[below+x]+
                       height[at+((x-5)&m)]+height[at+((x+5)&m)]-4*h)
            open_sky = _byte(255/(1+slope*(.92*small+.32*wide)))
            if spec.relief:
                finish[3*i] = 255-h
                ao.extend((open_sky,)*3)
            else:
                finish[3*i] = open_sky
    return normal, ao


def bake(spec: Material, seed: int):
    """Return local PNG bytes by channel. The extra height map is white at the top."""
    if spec.kind == "maps":
        raise ValueError("use the supplied local maps directly")
    if spec.kind == "stained":
        from .glazing_atlas import bake_glass
        return bake_glass(spec, seed)
    a, b = _colour(spec.base), _colour(spec.patina)
    dr, dg, db = (y-x for x, y in zip(a, b))
    height, colour, finish = bytearray(), bytearray(), bytearray()
    for h, amount, value, rough, metal in _grains(spec, seed):
        height.append(h)
        colour.extend((_byte((a[0]+dr*amount)*value), _byte((a[1]+dg*amount)*value),
                       _byte((a[2]+db*amount)*value)))
        finish.extend((0, rough, metal))
    if spec.deposits and spec.deposits["amount"]:
        from .deposits import settle
        settle(spec, seed, height, colour, finish)
    normal, ao = _surface(spec, height, finish)
    n = spec.resolution
    result = dict(base=png(n, n, colour), normal=png(n, n, normal),
                  finish=png(n, n, finish), height=png(n, n, height, 1))
    if spec.relief:
        result["occlusion"] = png(n, n, ao)
    return result


def _check_png(data, resolution, channel):
    """Bounded preflight for the portable 8-bit, non-interlaced map subset."""
    if not data.startswith(SIGNATURE) or len(data) < 33 or data[8:16] != pack(">I4s", 13, b"IHDR"):
        raise ValueError("missing PNG header")
    w, h, depth, kind, coding, filtering, interlace = unpack(">2I5B", data[16:29])
    if (w, h) != (resolution, resolution):
        raise ValueError("image does not match the material resolution")
    channels = {0: 1, 2: 3, 6: 4}.get(kind)
    if (not channels or (kind == 0 and channel != "occlusion") or
            depth != 8 or coding or filtering or interlace):
        raise ValueError("use RGB8 or RGBA8 without interlacing, or grayscale8 for occlusion")
    i = 8
    encoded = bytearray()
    while i+12 <= len(data):
        n, tag = unpack(">I4s", data[i:i+8])
        end = i+8+n
        if end+4 > len(data) or crc32(data[i+4:end]) != int.from_bytes(data[end:end+4]):
            raise ValueError("damaged PNG chunk")
        if (tag == b"IHDR" and i != 8) or tag == b"acTL":
            raise ValueError("expected a single still PNG")
        if tag == b"IDAT":
            encoded.extend(data[i+8:end])
        if tag == b"IEND" and not n and end+4 == len(data):
            break
        i = end+4
    else:
        raise ValueError("incomplete PNG")
    decoder = decompressobj()
    stride = 1+w*channels
    try:
        raster = decoder.decompress(encoded, stride*h+1)
    except ZlibError as err:
        raise ValueError("damaged PNG raster") from err
    if (not decoder.eof or decoder.unused_data or len(raster) != stride*h
            or any(mode > 4 for mode in raster[::stride])):
        raise ValueError("invalid PNG raster layout")


def _local_maps(spec, root):
    root = Path(root).resolve()
    maps = {}
    for channel, filename in spec.maps.items():
        if not isinstance(filename, (str, Path)):
            raise ValueError(f"{channel} needs a local filename")
        local = Path(filename)
        if local.is_absolute() or local.suffix != ".png" or ".." in local.parts:
            raise ValueError(f"expected a local PNG, got {filename!r}")
        path = (root/local).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or path.stat().st_size > 16*1024**2:
            raise ValueError(f"unsafe or oversized image {filename!r}")
        data = path.read_bytes()
        try:
            _check_png(data, spec.resolution, channel)
        except ValueError as err:
            raise ValueError(f"{channel} at {filename!r} failed, {err}") from err
        maps[channel] = data
    return maps


def image_name(material, channel):
    return f"{material}_{channel}.png"


def paint(folder, name, spec, seed, root, blockout=False):
    if blockout:
        def flat(rgb):
            return png(spec.resolution, spec.resolution, bytes(rgb)*spec.resolution**2)

        channels = dict(base=flat(_colour(spec.base)), normal=flat((128, 128, 255)),
                        finish=flat((255, _byte(spec.roughness*255), 220 if spec.kind == "metal" else 0)))
    else:
        channels = _local_maps(spec, root) if spec.kind == "maps" else bake(spec, seed)
    for channel, data in channels.items():
        (folder/image_name(name, channel)).write_bytes(data)
