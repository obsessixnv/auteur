"""Probe control timing in a private copy. Shift steering relative to thrust."""
from collections import defaultdict
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def delayed(recording, delay):
    changes = defaultdict(list)
    for line in recording.splitlines()[1:]:
        tick,player,*keys = line.split()
        assert player=="1"
        for key in keys:
            move = key[1:] in ("up","down","left","right")
            changes[int(tick)+(delay if move else 0)].append(key)
    return "".join(f"{t} 1 {' '.join(changes[t])}\n" for t in sorted(changes))


def probe(project):
    cli = Path(__file__).resolve().parents[2]/"auteur"
    with tempfile.TemporaryDirectory() as temp:
        dest=Path(temp)/"probe"
        shutil.copytree(project,dest,ignore=shutil.ignore_patterns(".auteur"))
        path=dest/"auteur.json"
        game=json.loads(path.read_text())
        originals=game["cases"]
        game["cases"]={}
        for route in ["pumps","medic"]:
            case=originals[route]
            take=(dest/case["inputs"]).read_text()
            for delay in (0,6,12,18,24,30,36,42,48,54,60,72,84,96,108,120,132,144,156,168):
                key=f"{route}_{delay}"
                log=f"takes/{key}.log"
                (dest/log).write_text(delayed(take,delay))
                game["cases"][key]=dict(case,inputs=log)
        path.write_text(json.dumps(game))
        trial=subprocess.run([cli,"batch",dest,"--jobs","3"],text=True,capture_output=True,timeout=300)
        if not trial.stdout:
            raise RuntimeError(trial.stderr)
        summary=json.loads(trial.stdout)
        for report in summary["reports"]:
            if "peaks" not in report or report["result"] not in ("won","lost","unfinished"):
                raise RuntimeError(report)
        return summary


if __name__=="__main__":
    print(json.dumps(probe(Path(sys.argv[1])),indent=2))
