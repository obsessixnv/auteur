"""Compile a checked architectural drawing into local native Auteur assets."""

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from . import cache as reuse
from .attachments import attachments
from .details import DETAILS
from .glazing import glazing
from .materials import Material, image_name, paint
from .mesh import Stock, Surface
from .probes import probes
from .shapes import Cut, OPERATORS as SOLIDS, arch_station
from .space import ZERO, Frame, count, fields, label, mul, scalar, seed_for, vector
from .wash import Recess, brushes


OPERATORS = SOLIDS | DETAILS | {"glazing": glazing}


def _unique(entries):
    doc = dict(entries)
    if len(doc) != len(entries):
        raise ValueError("duplicate key in architecture JSON")
    return doc


def read(path):
    """Read versioned architectural JSON. Refuse ambiguous repeated object keys."""
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_unique)


def _line(values):
    return " ".join(f"{n:.10g}" for n in values)


def _position(value):
    return vector(value, low=-10_000, high=10_000)


def _lights(doc):
    rgb = [(0, 1)]*3
    ranges = {
        "sun": [(-1, 1)]*3 + rgb + [(0, 200_000)],
        "ambient": rgb+[(0, 200_000)],
        "skylight": [(0, 10)],
        "fog": rgb+[(0, 10)],
        "mist": rgb+[(.0001, .5), (-10_000, 10_000), (.1, 120), (-20, 20), (-20, 20)],
        "halos": [(.01, 4)],
        "clarity": [(0, 1)]*2,
    }
    fields(doc, (), [*ranges, "reflections"])
    for key, bounds in ranges.items():
        if key not in doc:
            continue
        values = [doc[key]] if len(bounds) == 1 else doc[key]
        if not isinstance(values, (list, tuple)) or len(values) != len(bounds):
            raise ValueError(f"{key} needs {len(bounds)} values")
        for value, (low, high) in zip(values, bounds):
            scalar(value, low, high)
        if key == "sun" and max(map(abs, values[:3])) < .00001:
            raise ValueError("sun needs a direction")
        yield f"world.{key} {_line(values)}"
    if type(doc.get("reflections", False)) is not bool:
        raise ValueError("reflections must be a boolean")
    if doc.get("reflections"):
        yield "world.reflections on"


def mist_volumes(volumes):
    """Emit a native fragment for a group of lit ellipsoids."""
    if not isinstance(volumes, (list, tuple)) or len(volumes)>16:
        raise ValueError("use a list of up to 16 mist volumes")
    lines, identities = [], set()
    for volume in volumes:
        fields(volume, ("id", "at", "colour", "density", "radiance", "size"))
        identity = count(volume["id"], 1, 2**32-1)
        if identity in identities:
            raise ValueError(f"overlapping stable ID {identity}")
        identities.add(identity)
        at = _position(volume["at"])
        colour = vector(volume["colour"], low=0, high=1)
        density = scalar(volume["density"], .0001, 8)
        radiance = scalar(volume["radiance"], 0, 16)
        size = vector(volume["size"], low=.02, high=240)
        lines.append(f"{identity}.mist_volume {_line((*colour,density,radiance,*size))}\n")
        lines.append(f"{identity}.position {_line(at)}\n")
    return "".join(lines)


def _body(identity, at, size=None):
    yield f"{identity}.body static"
    yield f"{identity}.position {_line(at)}"
    if size is not None:
        yield f"{identity}.shape box {_line(vector(size, low=.001))}"
    else:
        yield f"{identity}.shape ball .01"
        yield f"{identity}.collision off"


def _expand(state, count):
    state["items"] += count
    if state["items"] > 100_000:
        raise ValueError("drawing exceeds 100,000 expanded items")


