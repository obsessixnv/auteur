"""Optional local reuse of validated meshes and generated maps.

Each entry is a single atomically replaced file. Its index is plain JSON.
Output names are derived from the requested channels or stable IDs. A bad
checksum, a truncated entry or a missing entry takes the ordinary build path.
"""

from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
import zlib


def _bytes(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False).encode()


def dependencies(assembly, drawing):
    """Select the part of the drawing that can affect this assembly.

    A stock is always addressed by name, including mortar, ribs, nested
    finishes and swap keys. Collect all strings conservatively so a new
    operation doesn't need its own special case. Follow 'use' through
    definitions without expanding repeats. Validation stays in the builder.
    """
    definitions = drawing.get("definitions", {})
    stack = [assembly]
    expanded, names, seen = set(), set(), set()
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            names.add(item)
        elif isinstance(item, (dict, list, tuple)) and id(item) not in seen:
            seen.add(id(item))
            if isinstance(item, dict):
                key = item.get("use")
                if isinstance(key, str) and key in definitions and key not in expanded:
                    expanded.add(key)
                    stack.append(definitions[key])
                stack.extend(item.keys())
                stack.extend(item.values())
            else:
                stack.extend(item)

    # Keep declaration order. It determines the order of mesh flushes.
    return [{k: v for k, v in definitions.items() if k in expanded},
            {k: v for k, v in drawing["materials"].items() if k in names}]


# A generated tile is a function of its material, seed and paint code.
# Geometry, lighting and navigation change independently. Include every new
# module in both keys until its role is clear. In particular paving supplies
# both the mesh operator and the flagstone painter.
# __init__ only re-exports public names. Changing the inspection API
# leaves the art producers and their on-disk representations intact.
_OUTSIDE_ENTRIES = {"__init__", "__main__", "attachments", "compare", "pick", "picture_tests", "sky"}
# A painter listed here is used exclusively by the material of the same
# name. It must not supply geometry or code shared with another painter.
_PAINTERS = {"heartwood"}
_EXCLUDE = {
    "assembly": _OUTSIDE_ENTRIES | {"deposits", "glazing_atlas"},
    "surface": _OUTSIDE_ENTRIES | {"clearance", "cleft", "details", "fieldstone", "mesh", "navigation",
                          "probes", "project", "scour", "shapes", "support", "wash"},
}


class Store:
    def __init__(self, path, output):
        self.path = Path(path).resolve()
        if self.path.is_relative_to(output.resolve()):
            raise ValueError("use a cache outside the requested output")
        self.path.mkdir(exist_ok=True, parents=True)
        runtime = _bytes([sys.version, platform.platform(), zlib.ZLIB_RUNTIME_VERSION])
        versions = {kind: sha256(runtime) for kind in _EXCLUDE}
        self.painters = {}
        for source in sorted(Path(__file__).parent.glob("*.py")):
            if source.name.startswith("test_"):
                continue
            content = sha256(source.read_bytes()).digest()
            if source.stem in _PAINTERS:
                self.painters[source.stem] = content.hex()
                continue
            for kind, version in versions.items():
                if source.stem not in _EXCLUDE[kind]:
                    version.update(source.name.encode())
                    version.update(content)
        self.versions = {kind: version.digest() for kind, version in versions.items()}

    def surface(self, key, seed, spec):
        settings = [key, seed, vars(spec)]
        if spec.kind in _PAINTERS:
            settings.append(self.painters[spec.kind])
        return self.file("surface", settings)

    def file(self, kind, settings):
        # Keep insertion order. It determines the order of mesh flushes.
        # Only cache JSON-shaped drawings. Path objects in supplied maps,
        # for example, still take the normal geometry path.
        try:
            digest = sha256(self.versions[kind] + _bytes(settings)).hexdigest()
        except (ValueError, TypeError):
            return None
        return self.path/f"{kind}-{digest}"


def _digest(key):
    return sha256(key.name.encode())


def _names(data):
    for model in data["models"]:
        n = model["id"]
        if type(n) is not int or not 1 <= n < 2**32:
            raise ValueError("invalid cached mesh ID")
        for ext in ("gltf", "recipe", "bin"):
            yield f"mesh_{n}.{ext}"


def load(key, art, names=None):
    if key is None:
        return None
    try:
        blob = key.read_bytes()
        digest = _digest(key)
        digest.update(memoryview(blob)[32:])
        if digest.digest() != blob[:32]:
            return None
        stop = blob.index(b"\n", 32)
        data, lengths = json.loads(blob[32:stop])
        sequence = list(_names(data)) if names is None else names
        start = stop+1
        if (len(sequence) != len(lengths) or
                not all(type(n) is int and n > 0 for n in lengths) or
                sum(lengths) != len(blob)-start):
            return None
    except (OSError, KeyError, TypeError, ValueError):
        return None
    for name, length in zip(sequence, lengths, strict=True):
        (art/name).write_bytes(memoryview(blob)[start:start+length])
        start += length
    return data


def save(key, art, data, names=None):
    if key is None:
        return
    paths = [art/name for name in (_names(data) if names is None else names)]
    header = _bytes([data, [file.stat().st_size for file in paths]]) + b"\n"
    digest = _digest(key)
    digest.update(header)
    with TemporaryDirectory(dir=key.parent, prefix=".baking-") as work:
        staging = Path(work)/"entry"
        with staging.open("wb") as target:
            target.write(bytes(32))
            target.write(header)
            for file in paths:
                raw = file.read_bytes()
                digest.update(raw)
                target.write(raw)
            target.seek(0)
            target.write(digest.digest())
        staging.replace(key)
