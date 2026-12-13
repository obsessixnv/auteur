"""Check submitted bindings and silence each participant, preserving all other inputs."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
from studio import HERE, ROOT, ENG
from score import END, HASH


def terms(path):
    for line in path.read_text().splitlines():
        if row:=line.split("#")[0].strip().split():
            yield row


def setting(text):
    name,_,amount = text.partition("=")
    return name,int(amount or "1")


def text_packets(path):
    # WindowInput drains at most sixteen characters or commands. A click
    # or Enter ends a packet. Check the effective held state after all
    # the changes for a given tick and player, including releases.
    from itertools import groupby
    active={}
    for tick, changes in groupby(terms(path),key=lambda row:int(row[0])):
        for _,p,*actions in changes:
            held=active.setdefault(p,{})
            for token in actions:
                name,value=setting(token[1:])
                if name=="pointer_click" or re.fullmatch("text_[0-9]+",name):
                    if token.startswith("-"):
                        held.pop(name,None)
                    else:
                        held[name]=value
        for p,held in active.items():
            text={k:v for k,v in held.items() if k.startswith("text_")}
            if not text:
                continue
            assert "pointer_click" not in held and len(text)<=16,(tick,p,held)
            assert set(text)=={f"text_{i}" for i in range(len(text))},(tick,p,text)
            for name,code in text.items():
                if code==-2:
                    assert name==f"text_{len(text)-1}",(tick,p,text)


def binding(game, log):
    names={setting(b) for _,b in terms(game/"play.keys")}
    players=set()
    used=set()
    for t,p,*actions in terms(game/log):
        if not actions[0].startswith(("+","-")) or actions[0][1:].isdigit():
            raise ValueError(f"{game} older axis format needs individual inspection")
        for token in actions:
            if token.startswith("-"):
                continue
            key,amount=setting(token[1:])
            if key in ("pointer_click","pointer_inside","pointer_down"):
                assert amount==1,(key,amount)
            elif key in ("pointer_x","pointer_y"):
                assert 0<amount<(640 if key=="pointer_x" else 360),(key,amount)
            elif re.fullmatch("text_[0-9]+",key):
                if amount in (-1,-2):
                    # Backspace and Enter are key events, never scalars.
                    assert key in {f"text_{s}" for s in range(16)}
                else:
                    assert 0<amount<=0x10ffff
                    assert amount>=32 and not 127<=amount<=159 and not 0xd800<=amount<=0xdfff
            else:
                assert (key,amount) in names,(game,log,t,key,amount)
            players.add(int(p))
            used.add(key)
    if any(re.fullmatch("text_[0-9]+",key) for key in used):
        text_packets(game/log)
    return players, sorted(used)


def silence(batch,index):
    home=HERE/batch/f"{int(index):02}"
    game=home/"game"
    item=json.loads((home/"score.json").read_text())["observed"]["won"]
    deny_per_member(batch,home,game,item)
    binding(game,"lose.log")


def silence_first(batch,index):
    from score import candidates, restored
    home=HERE/batch/f"{int(index):02}"
    _,code,pair=candidates(home)[0]
    rows=[json.loads(line) for line in (home/"wire.jsonl").read_text().splitlines()]
    for answer,item in pair.items():
        launch=next(r["launch"] for r in rows if r["channel"]==item["pid"] and "launch" in r)
        with restored(launch,code) as game:
            if answer=="won":
                deny_per_member(batch+"-earliest",home,game,item)
            else:
                binding(game,item["input"])


def deny_per_member(batch,home,game,item):
    members,actions=binding(game,"win.log")
    assert members
    observed=[]
    program=Path(os.environ.get("ENG",ENG)).resolve()
    for player in sorted(members):
        lines=[" ".join(row) for row in terms(game/"win.log") if int(row[1])!=player]
        with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
            log=Path(folder)/"without.log"
            log.write_text("\n".join(lines)+"\n")
            proc=sp.run([program,"live","game.world","--rules","rules","--inputs",log],
                        cwd=game,input=f"step {item['ticks']}\nquit\n",text=True,
                        timeout=90,check=True,capture_output=True)
            assert HASH.search(proc.stdout),proc.stdout
            match=END.search(proc.stdout)
            observed.append(match[1] if match else "unfinished")
    print(batch,home.name,"+".join(actions),"without each player in order",",".join(observed),flush=True)
    assert "won" not in observed,"a winning recording also wins without one of its players"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    args=[s for s in sys.argv[1:] if s!="--earliest"]
    verify=silence_first if "--earliest" in sys.argv else silence
    for n in args[1:] or range(1,11):
        verify(args[0],n)