def _run_items(items, parent, frame, inherited, stocks, drawing, blockout, state, chain=()):
    if not isinstance(items, (list, tuple)) or not items:
        raise ValueError(f"{parent} needs at least one item")
    if len(chain) > 16:
        raise ValueError(f"{parent} exceeds 16 levels of nesting")
    names = set()
    for pos, entry in enumerate(items):
        if not isinstance(entry, dict):
            raise ValueError(f"{parent}[{pos}] expected an item")
        args = dict(entry)
        kind = [key for key in ("op", "use", "items") if key in args]
        if len(kind) != 1:
            raise ValueError(f"{parent}[{pos}] needs exactly one of op, use, items")
        name = label(args.pop("name", f"item_{pos}"))
        if name in names:
            raise ValueError(f"{parent} repeats the item name {name}")
        names.add(name)
        path = f"{parent}/{name}"
        material = label(args.pop("material", inherited))
        if material not in stocks:
            raise ValueError(f"{path} unknown material {material}")
        when = args.pop("when", "both")
        if when not in ("both", "blockout", "finish"):
            raise ValueError(f"{path} unknown detail level {when!r}")
        if when != "both" and (when == "finish") == blockout:
            continue
        repeat = args.pop("repeat", {"count": 1})
        fields(repeat, ("count",), ("step", "turn", "arch"))
        if "arch" in repeat and ("step" in repeat or "turn" in repeat):
            raise ValueError(f"{path} choose arch or step and turn")
        copies = count(repeat["count"], 1, 512)
        step = vector(repeat.get("step", ZERO))
        turn = vector(repeat.get("turn", ZERO), low=-360, high=360)
        at = vector(args.pop("at", ZERO))
        rotation = vector(args.pop("rotate", ZERO), low=-360, high=360)
        kind = kind[0]
        action = args.pop(kind)
        if kind != "items":
            label(action)
        if kind != "op":
            # The repeat lives above the scaled group. Its station and
            # anchor remain in parent units, as with a rotated assembly.
            scale = scalar(args.pop("scale", 1.), .01, 100.)
            if not .01 <= frame.scale * scale <= 100.:
                raise ValueError(f"{path} combined group scale must be in [0.01, 100]")
        if kind != "op" and args:
            raise ValueError(f"{path} unknown group fields {sorted(args)}")
        for i in range(copies):
            _expand(state, 1)
            here = path if copies == 1 else f"{path}[{i}]"
            if "arch" in repeat:
                station = arch_station(frame, repeat["arch"], i, copies)
            else:
                station = frame.local(mul(step, i), mul(turn, i))
            placement = station.local(at, rotation)
            if kind == "op":
                fn = OPERATORS.get(action)
                if fn is None:
                    raise ValueError(f"{here} unknown operation {action!r}")
                rng = Random(seed_for(drawing["seed"], here))
                face = Surface(stocks[material], here, placement, (rng.random(), rng.random()))
                try:
                    fn(Cut(face, rng, not blockout, stocks), **args)
                except (TypeError, ArithmeticError, ValueError) as err:
                    raise ValueError(f"{here} {action} failed, {err}") from err
            else:
                if scale != 1.:
                    placement = replace(placement, scale=placement.scale * scale)
                if kind == "use":
                    if action in chain:
                        raise ValueError(f"{here} recursive definition {action!r}")
                    nested = drawing.get("definitions", {}).get(action)
                    if nested is None:
                        raise ValueError(f"{here} unknown definition {action!r}")
                else:
                    nested = action
                _run_items(nested, here, placement, material, stocks, drawing, blockout, state,
                           chain + (action if kind == "use" else None,))


