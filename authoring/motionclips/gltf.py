"""Read one rigid skeletal performance from a local glTF 2.0 document.

Only animation channels and their node hierarchy cross the authoring boundary.
Meshes, materials, scripts and images stay in the source.
"""
from base64 import b64decode
from collections import deque
import json
import math
from pathlib import Path
from struct import Struct
from urllib.parse import unquote

from authoring.project import require

MAX_KEYS = 200_000
MAX_BYTES = 64 * 1024**2
MAX_NODES = 1024
FLOAT = Struct("<f")
HEADER = Struct("<4sII")
CHUNK = Struct("<I4s")


def record(value, label):
    require(isinstance(value, dict), f"Expected an object for {label}")
    return value


def sequence(value, label, maximum=MAX_KEYS):
    require(isinstance(value, list) and 0 < len(value) <= maximum,
            f"Expected 1 to {maximum} entries for {label}")
    return value


def integer(value, label):
    require(type(value) is int and value >= 0, f"Expected a nonnegative integer for {label}")
    return value


def number(value, label):
    # Compare before converting. An arbitrarily large JSON integer can
    # overflow even the float64 conversion performed by math.isfinite.
    require(type(value) in (float,int) and abs(value) <= 3.4028235e38,
            f"Expected a finite float32 {label}")
    return value


def vector(values, size, label):
    require(isinstance(values, list) and len(values) == size, f"Expected {size} values for {label}")
    return tuple(number(x, label) for x in values)


def index(items, i, label):
    require(integer(i, label) < len(items), f"Missing {label} {i}")
    return items[i]


def unit(q, label):
    n = math.hypot(*q)
    require(abs(n*n-1) <= 1e-5, f"Expected a finite unit quaternion for {label}")
    return tuple(v/n for v in q)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate field in glTF document")
    return obj


def read_limited(file, budget):
    require(file.is_file() and file.stat().st_size <= budget, f"Missing or oversized file {file}")
    with file.open("rb") as stream:
        raw = stream.read(budget+1)
    require(len(raw) <= budget, f"File grew while reading {file}")
    return raw


def glb(raw):
    require(len(raw) >= HEADER.size, "Truncated glb header")
    magic, version, size = HEADER.unpack_from(raw)
    require(magic == b"glTF" and version == 2 and size == len(raw), "Invalid glb 2.0 header")
    cursor, parts = HEADER.size, []
    while cursor < size:
        require(size-cursor >= CHUNK.size, "Truncated glb chunk header")
        length, kind = CHUNK.unpack_from(raw, cursor)
        cursor += CHUNK.size
        require(length % 4 == 0 and length <= size-cursor, "Invalid glb chunk size")
        require(len(parts) < 2 and kind == (b"BIN\0" if parts else b"JSON"),
                "Expected a glb JSON chunk followed by optional BIN data")
        parts.append(raw[cursor:cursor+length])
        cursor += length
    require(parts, "Missing glb JSON")
    return parts[0], parts[1] if len(parts) == 2 else None


def document(file):
    raw = read_limited(file, MAX_BYTES)
    if file.suffix.lower() == ".glb":
        raw, binary = glb(raw)
    else:
        require(file.suffix.lower() == ".gltf", "Choose a local .gltf or .glb performance")
        binary = None
    data = record(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique), "glTF")
    asset = record(data.get("asset"), "asset")
    require(asset.get("version") == "2.0" and asset.get("minVersion","2.0") == "2.0",
            "Expected a glTF 2.0 asset")
    require(not data.get("extensionsRequired"), "Export without required glTF extensions")
    return data, binary


def buffer_data(folder, item, binary, budget):
    count = integer(item.get("byteLength"), "buffer byte length")
    require(0 < count <= budget, "Animation buffers exceed the byte budget")
    if "uri" not in item:
        require(binary is not None and count <= len(binary) <= count+3 and not any(binary[count:]),
                "Missing, short or unpadded glb binary")
        return memoryview(binary)[:count]
    name = item["uri"]
    require(isinstance(name, str) and name and binary is None, "Invalid buffer URI")
    if name.startswith("data:"):
        tag, _, payload = name.partition(",")
        require(tag in ("data:application/octet-stream;base64", "data:application/gltf-buffer;base64"),
                "Expected inline binary animation data")
        raw = b64decode(payload, validate=True)
    else:
        relative = unquote(name, errors="strict")
        require(not any(c in relative for c in ":?#\\\x00") and not Path(relative).is_absolute(),
                "Expected a relative buffer URI")
        path = (folder/relative).resolve()
        require(path.is_relative_to(folder), "Buffer outside the source directory")
        raw = read_limited(path, count)
    require(len(raw) == count, "Animation buffer byte count mismatch")
    return memoryview(raw)


