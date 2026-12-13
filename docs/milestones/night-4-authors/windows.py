"""Play recorded wins and losses in real windows, then replay each capture."""
from pathlib import Path
import json
import os
import subprocess as sp
import sys
from studio import HERE, ROOT, ENG
from score import END, HASH, replay


def display(batch, index):
    program=Path(os.environ.get("ENG",ENG)).resolve()
    home=HERE/batch/f"{int(index):02}"
    game=home/"game"
    data=json.loads((home/"score.json").read_text())["observed"]
    for answer in ["won","lost"]:
        play(home,game,program,batch,answer,data[answer])


def earliest(batch,index):
    from score import candidates, restored
    from bindings import binding
    home=HERE/batch/f"{int(index):02}"
    program=Path(os.environ.get("ENG",ENG)).resolve()
    _,code,pair=candidates(home)[0]
    rows=[json.loads(line) for line in (home/"wire.jsonl").read_text().splitlines()]
    for answer in ["won","lost"]:
        item=pair[answer]
        launch=next(r["launch"] for r in rows if r["channel"]==item["pid"] and "launch" in r)
        with restored(launch,code) as game:
            players,_=binding(game,item["input"])
            if answer=="won":
                assert players
            play(home,game,program,batch+"-earliest",answer,item)


def play(home,game,program,batch,answer,item):
    out=ROOT/"target/night4/author-windows"/batch/home.name
    out.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy()
    if sys.platform=="linux":
        config=out/"alsa.conf"
        config.write_text("pcm.!default { type null }\n")
        env["ALSA_CONFIG_PATH"]=str(config)
    record=out/item["input"]
    proc=sp.run([program, "play","game.world","--rules","rules","--pad","off",
                 "--for",str(item["ticks"]),"--inputs",item["input"],"--record",record],
                cwd=game,env=env,capture_output=True,text=True,timeout=120)
    if proc.returncode:
        raise RuntimeError(proc.stderr[-600:])
    result,end=END.search(proc.stdout),HASH.search(proc.stdout)
    assert result and end,proc.stdout
    assert (result[1],result[2],int(end[1]))==(answer,item["score"],item["ticks"])
    assert end[2]==item["state"], (home.name,answer,end[2],item["state"])
    echoed=replay(game,dict(input=str(record),ticks=item["ticks"]),program)
    assert echoed==(answer,item["score"],item["ticks"],end[2]),echoed
    print(batch,home.name,answer,item["ticks"],item["score"],end[2],"capture matched",
          "same as authored",flush=True)

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    args = [s for s in sys.argv[1:] if s!="--earliest"]
    verify = earliest if "--earliest" in sys.argv else display
    for n in args[1:] or range(1,11):
        verify(args[0],n)
