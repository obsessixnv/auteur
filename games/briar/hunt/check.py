"""Rehearse the four piers and both door jambs against a built wax floor."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
GAME = HERE.parent
sys.path.insert(0,str(GAME))
import hunt


def check(stage):
    terrain = SimpleNamespace(**json.loads((stage/"walk.json").read_text(encoding="utf-8")))
    game = GAME.parents[1]
    core = game/"authoring"/"combat"
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp)
        assert not hunt.build(dest,terrain)
        lines = hunt.build(dest,terrain,ids=(900,))
        source = [core/(s+".ts") for s in ("motion","combat","humanoid")]
        source += sorted((GAME/"duel").glob("*.ts"))
        source += [dest/"hunter.ts",HERE/"steps.cjs"]
        code = f"const trialValues = {json.dumps(lines)}\n"
        code += "\n".join(p.read_text(encoding="utf-8") for p in source)
        subprocess.run(["node","--input-type=commonjs-typescript","-"],input=code,text=True,check=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",type=Path,help="Castle assembly with walk.json")
    check(parser.parse_args().stage)
