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
                assert 0<amount<=0x10ffff
            else:
                assert (key,amount) in names,(game,log,t,key,amount)
            players.add(int(p))
            used.add(key)
    return players, sorted(used)


def silence(batch,index):
    home=HERE/batch/f"{int(index):02}"
    game=home/"game"
    item=json.loads((home/"score.json").read_text())["observed"]["won"]
    members,actions=binding(game,"win.log")
    binding(game,"lose.log")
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
    for n in sys.argv[2:] or range(1,11):
        silence(sys.argv[1],n)
