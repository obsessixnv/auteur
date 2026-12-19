"""Repose and duplicate a contiguous set of combat pivots in a scene fragment."""
import math
from pathlib import Path
import re
import shutil

from authoring.combat import declarations
from authoring.project import require


def rules(folder):
    """Add combatInstance beside combat.ts, leaving roster decisions to the host."""
    folder = Path(folder)
    source = Path(__file__).with_name("roster.ts")
    target = folder / source.name
    require((folder / "combat.ts").is_file(), "Install combat first")
    require(not target.exists() and not target.is_symlink(), "Roster helper already present")
    shutil.copyfile(source, target)


def _posed(parts):
    out = {}
    for part in parts:
        owner = part["id"]
        require(type(owner) is int and 0 < owner < 2**53 and owner not in out,
                f"Expected a unique positive pivot ID, got {owner}")
        out[owner] = {}
        for key, axes in (("position", "xyz"), ("rotation", "xyzw")):
            vector = [part[key][k] for k in axes]
            require(all(type(x) in (float, int) and math.isfinite(x) for x in vector),
                    f"Malformed pose for {owner}")
            if key == "rotation":
                require(abs(sum(x*x for x in vector)-1) < .001, f"Bad rotation on {owner}")
            out[owner][key] = " ".join(f"{x:.10g}" for x in vector)
    require(out and max(out)-min(out)+1 == len(out), "Expected consecutive pivots")
    return out


def _rows(frame, source, pose, *, duplicate):
    """Change body IDs and joint references. Never change paths or coordinates by substitution."""
    base = min(pose)
    shift = base-source
    slots = set(range(source, source+len(pose)))
    keys, result = {}, []
    for line in frame.splitlines():
        key, _, arg = line.partition(" ")
        number, _, field = key.partition(".")
        if not number.isdecimal() or int(number) not in slots:
            if not duplicate:
                result.append(line)
            continue
        actor = int(number)
        owner = actor+shift
        fields = keys.setdefault(actor, {})
        require(field not in fields, f"Duplicate field {key}")
        fields[field] = arg
        if field in ("position", "rotation"):
            arg = pose[owner][field]
        elif field == "deform":
            path, *bones = arg.split()
            require(all(x.isdecimal() and int(x) in slots for x in bones),
                    f"External pivot in {key}. Place the fighter before fitting hanging cloth.")
            arg = " ".join([path, *(str(int(x)+shift) for x in bones)])
        elif duplicate:
            # Unknown references, including driven values and mounts, need
            # their own ownership policy. Refuse them instead of aliasing.
            require(field in ("model", "body", "shape", "collision", "colour", "roughness",
                              "metallic", "relief", "emission", "unlit", "masked"),
                    f"Cannot share {key} between combat instances")
        result.append(f"{owner}.{field} {arg}")
    require(set(keys) == slots, "Missing pivot from combat instance")
    for actor, fields in keys.items():
        require(fields.get("body") == "static" and fields.get("collision") == "off"
                and set(fields) >= {"position", "rotation", "shape"},
                f"Expected a static non-colliding pose pivot at {actor}")
    return "\n".join(result) + "\n"


def place(fragment, parts):
    """Set the authored initial pose to match a new spawn and its motion rig."""
    pose = _posed(parts)
    return _rows(fragment, min(pose), pose, duplicate=False)


def instance(fragment, source, parts):
    """Return additional rows, including independent combat and humanoid memory."""
    require(type(source) is int and 0 < source < 2**53, "Expected a positive source ID")
    pose = _posed(parts)
    used = {line.partition(" ")[0] for line in fragment.splitlines()}
    owners = {key.partition(".")[0] for key in used}
    require(not any(str(owner) in owners for owner in pose),
            "Fighter ID span overlaps existing fields")
    body = _rows(fragment, source, pose, duplicate=True)
    actor = min(pose)
    require(not any(key.startswith(f"value.cb{actor}_") or
                    re.fullmatch(rf"value\.cb[0-9]+_hit{actor}", key) for key in used),
            "Fighter state already present")
    # A strike records its last hit separately for each opponent. Include
    # old -> new as well as new -> old, even if a team starts out friendly.
    prior = sorted(int(m[1]) for key in used if (m := re.fullmatch(r"value\.cb([0-9]+)_ready", key)))
    state = declarations([*prior, actor]).splitlines()
    return body + "".join(line + "\n" for line in state if line.partition(" ")[0] not in used)
