"""Generate the tiny world-space reflections and scratches used in a fight."""
from base64 import b64encode
import json
from math import exp, sin
from pathlib import Path
import shutil
import struct
import zlib


HERE = Path(__file__).parent


def _png(width, height, pixel):
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            rows.extend(pixel((x+.5)/width, (y+.5)/height))
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


def _glow(x, y):
    # A thin hard glint within a broader pale reflection. Taper both
    # ends to overlap adjacent pieces of the same sweep.
    v = (y-.5)*2
    u = (x-.5)*2
    width = max(.01, 1-v*v)**.36
    core = .69 * exp(-55*(u/width)**2)
    fringe = .31 * exp(-4.2*(u/width)**2)
    brightness = (core+fringe)*max(0., 1-abs(v)**4)**2
    s = round(255*brightness**(1/2.2))
    return s, s, s, 255


def _marks(x, y):
    # A scored surface has a dark hollow and a fleck of exposed metal
    # along one lip. The 256×64 tile below carries stone dust. Reserve
    # the rest of the atlas for architecture and props.
    if x > .5 or y > .5:
        return 0, 0, 0, 0
    x, y = x*2, y*2
    stone = y > .5
    x, y = x*2-1, (y*2 % 1)*2-1
    noise = sin(181*x + 77*y) * sin(97*(x-y)) + .44*sin(241*x+7*y)
    along = max(0., 1-x*x)
    centre = y - .119*x + .04*sin(x*5) + .019*noise
    cut = exp(-97*(centre/max(.05, along))**2)
    rim = exp(-152*((centre+.119)/max(.05, along))**2)
    trail = .68*exp(-254*(centre-.17+x*.131)**2 - 4.2*(x+.13)**2)
    chips = .59*exp(-9*(x*x+y*y))*max(0., noise-.36)
    strength = max(0., min(1., (max(cut, rim, trail)+chips) * along))
    if stone:
        colour = (193, 159, 124) if rim > cut else (49, 37, 28)
    else:
        colour = (224, 212, 178) if rim > cut+trail else (24, 23, 25)
    return *colour, round(255*strength)


def _reflection(path, length, width, pixel):
    """Two crossed pairs of soft edges. The local +Y follows the tangent."""
    positions, normals, coords, triangles = [], [], [], []
    for nx, nz in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        i = len(positions)
        for u, v in ((0, 0), (.5, 0), (1, 0), (1, 1), (.5, 1), (0, 1)):
            a = (u-.5)*width
            positions.append((a*nz, (v-.5)*length, -a*nx))
            normals.append((nx, 0, nz))
            coords.append((u, v))
        triangles.extend((j,) for j in (i, i+1, i+4, i, i+4, i+5, i+1, i+2, i+3, i+1, i+3, i+4))
    views, accessors = [], []
    data = bytearray()
    for values, count, kind, letter in ((positions, 3, "VEC3", "f"),
                                        (normals, 3, "VEC3", "f"),
                                        (coords, 2, "VEC2", "f"),
                                        (triangles, 1, "SCALAR", "H")):
        offset = len(data)
        for value in values:
            data.extend(struct.pack("<"+letter*count, *value))
        views.append(dict(buffer=0, byteOffset=offset, byteLength=len(data)-offset))
        field = dict(bufferView=len(views)-1, count=len(values), type=kind,
                     componentType=5126 if letter == "f" else 5123)
        if values is positions:
            field.update(min=list(map(min, zip(*positions))), max=list(map(max, zip(*positions))))
        accessors.append(field)
    material = dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                                               metallicRoughnessTexture=dict(index=2)),
                    normalTexture=dict(index=1))
    image_names = [pixel, "normal.png", "finish.png"]
    mesh = dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)
    embedded = "data:application/octet-stream;base64," + b64encode(data).decode("ascii")
    model = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])],
                 nodes=[dict(mesh=0)], meshes=[dict(primitives=[mesh])],
                 accessors=accessors, bufferViews=views, buffers=[dict(uri=embedded, byteLength=len(data))],
                 images=[dict(uri=name) for name in image_names], materials=[material],
                 textures=[dict(source=i) for i in range(len(image_names))])
    path.write_text(json.dumps(model, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    recipe = f"provider briar\nprompt Silver reflection {path.stem}\nseed 0\nscale 1\ntriangles 16\ncost 0\n"
    path.with_suffix(".recipe").write_text(recipe, encoding="utf-8")


def build(root: Path, first: int = 7810) -> str:
    """Install the code and assets. Append the returned rows before world.complete."""
    root = Path(root)
    folder = root/"feedback"
    folder.mkdir(exist_ok=True, parents=True)
    (folder/"glow.png").write_bytes(_png(64, 64, _glow))
    (folder/"normal.png").write_bytes(_png(4, 4, lambda u, v: (128, 128, 255, 255)))
    (folder/"finish.png").write_bytes(_png(4, 4, lambda u, v: (255, 128, 12, 255)))
    (folder/"marks.png").write_bytes(_png(512, 256, _marks))
    _reflection(folder/"thread.gltf", .185, .038, "glow.png")
    _reflection(folder/"edge.gltf", .244, .054, "glow.png")
    _reflection(folder/"fleck.gltf", .156, .031, "glow.png")
    rules = root/"rules"
    rules.mkdir(exist_ok=True)
    for file in HERE.glob("*.ts"):
        shutil.copyfile(file, rules/file.name)
    (rules/"brilliance.ts").write_text(f"const briarFxBase = {first}\n", encoding="utf-8")
    keys = "stamp force x y z scar"
    rows = ["world.decals feedback/marks.png", *(f"value.forge_{key} 0" for key in keys.split())]
    for slot in range(30):
        owner = first + slot
        fade = f"gleam{owner}"
        rows.extend((f"{owner}.body static", f"{owner}.shape ball .002",
                     f"{owner}.collision off", f"{owner}.position 0 -256 0",
                     f"{owner}.fade {fade}", f"value.{fade} 0"))
        if slot >= 25:
            size = ".208 .081 .26 1.05 .91 0 64" if slot == 29 else ".177 .067 .147 1.14 .91 0 0"
            rows.extend((f"{owner}.decal {size} 256 64",
                         f"value.{fade}_at 0", f"value.{fade}_part 0"))
        else:
            if slot >= 22:
                model, energy = "fleck", "3.7 2.81 1.44"
            elif slot % 11 == 10:
                model, energy = "edge", "2.28 2.38 2.51"
            else:
                model, energy = "thread", ".71 .75 .86"
            rows.extend((f"{owner}.model feedback/{model}.gltf", f"{owner}.emission {energy}",
                         f"{owner}.additive on"))
    return "\n".join(rows)+"\n"
