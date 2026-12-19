"""Fit two original outfits to existing 18-pivot actors.

The default fit preserves every engine state. Optional swinging cloth
introduces its own world state and keeps the original contact volumes.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from authoring import combat
from authoring.project import require

from .outfit import Outfit, NAMES

HERE = Path(__file__).resolve().parent
FOLDER = "wardrobe"
MANIFEST = "wardrobe.json"
MOUNTS = 20          # first mount ID above the actor's base
HANG = 70            # first hanging pivot of an outfit with sway
SPAN = 80            # IDs reserved from the base, pivots included
SWAY = "wardrobe_sway.ts"
POSE = """
process.stdout.write(JSON.stringify({block: humanoidBlock, bind: humanoidBind(), slots: humanoidSlots,
    suits: typeof sparringRig === "undefined" ? [] : sparringRig,
    guards: typeof sparringActor === "undefined" ? [] : sparringRig.map((_, i) => sparringActor(i).guard.surfaces ?? [])}))
"""


def designs():
    """Outfit builders by name, in the order they fit the sparring roster."""
    from . import warden, reeve
    return {"warden": warden, "reeve": reeve}


def rig(rules=None):
    """Read the canonical bind, lengths and weapon sockets from TypeScript."""
    names = list(combat.FILES)
    folder = Path(rules) if rules else None
    sources = []
    for name in names:
        local = folder/name if folder else None
        sources.append(local if local and local.is_file() else combat.ROOT/name)
    spar = folder/"sparring.ts" if folder else None
    if spar and spar.is_file():
        sources.append(spar)
    code = "\n".join(path.read_text() for path in sources)+POSE
    out = subprocess.run(["node", "--input-type=commonjs-typescript", "-"], input=code, text=True,
                         stdout=subprocess.PIPE, timeout=20, check=True).stdout
    return json.loads(out)


def build(folder, design, *, base, height, weapon, data=None, draft=False, occlusion=True, jobs=6, sway=False):
    """Generate one outfit into an art folder. Returns its world lines and a report.

    weapon gives the working metres of the hand equipment: edge, tip, radius,
    grip (second hand along the shaft, zero for one hand) and guard surfaces.
    """
    require(type(jobs) is int and 1 <= jobs <= 8, "Use 1 to 8 workers")
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = data or rig()
    module = designs()[design] if isinstance(design, str) else design
    require(type(base) is int and base > 0, "Use a positive integer actor ID")
    outfit = Outfit(module.NAME, module.TITLE, data, weapon, draft=draft, sway=sway)
    module.build(outfit)
    require(len(outfit.swings) <= SPAN-HANG, "Too many hanging pivots")
    atlases = outfit.bake(folder, jobs=jobs)
    size = height/data["block"]["height"]
    lines, meshes = outfit.write(folder, base, size, occlusion=occlusion, mounts=MOUNTS, hang=HANG)
    scaled = lambda v: [round(c*size, 6) for c in v]
    swings = [dict(id=base+HANG+k, parent=base+s["parent"],
                   anchor=scaled(tuple(a-b for a, b in zip(s["anchor"], outfit.c[s["parent"]]))),
                   length=round(s["length"]*size, 6), down=list(s["down"]), keep=list(s["keep"]) if s["keep"] else None,
                   stiffness=s["stiffness"], damping=s["damping"], limit=s["limit"], level=s["level"])
              for k, s in enumerate(outfit.swings)]
    return lines, dict(design=module.NAME, title=module.TITLE, base=base, height=height,
                       triangles=sum(m["triangles"] for m in meshes), meshes=meshes, atlases=atlases,
                       swings=swings)


def _turn(q, v):
    x, y, z, w = q
    tx, ty, tz = 2*(y*v[2]-z*v[1]), 2*(z*v[0]-x*v[2]), 2*(x*v[1]-y*v[0])
    return (v[0]+w*tx+y*tz-z*ty, v[1]+w*ty+z*tx-x*tz, v[2]+w*tz+x*ty-y*tx)


def _hanging(lines, swings):
    """World lines of the hanging pivots, each at rest on its parent's opening pose."""
    if not swings:
        return []
    field = {}
    keys = {f"{s['parent']}.{name}" for s in swings for name in ("position", "rotation")}
    for line in lines:
        words = line.split("#", 1)[0].split()
        if words and words[0] in keys:
            field[words[0]] = [float(word) for word in words[1:]]
    out = []
    for s in swings:
        at = field.get(f"{s['parent']}.position")
        q = field.get(f"{s['parent']}.rotation", [0., 0., 0., 1.])
        require(at and len(at) == 3 and len(q) == 4, f"Missing opening pose for pivot {s['parent']}")
        p = [a+b for a, b in zip(at, _turn(q, s["anchor"]))]
        number = lambda v: " ".join(f"{c:.10g}" for c in v)
        out += [f"value.ws{s['id']}_{name} 0" for name in ("on", "px", "py", "pz", "vx", "vy", "vz", "ax", "ay", "az")]
        out += [f"{s['id']}.body static", f"{s['id']}.shape ball .013", f"{s['id']}.collision off",
                f"{s['id']}.position {number(p)}", f"{s['id']}.rotation {number(q)}"]
    return out