class AnimationData:
    """A bounded view of the numeric accessors used by the selected action."""

    def __init__(self, folder, data, binary):
        self.items = sequence(data.get("buffers"), "buffers")
        self.accessors = sequence(data.get("accessors"), "accessors")
        self.views = sequence(data.get("bufferViews"), "buffer views")
        self.folder, self.binary = folder, binary
        self.buffers = {}
        self.remaining = MAX_BYTES
        self.keys = MAX_KEYS

    def bytes(self, i):
        item = record(index(self.items, i, "buffer"), "buffer")
        if i not in self.buffers:
            data = buffer_data(self.folder, item, self.binary if i == 0 else None, self.remaining)
            self.buffers[i] = data
            self.remaining -= len(data)
        return self.buffers[i]

    def array(self, ref, kind, expected=None):
        acc = record(index(self.accessors, ref, "accessor"), "accessor")
        require(acc.get("type") == kind and acc.get("componentType") == 5126
                and acc.get("normalized", False) is False and "sparse" not in acc,
                f"Expected a dense float32 {kind} animation accessor")
        count = integer(acc.get("count"), "accessor count")
        if expected is None:
            self.keys -= count
            require(count and self.keys >= 0, "Empty track or too many animation keys")
        else:
            require(count == expected, "Animation output count does not match the key times")
        view = record(index(self.views, acc.get("bufferView"), "buffer view"), "buffer view")
        raw = self.bytes(view.get("buffer"))
        start = integer(view.get("byteOffset", 0), "buffer view offset")
        size = integer(view.get("byteLength"), "buffer view size")
        offset = integer(acc.get("byteOffset", 0), "accessor offset")
        width = {"SCALAR":1, "VEC3":3, "VEC4":4}[kind]
        unpack = Struct("<"+"f"*width)
        stride = integer(view.get("byteStride", unpack.size), "animation stride")
        require(start%4 == offset%4 == stride%4 == 0 and unpack.size <= stride <= 252,
                "Invalid float alignment or stride")
        require(start+size <= len(raw) and offset+(count-1)*stride+unpack.size <= size,
                "Animation data escapes its buffer view")
        array = [unpack.unpack_from(raw, start+offset+i*stride) for i in range(count)]
        require(all(math.isfinite(x) for row in array for x in row), "Nonfinite animation sample")
        for field, reduce in (("min", min), ("max", max)):
            if kind == "SCALAR" or field in acc:
                supplied = vector(acc.get(field), width, "accessor "+field)
                require(all(FLOAT.unpack(FLOAT.pack(v))[0] == reduce(col)
                            for v,col in zip(supplied, zip(*array))), "Bad accessor "+field)
        return array


def skeleton(data, scale):
    nodes = sequence(data.get("nodes"), "nodes", MAX_NODES)
    parents = [-1]*len(nodes)
    for i, node in enumerate(nodes):
        children = record(node, "node").get("children", [])
        require(isinstance(children, list) and len(children) <= len(nodes), "Invalid child list")
        for child in children:
            require(index(parents, child, "child node") == -1, "A node has multiple parents")
            parents[child] = i
    order, scales, names, result = {}, [], set(), []
    queue = deque(i for i,j in enumerate(parents) if j == -1)
    while queue:
        i = queue.popleft()
        node = nodes[i]
        queue.extend(node.get("children", []))
        require("matrix" not in node, "Export TRS nodes without a transform matrix")
        name = node.get("name", f"node_{i}")
        require(isinstance(name, str) and 0 < len(name) <= 256 and name not in names,
                "Node names must be distinct and nonempty")
        names.add(name)
        s = vector(node.get("scale", [1]*3), 3, "bind scale")
        require(s[0] > 0 and s[0] == s[1] == s[2], f"Need uniform positive scale on {name}")
        parent = order.get(parents[i], -1)
        factor = scales[parent] if parent >= 0 else scale
        scales.append(number(factor*s[0], "accumulated scale"))
        require(scales[-1] > 0, "Scale underflow in hierarchy")
        p = vector(node.get("translation", [0]*3), 3, "bind translation")
        q = unit(vector(node.get("rotation", [0,0,0,1]), 4, "bind rotation"), name)
        order[i] = len(result)
        position = dict(zip("xyz", (number(x*factor,"scaled translation") for x in p)))
        result.append(dict(name=name, parent=parent, position=position, rotation=dict(zip("xyzw", q))))
    require(len(order) == len(nodes), "Cyclic glTF node graph")
    return result, order, scales


