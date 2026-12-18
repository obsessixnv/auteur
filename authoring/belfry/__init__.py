"""Generate a local bronze bell assembly with a deterministic strike rule."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .. import architecture
from ..architecture.space import count, vector
from ..project import destination
from .craft import drawing
from .dimensions import PIN, PULL, WHEEL, WHEEL_X, mechanism
from .foundry import burnish
from .toll import sound


def _xyz(p):
    return " ".join(f"{n:.10g}" for n in p)


def _controls(part):
    # The clapper pin is carried by the yoke while the clapper has its own pitch.
    return {
        "frame": (),
        "shell": ("rotate x belfry_angle",),
        "clapper": (f"position 0 {-PIN} 0", "slide y belfry_y z belfry_z", "rotate x belfry_hammer"),
        "line": (f"position {WHEEL_X} 0 {WHEEL}", f"span {part} {_xyz(PULL)}", "end_slide -y belfry_drop"),
        "grip": (f"position {_xyz(PULL)}", "slide -y belfry_drop"),
    }


def _fragment(models, anchor, base):
    for key in ("toll","angle","speed","hammer","rate","pull","latch","y","z","drop"):
        yield f"value.belfry_{key} 0"
    yield "sound.belfry_toll belfry/toll.wav"
    yield f"{base}.body static"
    yield f"{base}.shape ball .01"
    yield f"{base}.collision off"
    yield f"{base}.position {_xyz(anchor)}"
    controls = _controls(base)
    for model in models:
        key, name = model["id"], model["assembly"]
        if key != base:
            yield f"{key}.mount {base}"
        for option in controls[name]:
            yield f"{key}.{option}"
        yield f"{key}.model {model['model']}"


def build(out, *, anchor=(0,0,0), base=21000, seed=725, resolution=1024, jobs=1):
    """Emit belfry.fragment, belfry/, rules/belfry.ts and a geometry report into a new folder."""
    anchor = vector(anchor, low=-9995, high=9995)
    count(seed, 0, 2**64-1)
    count(base, 1, 2**32-1000)
    count(jobs, 1, 8)
    if count(resolution, 16, 2048) & (resolution-1):
        raise ValueError("Use a power of two for the casting resolution")
    doc = drawing(anchor, base, seed)
    with destination(Path(out)) as dest:
        with TemporaryDirectory(dir=dest) as tmp:
            root = Path(tmp)
            doc["materials"]["cast"] = burnish(root, seed, resolution)
            report = architecture.build(doc, root/"stage", root=root, jobs=jobs, resolution=resolution)
            (root/"stage"/"belfry").rename(dest/"belfry")
        sound(dest/"belfry"/"toll.wav", seed)
        lines = list(_fragment(report["models"], anchor, base))
        (dest/"belfry.fragment").write_text("\n".join(lines)+"\n", encoding="utf-8")
        rules = dest/"rules"
        rules.mkdir()
        stock = dict(mechanism(), anchor=base)
        script = Path(__file__).with_name("ringing.ts").read_text(encoding="utf-8")
        (rules/"belfry.ts").write_text("const belfryStock = "+json.dumps(stock)+"\n\n"+script,
                                      encoding="utf-8")
        report.update(mechanism=stock, anchor=anchor, controls=_controls(base))
        (dest/"report.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n",
                                        encoding="utf-8")
    return report
