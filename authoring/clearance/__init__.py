"""Install or check a read-only surface mask beside a game's rules."""
from pathlib import Path
import subprocess

from authoring import project

SOURCE = Path(__file__).with_name("clearance.ts")


def bake(world, rules, *, include, minimum, maximum, cell, check=False, engine=None):
    """Use increasing ID ranges and metric bounds, such as include='500:599,810'."""
    engine = Path(engine or project.ENGINE)
    project.require_engine(engine)
    rules = Path(rules)
    helper, data = rules / SOURCE.name, rules / "baked-clearance.ts"
    if check:
        project.require(helper.is_file() and helper.read_bytes() == SOURCE.read_bytes(),
                        "The clearance helper has changed")
    else:
        rules.mkdir(parents=True, exist_ok=True)
        for file in (helper, data):
            project.require(not file.exists() and not file.is_symlink(),
                            f"Choose a fresh clearance output. Already exists at {file}")
    args = [engine, "clearance", world, "--include", include,
            "--min", ",".join(map(str, minimum)), "--max", ",".join(map(str, maximum)),
            "--cell", str(cell), "--check" if check else "--out", data]
    result = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, timeout=180)
    if not check:
        with helper.open("xb") as output:
            output.write(SOURCE.read_bytes())
    return result.stdout.strip()