def safe_curve(control, depth=0):
    """Prove a quaternion cubic stays away from zero before normalization.

    Each component lies in the convex hull of its Bezier controls. Split
    only intervals whose hull box could still contain the origin.
    """
    for axis in zip(*control):
        if min(axis) > 1e-9 or max(axis) < -1e-9:
            return
    require(depth < 28, "Cubic quaternion can vanish between keys")
    left, right = [], []
    while control:
        left.append(control[0])
        right.append(control[-1])
        control = [tuple((a+b)*.5 for a,b in zip(u,v)) for u,v in zip(control,control[1:])]
    safe_curve(left, depth+1)
    safe_curve(right[::-1], depth+1)


def track(item, path, source, factor, base):
    curve = item.get("interpolation", "LINEAR")
    require(curve in ("STEP", "LINEAR", "CUBICSPLINE"), "Unsupported animation interpolation")
    times = [t for t, in source.array(item.get("input"), "SCALAR")]
    require(times[0] >= 0 and all(b > a for a,b in zip(times,times[1:])),
            "Key times must be nonnegative and strictly increasing")
    cubic = curve == "CUBICSPLINE"
    kind = "VEC4" if path == "rotation" else "VEC3"
    raw = source.array(item.get("output"),kind, len(times)*(3 if cubic else 1))
    if path == "rotation":
        for i in range(len(times)):
            j = 3*i+1 if cubic else i
            rotation = unit(raw[j], f"rotation key {i}")
            if not cubic:
                raw[j] = rotation
            elif i:
                dt = (times[i]-times[i-1])/3
                p,q = raw[j-3],raw[j]
                a = tuple(x+dt*v for x,v in zip(p,raw[j-2]))
                b = tuple(x-dt*v for x,v in zip(q,raw[j-1]))
                safe_curve([p,a,b,q])
    elif path == "scale":
        for j,v in enumerate(raw):
            expected = (0,0,0) if cubic and j%3 != 1 else base
            require(all(math.isclose(x,y,rel_tol=1e-6) for x,y in zip(v,expected)),
                    "A changing scale would stretch the rigid skeleton")
    else:
        raw = [tuple(number(v*factor,"scaled key") for v in row) for row in raw]
    return dict(curve=curve, times=times, values=[x for row in raw for x in row])


def load(file, animation=None, *, scale=1.0):
    """Return one immutable rule literal, parent first, in metres and seconds."""
    file = Path(file).resolve()
    require(number(scale,"import scale") > 0, "Expected a positive import scale")
    data, binary = document(file)
    nodes, order, scales = skeleton(data,scale)
    choices = sequence(data.get("animations"),"animations",256)
    actions = {}
    for i,value in enumerate(choices):
        item = record(value,"animation")
        key = item.get("name", f"animation_{i}")
        require(isinstance(key,str) and key and key not in actions,
                "Animation names must be distinct and nonempty")
        actions[key] = item
    if animation is None:
        require(len(choices)==1, "Choose one animation by name")
        animation = next(iter(actions))
    require(animation in actions, f"Missing animation {animation}")
    action = actions[animation]
    readers = AnimationData(file.parent,data,binary)
    channels = sequence(action.get("channels"), "channels", 3*len(nodes))
    samplers = sequence(action.get("samplers"), "samplers", len(channels))
    seen, used, duration = set(), set(), 0.
    for entry in channels:
        channel = record(entry, "animation channel")
        target = record(channel.get("target"), "animation target")
        path = target.get("path")
        require(path in ("translation","rotation","scale"), "Expected a rigid animation target")
        i = integer(target.get("node"), "target node")
        require(i in order, f"Missing target node {i}")
        require((i,path) not in seen, f"Duplicate {path} channel on node {i}")
        seen.add((i,path))
        node = nodes[order[i]]
        parent = node["parent"]
        factor = scales[parent] if parent >= 0 else scale
        base = data["nodes"][i].get("scale", [1]*3)
        ref = channel.get("sampler")
        sampler = record(index(samplers,ref,"sampler"),"sampler")
        used.add(ref)
        curve = track(sampler,path,readers,factor,base)
        duration = max(duration,curve["times"][-1])
        if path != "scale":
            node["orientation" if path=="rotation" else "translation"] = curve
    require(len(used)==len(samplers), "Unused animation sampler")
    require(duration > 0 and any(path!="scale" for _,path in seen),
            "Require a positive duration and a moving channel")
    return dict(name=animation, duration=duration, nodes=nodes)
