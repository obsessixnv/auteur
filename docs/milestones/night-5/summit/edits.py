"""A joint test cannot pass while a rule also places or pushes the body."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import subprocess as sp
import tempfile

PROBE = Path(os.environ.get("PROBE", "target/debug/examples/summit"))
SCENE = Path("scenes/body/helm")
OPS = ["place(0,1.3,0)", "turn(0,0,0,1)", "push(0,0,.4)", "spin(.5,0,0)", "stop()"]


def trial(seed):
    rng = random.Random(seed)
    action = OPS[seed % len(OPS)]
    body = rng.choice([10,11,12,20,21,22,23,24,30,31,32,33,34])
    tick = rng.randint(0,20)
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        folder = Path(tmp)
        rules = folder / "rules"
        rules.mkdir()
        (rules / "hidden.ts").write_text(
            'rule("move", w=>{w.motor(40,0); if(w.tick==='
            f'{tick})w.body({body})!.{action};}});\n')
        p = sp.run([PROBE,folder], text=True, capture_output=True,
                   input=f"{SCENE} 24 log={SCENE}/walk.log\n",
                   env=dict(os.environ,MEASURE="1",TRACE="1",RUST_BACKTRACE="0"), timeout=90)
        if p.returncode == 0 or f"tick {tick+1} disallowed " not in p.stderr:
            raise ValueError([seed,p.returncode,p.stderr[:400]])
        error = next(s for s in p.stderr.splitlines() if "disallowed " in s)
        return f"{seed} {action} body {body} rejected, {error}"


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        for report in pool.map(trial,range(64001,64021)):
            print(report)
    print("20/20 direct body edits rejected on their actual step")
