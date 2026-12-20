"""Validate native camera samples and resolve each surface to an authored line."""
from array import array
from dataclasses import dataclass
from math import hypot, isfinite
from struct import Struct

from ..index import lines
from ..project import require


HEADER = Struct("<8s8I4Q7f")
OWNER = Struct("<2Q12I")
CELL = Struct("<II5f4B")
SPAN = Struct("<QQ")
COUNT = Struct("<I")


def minimum_density(du, dv, eu, ev, width, height):
    """Smaller singular value of the map from a picture pixel into the source."""
    a, b, c, d = du * width, dv * height, eu * width, ev * height
    # In a grazing view the two scales can be far apart. Recover the
    # smaller value from the determinant to avoid subtractive cancellation.
    largest = (hypot(a+d, b-c) + hypot(a-d, b+c)) * 0.5
    return abs(a*d-b*c)/largest if largest else 0.


def sources(path, root):
    name = path.relative_to(root).as_posix()
    result = {}
    for number, (key, *_) in lines(path, world=True):
        prefix, _, field = key.partition(".")
        if prefix.isdecimal() and field in ("model", "deform", "skin", "shape", "position", "opacity", "view", "target"):
            result.setdefault(int(prefix), {})[field] = dict(file=name, line=number, key=key)
    return result


@dataclass
class Samples:
    header: dict
    owners: list
    groups: list
    slots: array
    projected: array
    depths: array
    colour_scale: array
    normal_scale: array
    luma: bytearray
    triangles: array | None = None


def decode(raw):
    """Accept a bounded survey, optionally followed by the version-two face table."""
    cursor = 0

    def take(form):
        nonlocal cursor
        require(cursor + form.size <= len(raw), "Truncated survey")
        out = form.unpack_from(raw, cursor)
        cursor += form.size
        return out

    def string():
        nonlocal cursor
        n, = take(COUNT)
        require(n <= 16_384 and cursor + n <= len(raw), "Invalid survey string")
        value = raw[cursor:cursor+n].decode("utf-8")
        cursor += n
        return value

    (sig, width, height, step, cols, rows, parts, count, colour,
     tick, local, state, view, *lens) = take(HEADER)
    require(sig in (b"AUTVIS01", b"AUTVIS02") and 0 < width <= 8192 and 0 < height <= 8192
            and width*height <= 8388608 and step in range(1,16,2)
            and (cols, rows) == ((width+step-1)//step, (height+step-1)//step)
            and cols*rows <= 524288 and count <= 32 and colour <= 1
            and all(map(isfinite, lens)) and 0 < lens[-1] < 180, "Invalid survey header")
    level, profile = string(), string()
    require(profile in ("geometry","pbr","balanced","judge","rays") and
            bool(colour)==(profile!="geometry"), "Invalid survey profile")
    header = dict(width=width, height=height, step=step, columns=cols, rows=rows,
                  tick=tick, local=local, state=f"{state:016x}", view=str(view),
                  eye=lens[:3], target=lens[3:6], fov=lens[6], level=level, profile=profile)
    groups = []
    remaining = 256
    for _ in range(count):
        n, = take(COUNT)
        require(0 < n <= remaining, "Invalid survey ID interval count")
        remaining -= n
        group = [take(SPAN) for _ in range(n)]
        require(all(a<=b for a,b in group), "Invalid survey ID interval")
        groups.append(group)
    require(cursor + parts*(OWNER.size+8) + cols*rows*CELL.size <= len(raw),
            "Incomplete survey owner table")
    owners = [dict(id=None, groups=0, kind="background", source="", maps=[[0,0]]*4)]
    seen = set()
    for _ in range(parts):
        ident, rev, tris, mask, opacity, reduced, *dims = take(OWNER)
        kind, path = string(), string()
        require(kind in ("model","mount","deform","skin","box","sphere","capsule") and
                opacity<=16 and reduced<=1 and ident not in seen and tris>0,
                "Invalid survey owner")
        seen.add(ident)
        expected = sum(1 << i for i,g in enumerate(groups) if any(a<=ident<=b for a,b in g))
        maps = [dims[i:i+2] for i in range(0,8,2)]
        require(mask == expected and all((w==h==0) or (0<w<=4096 and 0<h<=4096 and w*h<=4194304)
                                        for w,h in maps), "Invalid survey membership or map")
        owners.append(dict(id=str(ident), revision=f"{rev:016x}", kind=kind, source=path,
                           triangles=tris, groups=mask, coverage=opacity, reduced=bool(reduced), maps=maps))
    end = cursor + cols*rows*CELL.size
    faces = sig == b"AUTVIS02"
    require(end + (cols*rows*COUNT.size if faces else 0) == len(raw),
            "Incomplete or extra survey samples")
    slots, projected = array("I"), array("I")
    depths, albedo, normal = array("f"), array("f"), array("f")
    luma = bytearray()
    for slot, mask, z, du, dv, eu, ev, r, g, b, alpha in CELL.iter_unpack(memoryview(raw)[cursor:end]):
        if not (slot <= parts and mask < 1<<count and
                (slot==0 and mask==0 and z==0 or slot!=0 and z>0) and
                isfinite(z) and isfinite(du) and isfinite(dv) and isfinite(eu) and isfinite(ev)):
            raise ValueError("Invalid survey sample")
        owner = owners[slot]
        if owner["groups"] & mask != owner["groups"]:
            raise ValueError("Nearest owner missing from projected subjects")
        slots.append(slot)
        projected.append(mask)
        depths.append(z)
        base, detail = owner["maps"][:2]
        a = minimum_density(du,dv,eu,ev,*base) if base[0] else -1.
        albedo.append(a)
        normal.append(a if base==detail else minimum_density(du,dv,eu,ev,*detail) if detail[0] else -1.)
        if colour:
            # Encoded Rec.709 luma proxy on the final byte image, including HUD.
            luma.append((2126*r + 7152*g + 722*b + 5000)//10000)
        elif r or g or b or alpha:
            raise ValueError("Unexpected colour on a geometry-only sample")
    triangles = None
    if faces:
        triangles = array("I")
        for slot, (index,) in zip(slots, COUNT.iter_unpack(memoryview(raw)[end:]), strict=True):
            if index >= (owners[slot]["triangles"] if slot else 1):
                raise ValueError("Invalid triangle in survey")
            triangles.append(index)
    return Samples(header, owners, groups, slots, projected, depths, albedo, normal, luma, triangles)