def _target(directory):
    for name in ("combat.fragment", "scene.world"):
        if (directory/name).is_file():
            return directory/name
    raise ValueError(f"Expected combat.fragment or scene.world in {directory}")


def _moved(lines, base, to):
    """The drawing lines of one actor for a copy of it at another base ID."""
    own = lambda word: str(int(word)-base+to) if word.isdecimal() and base <= int(word) < base+SPAN else word
    out = []
    for line in lines:
        key, *words = line.split()
        number, _, field = key.partition(".")
        require(field in ("deform", "model", "mount"), f"Unexpected wardrobe line {line}")
        words = [words[0], *map(own, words[1:])] if field == "deform" else [own(words[0])] if field == "mount" else words
        out.append(" ".join([f"{own(number)}.{field}", *words]))
    return out


def dress(directory, *, outfits=None, copies=None, draft=False, occlusion=True, jobs=6, sway=False):
    """Replace the drawings of a generated combat directory with the wardrobe.

    With sway, cloth hangs from extra pivots that a rule of its own swings
    behind the body. They are bodies and values of the world, so the state
    hashes then differ from the undressed scene. Contacts and outcomes do not.

    directory holds combat.fragment or scene.world from scenes/combat/make.py
    with its rules. outfits maps an actor base ID to a design name. By default
    the two-handed actor wears the warden and the shield bearer the reeve.
    copies maps the base ID of a further fighter made by roster.instance to
    the roster actor it was copied from. It wears the same files.
    """
    directory = Path(directory)
    target = _target(directory)
    free = [directory/MANIFEST, directory/FOLDER]
    if sway:
        free.append(directory/"rules"/SWAY)
    for path in free:
        require(not path.exists() and not path.is_symlink(), f"Already present at {path}. Use a fresh directory.")
    require(not target.is_symlink(), f"Expected a local wardrobe target at {target}")
    # Keep a failed fit out of the game. Install only after every actor, its
    # copies and the optional rule have built successfully.
    with TemporaryDirectory(dir=directory, prefix=".fitting-") as tmp:
        stage = Path(tmp)
        reports = _prepare(directory, target, stage, outfits, copies, draft, occlusion, jobs, sway)
        staged = [p for p in free if (stage/p.name).exists()]
        installed = []
        try:
            for path in staged:
                require(not path.exists() and not path.is_symlink(), f"New file in the way at {path}")
                (stage/path.name).rename(path)
                installed.append(path)
            (stage/target.name).replace(target)
        except BaseException:
            for path in reversed(installed):
                path.rename(stage/path.name)
            raise
    return reports


