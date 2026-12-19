"""Small RGBA plates for the panel sheet. The pen uses logical screen units."""

from math import ceil, cos, hypot, sin, tau
from struct import pack, unpack
from zlib import compress, crc32

from authoring.margins import scanlines


SCALE = 4           # source pixels per logical unit
SAMPLES = 2*SCALE   # four coverage samples per source pixel
CLEAR = (0, 0, 0, 0)


def mix(a, b, t):
    return tuple(round(x+(y-x)*t) for x, y in zip(a, b))


def ramp(*stops):
    """Equally spaced colour stops, sampled from zero to one."""
    def sample(t):
        point = min(1., max(t, 0.))*(len(stops)-1)
        i = min(int(point), len(stops)-2)
        return mix(stops[i], stops[i+1], point-i)
    return sample


class Plate:
    """Opaque paint over a transparent or feathered ground."""

    def __init__(self, width, height):
        self.width = round(width*SCALE)
        self.height = round(height*SCALE)
        self.rows = [[CLEAR]*(2*self.width) for _ in range(2*self.height)]

    def shade(self, x, y, rx, ry):
        """Feather away from type and fine gold lines without a rectangular card."""
        ink = [(6, 9, 14, alpha) for alpha in range(211)]
        dx = [(((i+.5)/SAMPLES-x)/rx)**2 for i in range(2*self.width)]
        for j, row in enumerate(self.rows):
            dy = (((j+.5)/SAMPLES-y)/ry)**2
            for i, d in enumerate(dx):
                r = d+dy
                if r < 1:
                    row[i] = ink[min(210, round(275*(1-r)**2))]

    def fill(self, colour, *points):
        """Even-odd fill. A callable supplies one colour per scanline."""
        spans = {}
        for (x, y), (a, b) in zip(points, points[1:]+points[:1]):
            if y > b:
                x, y, a, b = a, b, x, y
            for j in range(max(0, ceil(y*SAMPLES-.5)), min(len(self.rows), ceil(b*SAMPLES-.5))):
                at = x+((j+.5)/SAMPLES-y)*(a-x)/(b-y)
                spans.setdefault(j, []).append(ceil(at*SAMPLES-.5))
        for j, ends in spans.items():
            ink = colour((j+.5)/SAMPLES) if callable(colour) else colour
            ends.sort()
            for left, right in zip(ends[::2], ends[1::2]):
                left, right = max(0, left), min(right, 2*self.width)
                if right > left:
                    self.rows[j][left:right] = [ink]*(right-left)

    def disc(self, colour, x, y, r):
        n = max(12, ceil(6*r))
        self.fill(colour, *((x+cos(tau*i/n)*r, y+sin(tau*i/n)*r) for i in range(n)))

    def line(self, colour, width, *points):
        for (x, y), (a, b) in zip(points, points[1:]):
            scale = .5*width/hypot(a-x, b-y)
            u, v = (b-y)*scale, (x-a)*scale
            self.fill(colour, (x+u, y+v), (a+u, b+v), (a-u, b-v), (x-u, y-v))
        for x, y in points[1:-1]:
            self.disc(colour, x, y, width*.5)

    def pixels(self):
        # Average in premultiplied space, then store straight-alpha RGBA8.
        for top, bottom in zip(self.rows[::2], self.rows[1::2]):
            row = bytearray()
            for i in range(0, len(top), 2):
                a, b, c, d = top[i], top[i+1], bottom[i], bottom[i+1]
                if a == b == c == d:
                    row.extend(a)
                    continue
                total = a[3]+b[3]+c[3]+d[3]
                if total:
                    for k in range(3):
                        row.append(round((a[3]*a[k]+b[3]*b[k]+c[3]*c[k]+d[3]*d[k])/total))
                    row.append(round(total/4))
                else:
                    row.extend(CLEAR)
            yield row


def _chunk(tag, data):
    return pack(">I", len(data))+tag+data+pack(">I", crc32(tag+data))


def sheet(plates, base):
    """Append below an optional RGBA8 sheet. Keep all old crops in place."""
    old_w, old_h = 0, 0
    if base is not None:
        if len(base) < 24:
            raise ValueError("Expected RGBA8 PNG bytes for base")
        old_w, old_h = unpack(">II", base[16:24])
    width = max(old_w, max(tile.width+4 for tile in plates))
    y = old_h+2
    crops = {}
    for tile in plates:
        crops[tile] = 2, y, tile.width, tile.height
        y += tile.height+4
    if width > 4096 or y > 4096 or width*y > 8388608:
        raise ValueError(f"{width} × {y} exceeds the world.atlas pixel budget")
    stride = 4*width+1
    data = bytearray(stride*y)
    if base is not None:
        for j, row in enumerate(scanlines(base, old_w, old_h, old_w)):
            at = stride*j+1
            data[at:at+len(row)] = row
    for tile, (x, top, _, _) in crops.items():
        for j, row in enumerate(tile.pixels(), top):
            at = stride*j+1+x*4
            data[at:at+len(row)] = row
    header = pack(">IIBBBBB", width, y, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"+_chunk(b"IHDR", header)+_chunk(b"IDAT", compress(data, 6))
           +_chunk(b"IEND", b""))
    if len(png) > 16*1024*1024:
        raise ValueError("Generated atlas exceeds 16 MiB")
    return png, crops
