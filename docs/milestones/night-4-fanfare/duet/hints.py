"""A missed bell needs a correction that can actually bring it within reach."""
from pathlib import Path
import re
import subprocess as sp
import tempfile

from controls import Flight, build, log, WIN, change
from course import ROOT
from studio import ENG


def inputs(events, lower=343, vent=354, late=None):
    rows = []
    for t,p,k in events:
        if p==1 and t==377:
            t=vent
        elif p==2 and t==315 and late:
            t=late
        elif p==2 and t==351:
            t=464 if late else lower
        rows.append((t,p,k))
    if late:
        rows.extend([(450,1,"+vent"),(464,1,"-vent")])
    return log(rows)


def play(f, key, route, end=463):
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
        path=Path(folder)/"route.log"
        path.write_text(route)
        proc=sp.run([ENG,"live","game.world","--rules","rules","--inputs",path],
                    cwd=f.game,text=True,timeout=60,check=True,capture_output=True,
                    input=f"step {end-1}\nstatus\nstep 1\nstatus\nstep {WIN-end}\nstatus\nquit\n")
    text=proc.stdout
    assert not re.search("^error ",text,re.M)
    captions=re.findall('^button result "([^"]+)"',text,re.M)
    assert len(captions) in (1,2) and len(set(captions))==1
    result=re.findall("^outcome (won|lost) ([0-9]+)$",text,re.M)
    hashes=re.findall("^ok tick ([0-9]+) hash ([a-f0-9]+)$",text,re.M)
    assert [int(t) for t,_ in hashes]==[end-1]*2+[end]*2+[WIN]*2
    tick=end if result[-1][0]=="lost" else WIN
    assert len(result)==(4 if tick==end else 2) and len(set(result))==1
    digest=dict(hashes)[str(tick)]
    print(key,tick,*result[-1],digest,captions[0])
    return (*result[-1],digest,captions[0])


def check():
    f=Flight(build(),WIN)
    replies=[play(f,key,inputs(f.events,**args)) for key,args in [
        ("short",{}),("full",dict(lower=344)),("vent+2",dict(vent=356)),
        ("both-at-stop",dict(late=434)),("lower-earlier",dict(late=433))]]
    a,b,c,d,e=replies
    assert a[:2]==b[:2]==d[:2]==("lost","100")
    assert c[:3]==("won","650","9f58e8a72aaf7b7e")
    assert e[:3]==("won","650","06079472bf083fbb")
    assert all("P1 VENT MORE" in m for m in (a[3],b[3]))
    assert "VENT AND LOWER EARLIER" in d[3]
    late=play(f,"high-late",change(f,8,988-959),1012)
    timely=play(f,"high-earlier",change(f,8,987-959),1012)
    assert late[:2]==("lost","400") and "P2 REEL UP EARLIER" in late[3]
    assert timely[:3]==("won","650","40972cfc359979c5")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check()