def _prepare(directory, target, stage, outfits, copies, draft, occlusion, jobs, sway):
    data = rig(directory/"rules")
    require(data["suits"], "No sparring roster found in the rules")
    default = {suit["id"]: ("warden" if suit.get("grip") else "reeve") for suit in data["suits"]}
    chosen = {**default, **{int(k): v for k, v in (outfits or {}).items()}}
    text = target.read_bytes().decode("utf-8")
    lines = text.splitlines()
    art = stage/FOLDER
    added, reports = [], []
    copies = {int(k): int(v) for k, v in (copies or {}).items()}
    bases = {suit["id"] for suit in data["suits"]}
    require(chosen.keys() <= bases, "Unknown outfit actor. Dress a roster copy with copies={new: source}.")
    require(all(v in (None, "none", *designs()) for v in chosen.values()), "Unknown outfit design")
    require(all(v in bases and k not in bases and chosen.get(v) not in (None, "none") for k, v in copies.items()),
            "A copy names a dressed roster actor and has an ID of its own")
    for index, suit in enumerate(data["suits"]):
        base = suit["id"]
        if chosen.get(base) in (None, "none"):
            continue
        own = re.compile(rf"^({'|'.join(str(base+k) for k in range(SPAN))})\.(deform|model|mount)\s")
        taken = re.compile(rf"^({'|'.join(str(base+k) for k in range(18, SPAN))})\.")
        clash = [line for line in lines if taken.match(line)]
        require(not clash, f"IDs {base+18} to {base+SPAN-1} are in use: {clash[:1]}")
        weapon = dict(edge=suit["edge"], tip=suit["tip"], radius=suit["radius"], grip=suit.get("grip", 0),
                      guard=data["guards"][index] if not suit.get("grip") else [])
        fresh, report = build(art, chosen[base], base=base, height=suit["height"], weapon=weapon,
                              data=data, draft=draft, occlusion=occlusion, jobs=jobs, sway=sway)
        lines = [line for line in lines if not own.match(line)]
        added += fresh+_hanging(lines, report["swings"])
        reports.append(report)
        for to in sorted(k for k, v in copies.items() if v == base):
            span = re.compile(rf"^({'|'.join(str(to+k) for k in range(SPAN))})\.")
            mine = [line for line in lines if span.match(line)]
            require(any(line.startswith(f"{to}.position ") for line in mine), f"No fighter at {to}")
            require(not any(int(line.split(".")[0]) >= to+18 for line in mine), f"IDs {to+18} to {to+SPAN-1} are in use")
            lines = [line for line in lines if not (span.match(line) and line.split(".", 1)[1].split()[0]
                                                    in ("deform", "model", "mount"))]
            swings = [dict(s, id=s["id"]-base+to, parent=s["parent"]-base+to) for s in report["swings"]]
            added += _moved(fresh, base, to)+_hanging(lines, swings)
            reports.append(dict(report, base=to, copy=base, swings=swings,
                                meshes=[dict(m, id=m["id"]-base+to, pivot=m["pivot"]-base+to) for m in report["meshes"]]))
    require(reports, "No actor was dressed")
    complete = [k for k, line in enumerate(lines) if line.strip() == "world.complete"]
    at = complete[-1] if complete else len(lines)
    lines[at:at] = added
    output = ("\n".join(lines)+"\n").encode("utf-8")
    (stage/target.name).write_bytes(output)
    files = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(art.iterdir())}
    swings = [s for report in reports for s in report["swings"]]
    rules = {}
    if swings:
        code = (HERE/"sway.ts").read_text().replace("WARDROBE_SWINGS", json.dumps(swings, separators=(",", ":")))
        (stage/SWAY).write_bytes(code.encode("utf-8"))
        rules[SWAY] = hashlib.sha256(code.encode("utf-8")).hexdigest()
    (stage/MANIFEST).write_text(json.dumps(dict(target=target.name, original=text, added=added,
        outfits=reports, draft=draft, files=files, rules=list(rules), rule_hashes=rules,
        fitted=hashlib.sha256(output).hexdigest()), indent=1)+"\n")
    return reports


def undress(directory):
    """Restore the exact text recorded by dress and remove the wardrobe art."""
    directory = Path(directory)
    record = json.loads((directory/MANIFEST).read_text())
    require(record["target"] in ("combat.fragment", "scene.world"), "Unexpected wardrobe target")
    target = directory/record["target"]
    def unchanged(path, digest):
        require(path.is_file() and not path.is_symlink() and digest
                and hashlib.sha256(path.read_bytes()).hexdigest() == digest,
                f"Keep local edits at {path}. Restore the fitted version or regenerate in a fresh directory.")
    unchanged(target, record.get("fitted"))
    art = directory/FOLDER
    require(art.is_dir() and not art.is_symlink()
            and {p.name for p in art.iterdir()} == set(record["files"]), "Wardrobe file list changed")
    for name, digest in record["files"].items():
        unchanged(art/name, digest)
    rules = record.get("rules", [])
    require(rules in ([], [SWAY]), "Unexpected wardrobe rules")
    for name in rules:
        unchanged(directory/"rules"/name, record["rule_hashes"][name])
    target.write_bytes(record["original"].encode("utf-8"))
    for name in rules:
        (directory/"rules"/name).unlink()
    shutil.rmtree(directory/FOLDER)
    (directory/MANIFEST).unlink()
