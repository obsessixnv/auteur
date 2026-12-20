"""Check both sides of the old hang: the last answer and the process exit.

Run at the repo root, optionally passing an eng binary. Each wave starts
four fresh processes, including two that end their session via quit, one
reading to EOF, and a one-shot CLI invocation. No retries.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

SOUNDS = ["sound 15 low","sound 45 high","sound 75 low","sound 75 high"]
TICK = "ok tick 120 hash 8a24d43852a547b9"


def check(eng, folder, case):
    start=time.monotonic()
    def run(mode, path, *extra, text=""):
        root=Path(path)
        # communicate() drains both pipes and reaps the actual process.
        # A child writing the answer but hanging on exit still fails.
        result=sp.run([eng,mode,root/"game.world","--rules",root/"rules",*extra],
                      input=text,capture_output=True,text=True,timeout=120)
        if result.returncode:
            raise RuntimeError(f"{case} exited {result.returncode} {result.stderr} {result.stdout}")
        return result.stdout.splitlines()

    if case=="grid":
        out=run("live","fixtures/grid","--inputs","fixtures/grid/solve.log",
                text="step 400\nstatus\nbody 10\nquit\n")
        assert out[-1]=="ok tick 400 hash e0a439fd765f2370" and "outcome won 12" in out,out
        assert "position [4.0, 0.35, 4.0]" in out,out
    elif case=="menu":
        out=run("live","fixtures/menu","--inputs","fixtures/menu/pointer.log",
                text="step 96\nstatus\nstep 6\nstatus\nquit\n")
        assert out[0]=="ok tick 96 hash a7b2f96ec7d8b1ef", out
        assert out[-1]=="ok tick 102 hash 38d0d36a1fc9adbc", out
        assert out.index('field profile "ROMAN" focused true') < out.index('field profile "ROMAN" focused false')
    elif case=="run":
        hashes=folder/"sound.hash"
        out=run("run","scenes/sound","--ticks","120","--hashes",hashes)
        assert out==SOUNDS,out
        assert hashes.read_text().splitlines()[-1]=="120 8a24d43852a547b9"
    else:
        def request(i,method,**params):
            return json.dumps(dict(jsonrpc="2.0",id=i,method=method,params=params))+"\n"
        text=request(1,"initialize",protocolVersion="2025-06-18",capabilities={},
                     clientInfo=dict(name="exit",version="0"))
        text+=request(2,"tools/call",name="step",arguments=dict(ticks=120))
        a,b=map(json.loads,run("mcp","scenes/sound",text=text))
        assert a["id"]==1 and b["id"]==2 and not b["result"]["isError"]
        assert b["result"]["content"][0]["text"].splitlines()==[*SOUNDS,TICK],b
    return time.monotonic()-start


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    engine=Path(sys.argv[1] if len(sys.argv)>1 else
                "target/debug/eng.exe" if os.name=="nt" else "target/debug/eng").resolve()
    cases=["grid","menu","run","mcp"]
    with tempfile.TemporaryDirectory(dir="target") as temp, ThreadPoolExecutor(4) as pool:
        for i in range(6):
            with tempfile.TemporaryDirectory(dir=temp) as wave:
                jobs=[pool.submit(check,engine,Path(wave),case) for case in cases]
                print("Exit wave",i+1,*(f"{case} {task.result():.2f}s"
                                       for case,task in zip(cases,jobs)),flush=True)
    print("Grid, pointer menu, sound run and sound MCP. All 24 final responses and exits verified.")