def _build(drawing, dest, root, blockout, resolution, jobs, store):
    fields(drawing, ("version", "name", "seed", "materials", "assemblies"),
           ("definitions", "lights", "views", "probes", "budget", "lamps", "mist_volumes",
            "sky", "navigation", "attachments"))
    count(drawing["version"], 1, 1)
    name = label(drawing["name"])
    seed = count(drawing["seed"], 0, 2**64-1)
    budget = count(drawing.get("budget", 1_000_000), 1, 5_000_000)
    if resolution is not None and count(resolution, 16, 2048) & (resolution-1):
        raise ValueError("resolution cap must be a power of two")
    for key in ("materials", "definitions"):
        if not isinstance(drawing.get(key, {}), dict):
            raise ValueError(f"{key} must be an object")
    for key in ("assemblies", "views", "lamps", "probes", "attachments"):
        if not isinstance(drawing.get(key, ()), (list, tuple)):
            raise ValueError(f"{key} must be an array")
    for key, items in drawing.get("definitions", {}).items():
        label(key)
        if not isinstance(items, (list, tuple)) or not items:
            raise ValueError(f"definition {key} needs at least one item")
    specs = {}
    slots = set()
    for key, values in drawing["materials"].items():
        label(key)
        try:
            spec = Material(**values)
        except (ValueError, TypeError) as err:
            raise ValueError(f"material {key} failed, {err}") from err
        if spec.slot in slots:
            raise ValueError(f"material {key} repeats slot {spec.slot}")
        slots.add(spec.slot)
        if blockout:
            spec = replace(spec, kind="stone" if spec.kind == "maps" else spec.kind, maps=None,
                           resolution=16, relief=False, depth=0)
        elif resolution is not None and spec.kind != "maps":
            spec = replace(spec, resolution=min(spec.resolution, resolution))
        specs[key] = spec
    art = dest/name
    art.mkdir()
    lines = list(_lights(drawing.get("lights", {})))
    if "sky" in drawing and "sun" not in drawing.get("lights", {}):
        raise ValueError("the sky needs lights.sun")
    rays = probes(drawing.get("probes", ()))
    joints = attachments(drawing.get("attachments", ()))
    inspect = {}
    for check in joints:
        for assembly in check.groups:
            inspect.setdefault(assembly, []).append(check)
    route = None
    if "navigation" in drawing:
        from .navigation import Navigation
        route = Navigation(drawing, specs)
    models = []
    state = dict(items=0, triangles=0)
    ids, groups, used = set(), set(), set()

    def account(group, material, triangles):
        used.add(material)
        state["triangles"] += triangles
        if state["triangles"] > budget:
            raise ValueError(f"{group} exceeds drawing budget of {budget} triangles")

    def reserve(key):
        identity = count(key, 1, 2**32-1)
        if identity in ids:
            raise ValueError(f"overlapping stable ID {identity}")
        ids.add(identity)
        return identity

    def emit(batch, spec, group, at, box=None, pose=None, washes=(), recess=None):
        identity = reserve(batch.identity)
        account(group, batch.material, len(batch.indices)//3)
        images = [image_name(batch.material, kind) for kind in spec.channels()]
        report = batch.write(art, seed, spec, images, washes, assembly=group, recess=recess)
        frame = pose.frame if pose is not None else None
        if pose is None:
            for check in inspect.get(group, ()):
                check.inspect(batch, at)
        for ray in rays:
            ray.inspect(batch, at, report["bounds"], frame)
        if route:
            route.inspect(batch, group, at, report["bounds"], box, frame)
        models.append(dict(report, at=at))
        lines.extend(_body(identity, at, box))
        if pose is not None:
            models[-1]["rotation"] = pose.rotation
            lines.append(f"{identity}.rotation {_line(pose.rotation)}")
        lines.append(f"{identity}.model {report['model']}")
        if spec.relief:
            lines.append(f"{identity}.relief {spec.depth/spec.span:.10g}")
        if any(spec.emission):
            lines.append(f"{identity}.emission {_line(spec.emission)}")

    engine_version = None
    for assembly in drawing["assemblies"]:
        fields(assembly, ("name", "id", "material", "items"),
               ("at", "box", "rotate", "finishes", "washes", "recess"))
        recess = Recess.read(assembly["recess"], specs) if "recess" in assembly else None
        group = label(assembly["name"])
        if group in groups:
            raise ValueError(f"duplicate assembly {group}")
        groups.add(group)
        at = _position(assembly.get("at", ZERO))
        rotation = vector(assembly.get("rotate", ZERO), low=-360, high=360)
        base = count(assembly["id"], 1, 2**32-1)
        default = label(assembly["material"])
        if default not in specs:
            raise ValueError(f"{group} unknown material {default}")
        if "box" in assembly and specs[default].slot != 0:
            raise ValueError(f"{group} box needs default material in slot 0")
        before = len(models)
        previous, start = state["items"], len(lines)
        entry = None
        # Spatial checks consume vertices. An attachment check needs only
        # its named assemblies. All checks can reuse generated PBR maps.
        if store and not rays and not route and group not in inspect:
            key = [name, seed, blockout, assembly, reuse.dependencies(assembly, drawing), resolution]
            if recess:
                engine_version = engine_version or Recess.version()
                key.append(engine_version)
            entry = store.file("assembly", key)
            saved = reuse.load(entry, art)
            if saved is not None:
                _expand(state, saved["items"])
                for model in saved["models"]:
                    reserve(model["id"])
                    account(group, model["material"], model["triangles"])
                    models.append(dict(model, at=at))
                lines.extend(saved["lines"])
                continue

        washes = brushes(assembly.get("washes", ()), specs)

        pending = []

        def write(batch, spec):
            box = assembly.get("box") if batch.identity == base else None
            if recess:
                # A finished batch can still shelter any of the later ones.
                batch.lookup.clear()
                pending.append((batch, spec))
            else:
                emit(batch, spec, group, at, box, washes=washes)

        # A local material substitution keeps the original slot, including
        # the body used for contact if this is the assembly's first model.
        swaps = assembly.get("finishes", {})
        if not isinstance(swaps, dict) or any(
                label(k) not in specs or label(v) not in specs for k, v in swaps.items()):
            raise ValueError(f"{group} finishes must map material names to material names")
        stocks = {key: Stock(base, key, spec, write) for key, spec in specs.items()}
        for key, finish in swaps.items():
            spec = replace(specs[finish], slot=specs[key].slot)
            stocks[key] = Stock(base, finish, spec, write)
        _run_items(assembly["items"], group, Frame().local(rotate=rotation), default,
                   stocks, drawing, blockout, state)
        for stock in stocks.values():
            stock.finish()
        if recess:
            weights = recess.measure(pending, jobs)
            for batch, spec in pending:
                box = assembly.get("box") if batch.identity == base else None
                emit(batch, spec, group, at, box, washes=washes, recess=weights.get(batch.identity))
        if "box" in assembly and not any(m["id"] == base for m in models[before:]):
            raise ValueError(f"{group} box needs geometry in the base material")
        if entry:
            reuse.save(entry, art, dict(items=state["items"]-previous, models=models[before:],
                                        lines=lines[start:]))
    connected = [check.verify({m["assembly"] for m in models}) for check in joints]
    if route:
        for batch, spec, pose in route.render(groups, blockout):
            state["items"] += 1
            emit(batch, spec, pose.name, pose.frame.at, pose.size, pose)
        route.export(dest)
    if not models:
        raise ValueError("no geometry emitted")
    evidence = [ray.verify() for ray in rays]
    for lamp in drawing.get("lamps", ()):
        fields(lamp, ("id", "at", "colour", "lumens", "range"))
        identity = reserve(lamp["id"])
        lines.extend(_body(identity, _position(lamp["at"])))
        colour = vector(lamp["colour"], low=0, high=1)
        power = scalar(lamp["lumens"], 0, 200_000)
        reach = scalar(lamp["range"], .01, 1000)
        lines.append(f"{identity}.light {_line((*colour, power, reach))}")
        lines.append(f"{identity}.emission {_line(mul(colour, 18))}")
    volumes = drawing.get("mist_volumes", ())
    lines.extend(mist_volumes(volumes).splitlines())
    for volume in volumes:
        reserve(volume["id"])
    cameras = []
    for view in drawing.get("views", ()):
        fields(view, ("id", "at", "target", "fov"))
        identity = reserve(view["id"])
        at, target = _position(view["at"]), _position(view["target"])
        if at == target:
            raise ValueError(f"{identity} coincident eye and target")
        cameras.extend([f"{identity}.view {scalar(view['fov'], 1, 170):.10g}",
                        f"{identity}.position {_line(at)}", f"{identity}.target {_line(target)}"])
    tasks, save = [], []
    for key in sorted(used):
        spec, tile_seed = specs[key], seed_for(seed, key)
        if store and spec.kind != "maps" and not blockout:
            tile = store.surface(key, tile_seed, spec)
            files = [image_name(key, channel) for channel in (*spec.channels(), "height")]
            if reuse.load(tile, art, files) is not None:
                continue
            save.append((tile, files))
        tasks.append((art, key, spec, tile_seed, root, blockout))
    if jobs == 1:
        for args in tasks:
            paint(*args)
    elif tasks:
        with ProcessPoolExecutor(max_workers=min(len(tasks), jobs)) as pool:
            # Keep a large late-named tile from becoming the only job
            # left. At equal resolution, start the detailed flags first.
            def priority(i):
                spec = tasks[i][2]
                return spec.resolution, spec.kind == "flagstone"

            order = sorted(range(len(tasks)), key=priority, reverse=True)
            pending = {i: pool.submit(paint, *tasks[i]) for i in order}
            # Preserve the serial order of any errors reported to the artist.
            for i in range(len(tasks)):
                pending[i].result()
    for tile, files in save:
        reuse.save(tile, art, {}, files)
    if "sky" in drawing:
        from .sky import sky
        sky(art, drawing["sky"], drawing["lights"]["sun"], seed)
        lines.append(f"world.horizon {name}/sky.png 360 .5 0")
    fragment = "\n".join(lines)+"\n"
    (dest/f"{name}.fragment").write_text(fragment, encoding="utf-8")
    (dest/"scene.world").write_text(fragment+"\n".join([*cameras, "world.complete", ""]),
                                    encoding="utf-8")
    report = dict(name=name, seed=seed, blockout=blockout, budget=budget, models=models,
                  surfaces={key: dict(span=specs[key].span, resolution=specs[key].resolution,
                                      relief=specs[key].relief) for key in sorted(used)},
                  probes=evidence, **state)
    if connected:
        report["attachments"] = connected
    (dest/"report.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n",
                                    encoding="utf-8")
    return report


def build(source, out, *, root=None, blockout=False, resolution=None, jobs=1, cache=None):
    """Build into a fresh directory, publishing only a complete result.

    Source can be a JSON path or an equivalent dictionary. In the latter case,
    root sets the directory relative to which supplied maps are read.
    Pass a separate writable cache directory to reuse validated assemblies
    and generated maps. Omit it for an independent build.
    """
    if not isinstance(source, dict):
        path = Path(source)
        source = read(path)
        root = path.parent
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"output already exists, choose a fresh directory for {out}")
    count(jobs, 1, 8)
    if type(blockout) is not bool:
        raise ValueError("blockout must be a boolean")
    out.parent.mkdir(parents=True, exist_ok=True)
    store = reuse.Store(cache, out) if cache is not None else None
    with TemporaryDirectory(dir=out.parent, prefix=".architecture-") as work:
        dest = Path(work)/"build"
        dest.mkdir()
        result = _build(source, dest, Path(root or "."), blockout, resolution, jobs, store)
        if out.exists() or out.is_symlink():
            raise FileExistsError(f"output appeared during build at {out}")
        dest.rename(out)
    return result
