"""Local geometry in millimetres. Write one indexed glTF primitive per asset."""
import base64
import json
from math import cos, sin
import struct

from scenes.body.porter.loom import SLOTS, inverse, nodes, origin, sub
from scenes.body.signal.build import gestures


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def mul(a, t):
    return tuple(x*t for x in a)


def lerp(a, b, t):
    return add(a, mul(sub(b, a), t))


def centre(bone):
    # Each joint is at the proximal pivot, except the pelvis at its centre.
    tip = (1, 13, 2, 4, 5, 14, 7, 15, 9, 10, 16, 12, 17)[bone]
    return mul(lerp(origin(bone), origin(tip), .5), 1000)


def export(out, name, description, atlas, data, indices, *, parts=None):
    """Reuse the engine's exact rig and public example's three motor performances."""
    attributes = {}
    raw = bytearray()
    accessors, views = [], []

    def store(values, layout, kind):
        raw.extend(bytes(-len(raw) % 4))
        start = len(raw)
        for row in values:
            raw.extend(struct.pack("<"+layout, *row))
        views.append(dict(buffer=0, byteLength=len(raw)-start, byteOffset=start))
        accessors.append(dict(bufferView=len(views)-1, count=len(values), type=kind,
                              componentType=5123 if layout.endswith("H") else 5126))
        return len(accessors)-1

    assert 0 < len(indices) <= 60000 and len(indices) % 3 == 0
    assert len(data[0]) <= 65535
    for (key, layout, kind), values in zip([
            ("POSITION", "3f", "VEC3"), ("NORMAL", "3f", "VEC3"),
            ("TEXCOORD_0", "2f", "VEC2"), ("JOINTS_0", "4H", "VEC4"),
            ("WEIGHTS_0", "4f", "VEC4")], data):
        attributes[key] = store(values, layout, kind)
    accessors[0].update(min=list(map(min, zip(*data[0]))), max=list(map(max, zip(*data[0]))))
    primitive = dict(attributes=attributes, indices=store(indices, "H", "SCALAR"), material=0)
    material = dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                    metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1))
    model = dict(asset=dict(version="2.0"), scene=0, nodes=[dict(mesh=0)], scenes=[dict(nodes=[0])],
                 meshes=[dict(primitives=[primitive])], bufferViews=views, accessors=accessors,
                 textures=[dict(source=i) for i in range(3)], materials=[material],
                 images=[dict(uri=atlas+s+".png") for s in ("", "-relief", "-finish")])
    if parts is None:
        bind = store([inverse(i) for i in SLOTS], "16f", "MAT4")
        model.update(nodes=nodes(), scenes=[dict(nodes=[2, 18])], animations=[],
                     skins=[dict(skeleton=2, joints=SLOTS, inverseBindMatrices=bind)])
        model["nodes"][-1]["name"] = name
        model["asset"]["extras"] = dict(auteurTint="roughness.r")
        for action, (joints, keyframes) in gestures().items():
            times, *tracks = zip(*keyframes, strict=True)
            clock = store([(t/60,) for t in times], "f", "SCALAR")
            bound = lambda t: struct.unpack("<f", struct.pack("<f", t/60))[0]
            accessors[clock].update(min=[bound(times[0])], max=[bound(times[-1])])
            samplers, channels = [], []
            for joint, angles in zip(joints, tracks, strict=True):
                out_id = store([(sin(t/2), 0, 0, cos(t/2)) for t in angles], "4f", "VEC4")
                channels.append(dict(sampler=len(samplers), target=dict(node=joint, path="rotation")))
                samplers.append(dict(input=clock, output=out_id, interpolation="LINEAR"))
            model["animations"].append(dict(name=action, channels=channels, samplers=samplers))
    uri = "data:application/octet-stream;base64," + base64.b64encode(raw).decode()
    model["buffers"] = [dict(byteLength=len(raw), uri=uri)]
    recipe = f"provider fixture\nprompt {description}\nseed 719\nscale 1\ntriangles {len(indices)//3}\ncost 0\n"
    if parts is not None:
        recipe += f"parts {parts}\n"
    (out/f"{name}.recipe").write_text(recipe, encoding="utf-8")
    (out/f"{name}.gltf").write_text(json.dumps(model, separators=(",", ":"))+"\n", encoding="utf-8")
    print(f"{name:16s} {len(data[0]):5d} split vertices   {len(indices)//3:5d} faces   {parts or 1:3d} part(s)")
