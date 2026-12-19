"""Layer stationary model fragments onto an existing world without adding bodies."""
from math import isfinite
from pathlib import Path
import re
from struct import Struct

from .. import skyline

__all__ = ["attach"]

_FINISH = ("model", "colour", "light", "emission", "unlit", "flow", "relief", "additive")
_FLOAT = Struct("<f")


def _text(source):
    if isinstance(source, Path):
        return source.read_text(encoding="utf-8")
    if not isinstance(source, str):
        raise ValueError("Supply world or fragment text, or a Path to it")
    return source


def _identity(word):
    if not re.fullmatch(r"\+?[0-9]+", word) or int(word) >= 2**64:
        raise ValueError(f"Invalid stable ID {word!r}")
    return int(word)


def _records(text, source):
    groups = {}
    for line, raw in enumerate(text.splitlines(), 1):
        terms = raw.partition("#")[0].strip().split(None, 1)
        if not terms:
            continue
        key = terms[0]
        owner, _, field = key.partition(".")
        if not field or len(terms) != 2 or key == "world.complete":
            raise ValueError(f"{source} line {line} needs an owner.field and value, got {key}")
        if owner not in ("world", "sound", "value"):
            owner = _identity(owner)
        fields = groups.setdefault(owner, {})
        if field in fields:
            raise ValueError(f"{source} line {line} repeats {owner}.{field}")
        fields[field] = terms[1]
    return groups


def _f32(value, key):
    # Match the engine's precision before translating between parent frames.
    try:
        n, = _FLOAT.unpack(_FLOAT.pack(float(value)))
    except (ValueError, OverflowError):
        raise ValueError(f"{key} needs finite numbers") from None
    if not isfinite(n) or (isinstance(value, str) and ("_" in value or not value.isascii())):
        raise ValueError(f"{key} needs finite numbers")
    return n


def _position(identity, fields):
    words = fields.get("position", "0 0 0").split()
    if len(words) != 3:
        raise ValueError(f"{identity}.position needs three coordinates")
    return tuple(_f32(w, f"{identity}.position") for w in words)


def _static(identity, fields, *, host=False):
    if fields.get("body") != "static" or "driven" in fields:
        raise ValueError(f"Expected an undriven static body at ID {identity}")
    if "rotation" in fields:
        q = tuple(_f32(w, f"{identity}.rotation") for w in fields["rotation"].split())
        if q not in ((0, 0, 0, 1), (0, 0, 0, -1)):
            raise ValueError(f"{identity}.rotation must be the identity")
    if not host and fields.get("collision") != "off":
        raise ValueError(f"Scenery needs explicit {identity}.collision off")
    # 'fit' changes the model origin. It is safe only on the unchanged host.
    shape = fields.get("shape", "").split()
    if host and shape == ["fit"]:
        return
    sizes = {"ball": 1, "box": 3, "capsule": 2}
    if (not shape or sizes.get(shape[0]) != len(shape)-1
            or any(_f32(n, f"{identity}.shape") <= 0 for n in shape[1:])):
        raise ValueError(f"{identity}.shape needs an explicit primitive")


def _mounts(models, parent, origin):
    # Resolve all roots first. A fragment mount can precede its own body.
    roots = {}
    for identity, fields in models.items():
        if "model" not in fields:
            raise ValueError(f"Scenery needs {identity}.model")
        if "body" in fields:
            _static(identity, fields)
            roots[identity] = _position(identity, fields)
            allowed = {"body", "shape", "collision", "rotation"}
        else:
            allowed = {"mount"}
        extra = fields.keys() - allowed - {"position", *_FINISH}
        if extra:
            raise ValueError(f"Unsupported scenery field {identity}.{min(extra)}")

    for identity, fields in models.items():
        key = f"{identity}.position"
        if identity in roots:
            position = roots[identity]
        else:
            if "mount" not in fields or (root := _identity(fields["mount"])) not in roots:
                raise ValueError(f"{identity}.mount needs a static body in this fragment")
            local = _position(identity, fields)
            position = tuple(_f32(x+y, key) for x, y in zip(roots[root], local))
        offset = [_f32(x-y, key) for x, y in zip(position, origin)]
        if any(abs(_f32(y+d, key)-x) > .001 for x, y, d in zip(position, origin, offset)):
            raise ValueError(f"{key} would shift by over 1 mm. Choose a closer parent")
        yield f"{identity}.mount {parent}"
        yield f"{key} " + " ".join(f"{n:.10g}" for n in offset)
        for field in _FINISH:
            if field in fields:
                yield f"{identity}.{field} {fields[field]}"


def attach(world: str | Path, fragment: str | Path, *, parent: int,
           replace_horizon: bool = False) -> str:
    """Return a complete world with a skyline or architecture fragment mounted.

    Choose an existing static body that stays fixed. Its orientation and those
    of the fragment roots must be identity. Keep the host sky unless explicitly
    replacing it. The caller stages the referenced assets beside the new world.
    """
    if type(parent) is not int or not 0 <= parent < 2**64:
        raise ValueError("parent must be a stable ID")
    if type(replace_horizon) is not bool:
        raise ValueError("replace_horizon must be a boolean")
    text = _text(world)
    body, _, end = text.rstrip().rpartition("\n")
    if end.strip() != "world.complete":
        raise ValueError("Expected world.complete at the end of the source world")
    host = _records(body, "World")
    _static(parent, host.get(parent, {}), host=True)
    models = _records(_text(fragment), "Fragment")
    settings = models.pop("world", {})
    horizon = settings.pop("horizon", None)
    if settings:
        raise ValueError(f"Unsupported scenery field world.{min(settings)}")
    if not models or any(type(owner) is not int for owner in models):
        raise ValueError("Supply a fragment of static models without values or sounds")
    duplicate = host.keys() & models.keys()
    if duplicate:
        raise ValueError(f"Scenery ID {min(duplicate)} is already in use")
    mounts = "\n".join(_mounts(models, parent, _position(parent, host[parent])))
    if replace_horizon:
        if horizon is None:
            raise ValueError("Replacing the sky requires world.horizon in the fragment")
        return skyline.merge(text, f"world.horizon {horizon}\n{mounts}\n")
    return body + "\n" + mounts + "\n" + text[len(body)+1:]
