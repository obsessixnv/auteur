"""Compare moving, textured scenes across the CLI, MCP, live and reviews.

Set ENG to select the binary. Run from the repository root with a local
graphics adapter. Each command or live session has a 180 second budget.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import shutil
import subprocess as sp
import tempfile
import threading

ENG = Path(os.environ.get("ENG","target/debug/eng")).resolve()
SEEDS = range(71601,71621)


def fixture(path, seed):
    rng = random.Random(seed)
    (path/"rules").mkdir(parents=True)
    for name in ("flask.gltf","flask.recipe"):
        shutil.copyfile(Path("scenes/enamel")/name,path/name)
    x = rng.uniform(-.064,.064)
    y = rng.uniform(.194,.341)
    half = rng.uniform(-.94,.94)
    cam = rng.uniform(-.42,.42)
    ticks = rng.randint(6,13)
    (path/"show.world").write_text(f"""world.gravity 0 -9.81 0
world.substeps 12
1.body static
1.shape box 3 .1 4
1.position 0 -.05 0
1.colour .23 .32 .34
2.body dynamic
2.shape fit
2.model flask.gltf
2.position {x} {y} 0
2.rotation 0 {math.sin(half)} 0 {math.cos(half)}
2.mass .52
3.body static
3.shape box .13 .21 .21
3.position -.29 .105 -.12
3.colour .79 .53 .24
3.roughness .23
90.view 38
90.position {cam} .44 .81
90.target 0 .22 0
world.complete
""")
    (path/"rules"/"shot.ts").write_text("""rule("shot", w => {
    const view=w.view(90)!;
    const p=view.position;
    view.look({x:p.x+w.player(1).value("pan")/92000,y:p.y,z:p.z},view.target);
});
""")
    v = rng.choice([-1,1])*rng.randint(225,890)
    (path/"pan.log").write_text(f"0 1 +pan={v}\n{ticks-1} 1 -pan\n")
    return ticks


def rpc(process,index,method,**params):
    payload=dict(jsonrpc="2.0",method=method,params=params)
    if index is not None:
        payload["id"]=index
    print(json.dumps(payload),file=process.stdin,flush=True)
    if index is not None:
        reply=json.loads(process.stdout.readline())
        assert reply["id"]==index and "result" in reply, reply
        return reply["result"]


def pngs(text):
    return [Path(p).read_bytes() for p in text.splitlines() if p.endswith(".png")]


def tools(mode,common,env,ticks):
    child=sp.Popen([ENG,mode,*common,"--render","pbr"],env=env,stdin=sp.PIPE,
                   stdout=sp.PIPE,text=True)
    timer=threading.Timer(180,child.kill)
    timer.start()
    try:
        rpc(child,1,"initialize",protocolVersion="2025-06-18",capabilities={},
            clientInfo=dict(name="lighting",version="1"))
        rpc(child,None,"notifications/initialized")
        def call(index,name):
            r=rpc(child,index,"tools/call",name=name,arguments=dict(ticks=ticks))
            assert not r["isError"], r
            return r["content"][0]["text"]
        review=call(2,"review")
        film=call(3,"film")
        child.stdin.close()
        assert not child.stdout.read().strip()
        assert child.wait(timeout=10)==0
        return review,film
    finally:
        timer.cancel()
        if child.poll() is None:
            child.kill()
        child.wait()


def trial(root,seed):
    path=root/str(seed)
    ticks=fixture(path,seed)
    env=dict(os.environ,TMPDIR=str(path),TEMP=str(path),TMP=str(path))
    common=[path/"show.world","--rules",path/"rules","--inputs",path/"pan.log"]
    def cmd(*args,stdin=None):
        run=sp.run([ENG,*args],input=stdin,env=env,capture_output=True,text=True,timeout=180)
        assert run.returncode==0,(args,run.stdout[-160:],run.stderr[-480:])
        return run.stdout
    hashes=path/"plain.txt"
    cmd("run",*common,"--ticks",str(ticks),"--hashes",hashes)
    expected=hashes.read_bytes()
    serial=expected.decode().splitlines()
    assert len(serial)==ticks+1
    end="ok tick "+serial[-1].replace(" "," hash ")
    def take(name,mode):
        out=path/name
        trace=path/(name+".txt")
        cmd("film",*common,"--ticks",str(ticks),"--hashes",trace,"--out",out,"--render",mode)
        assert trace.read_bytes()==expected,(seed,mode,"state divergence")
        frames=[p.read_bytes() for p in sorted(out.glob("tick_*.png"))]
        assert len(frames)==ticks+1 and len(set(frames))>ticks//2,(seed,mode,"static or short film")
        return frames
    judge=take("first","judge")
    assert judge==take("second","judge"),(seed,"judge repeat")
    lit=take("lit","pbr")
    assert lit==take("repeat","pbr"),(seed,"PBR repeat")
    assert all(a!=b for a,b in zip(lit,judge,strict=True)), "no effect"
    live=cmd("live",*common,"--render","pbr",stdin=f"film {ticks}\nquit\n")
    assert end in live.splitlines() and pngs(live)==lit[1:],(seed,"live",live[-180:])
    review,film=tools("mcp",common,env,ticks)
    assert end in film.splitlines() and pngs(film)==lit[1:],(seed,"MCP",film[-180:])
    # The review draws both sides from tick zero. No approval is made.
    page=Path(re.search(r"^page (.+)$",review,re.M).group(1))
    html=page.read_text()
    pictures=[base64.b64decode(blob) for blob in re.findall(r'data:image/png;base64,([A-Za-z0-9+/=]+)',html)]
    assert pictures==lit+lit and "PBR lighting" in html,(seed,"review",len(pictures))
    facts=json.loads(page.with_suffix(".json").read_text())
    assert all(s["hash"]==serial[-1].split()[1] for s in facts["sides"]),seed
    assert "PBR lighting" in facts["view"]
    digest=lambda rows:hashlib.sha256(b"".join(rows)).hexdigest()
    print(seed,"states",ticks+1,"end",serial[-1].split()[1],"judge",digest(judge),
          "pbr",digest(lit),"live mcp review pass",flush=True)
    return ticks+1,serial[-1].split()[1],digest(lit)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",default=1,type=int)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(dir="target") as tmp, ThreadPoolExecutor(args.jobs) as pool:
        out=list(pool.map(lambda seed:trial(Path(tmp).resolve(),seed),SEEDS))
        assert len({h for t,h,f in out})==len({f for t,h,f in out})==20
        print(len(out),"of",len(SEEDS),"held,",sum(n for n,_,_ in out),"ticks including initial states")
