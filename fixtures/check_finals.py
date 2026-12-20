"""Check 30-second cuts twice with sound. Needs a GPU, FFmpeg and ffprobe.

Run from the root with a built eng. Pass --read DIR to repeat the checks
on saved output in DIR. The default makes two new films of every game.
"""
import argparse
from array import array
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import wave
from record_finals import ROUNDS, actions
from local_party import ENG, edits

# Physical progress or score before the tally. The pilot in seat 4
# misses only the final reversal of the sixteen-gust course.
ENDING = {"sundae": (1850,1062,"tosses",16), "piggy": (2021,15,"wave",15),
          "tub": (1945,187,"washed",32)}


def samples(data):
    a = array("h",data)
    if sys.byteorder!="little":
        a.byteswap()
    return a


def mix(root,cues,first):
    # Independent reference for the games' generated 24 kHz mono chimes.
    # A sound called during tick n belongs with picture n+1.
    expected = array("i",[0])*1_440_000
    bank = {}
    for tick,name in cues:
        if name not in bank:
            with wave.open(str(root/f"{name}.wav"),"rb") as wav:
                assert wav.getparams()[:3]==(1,2,24000)
                bank[name] = samples(wav.readframes(wav.getnframes()))
        notes = bank[name]
        start = (tick+1-first)*800
        for i,v in enumerate(notes):
            pos = start+2*i
            if 0 <= pos < len(expected):
                after = notes[i+1] if i+1<len(notes) else 0
                expected[pos] += v
                expected[pos+1] += v + int((after-v)/2)
    return array("h",(min(32767,max(-32768,v)) for v in expected))


def check_audio(directory, mono, result_sample):
    with wave.open(str(directory/"soundtrack.wav"),"rb") as wav:
        assert wav.getparams()[:4]==(2,2,48000,len(mono))
        data = samples(wav.readframes(len(mono)))
        assert data[::2]==mono==data[1::2]
    movie=directory/"film.mp4"
    report=sp.check_output(["ffprobe","-v","error","-show_streams","-of","json",movie],timeout=30)
    streams=json.loads(report)["streams"]
    assert len(streams)==2
    v,a=streams
    assert (v["codec_type"],v["nb_frames"],v["r_frame_rate"])==("video","1800","60/1")
    assert (v["width"],v["height"])==(960,540)
    assert a["codec_type"]=="audio" and a["channels"]==2 and int(a["sample_rate"])==48000
    for s in streams:
        assert float(s["start_time"])==0 and float(s["duration"])==30, s
    raw=sp.check_output(["ffmpeg","-v","error","-i",movie,"-map","0:a:0","-f","s16le","-"],timeout=60)
    decoded=samples(raw)[::2]
    assert len(mono)<=len(decoded)<len(mono)+1024
    def similarity(begin,end):
        x,y=mono[begin:end],decoded[begin:end]
        energy=[sum(v*v for v in signal) for signal in (x,y)]
        assert min(energy)>0, "missing chime"
        return sum(u*v for u,v in zip(x,y,strict=True))/sqrt(energy[0]*energy[1])
    # Require the final chord on time even when earlier sounds dominate.
    correlations=(similarity(0,len(mono)),similarity(result_sample,result_sample+21000))
    assert min(correlations)>.97, correlations
    return correlations


def check(root,d,ticks,result,render):
    game=root.name
    at,score,progress,goal=ENDING[game]
    log=root/"final.log"
    common=[root/"game.world","--rules",root/"rules","--inputs",log]
    recorded_inputs=edits(log.read_text())
    assert recorded_inputs==sorted([(0,1,"+session_players=4")]+
        [(t,p,b) for t,p,buttons in actions(game) for b in buttons.split()])
    if game=="piggy":
        with tempfile.TemporaryDirectory(dir="target") as tmp:
            fixed=Path(tmp)/"landing.log"
            fixed.write_text("0 1 +session_players=4\n"+(root/"level3.log").read_text())
            delta=set(recorded_inputs)^set(edits(fixed.read_text()))
            assert delta=={(1932,4,"+left"),(1932,4,"+right"),(2035,4,"-left"),(2035,4,"-right")}
            flight=sp.run([ENG,"live",*common[:-1],fixed],input=f"step {ticks}\nquit\n",
                          capture_output=True,text=True,check=True,timeout=60)
            assert "outcome won 100" in flight.stdout.splitlines()
            print("piggy changing only P4's last lean restores won 100")
    d.mkdir(parents=True,exist_ok=True)
    def run(label, *args):
        with (d/f"{label}.txt").open("w") as out:
            sp.run([ENG,*args],stdout=out,check=True,timeout=300)
    if render:
        run("run","run",*common,"--ticks",str(ticks),"--hashes",d/"run.hashes")
        for label in ("first","again"):
            run(label,"highlight",*common,"--seconds","30","--include","result",
                "--size","960x540","--out",d/label,"--hashes",d/f"{label}.hashes")
    states=(d/"run.hashes").read_text().splitlines()
    assert len(states)==ticks+1
    assert all(line.split()[0]==str(i) for i,line in enumerate(states))
    recorded=(d/"run.txt").read_text().splitlines()
    cues=[(int(l.split()[1]),l.split()[2]) for l in recorded if l.startswith("sound ")]
    assert cues[-1]==(at-1, "win" if result=="won" else "lose")
    text=f"step {at-1}\nstep 1\nstep 1\nstatus\nstep {ticks-at-1}\nquit\n"
    child=sp.run([ENG,"live",*common],input=text,text=True,capture_output=True,check=True,timeout=60)
    lines=child.stdout.splitlines()
    checkpoints=[i for i,line in enumerate(lines) if line.startswith("ok tick ")]
    assert len(checkpoints)==5,lines
    assert not any(line.startswith("outcome ") for line in lines[:checkpoints[0]])
    for i,t in zip(checkpoints,(at-1,at,at+1,at+1,ticks),strict=True):
        assert lines[i]==f"ok tick {t} hash {states[t].split()[1]}"
        if t>=at:
            assert lines[i-1]==f"outcome {result} {score}"
    assert f'button tally "{result.upper()}   SCORE {score}" hovered false' in lines
    assert f"value {progress} {goal}" in lines and "value crew 4" in lines and "value level 3" in lines
    first,again=d/"first",d/"again"
    description=(first/"highlight.txt").read_text()
    assert description==(again/"highlight.txt").read_text()
    assert f"recording {ticks} ticks hash {states[-1].split()[1]}\n" in description
    assert f"result {result} {score} at tick {at}\n" in description
    match=re.search(r"highlight ticks (\d+) to (\d+) inclusive, 1800 frames",description)
    assert match,description
    lo,hi=map(int,match.groups())
    assert 1<lo<=at<at+60<=hi<=ticks and hi-lo+1==1800
    mono=mix(root,cues,lo)
    hashes=sha256()
    for folder in (first,again):
        assert (d/f"{folder.name}.hashes").read_text().splitlines()==states[lo:hi+1]
        assert len(list(folder.glob("tick_*.png")))==1800
        correlations=check_audio(folder,mono,(at-lo)*800)
        print(game,folder.name,"decoded audio correlations %.6f, final %.6f"%correlations,flush=True)
    unique=set()
    for t in range(lo,hi+1):
        a,b=[(folder/f"tick_{t:06}.png").read_bytes() for folder in (first,again)]
        assert a==b and a.startswith(b"\x89PNG\r\n\x1a\n"),(game,t)
        hashes.update(a)
        unique.add(sha256(a).digest())
    assert len(unique)>900, "too little visible motion"
    print(description.rstrip())
    print(f"{game} 1800 matching pictures, {len(unique)} distinct, SHA256 {hashes.hexdigest()}")
    print(f"{game} 1440000 samples per channel matched, "
          f"{sum(lo<=t+1<=hi for t,_ in cues)} cues in cut",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read",type=Path)
    parser.add_argument("--game",choices=list(ENDING))
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        for game,ticks,result in ROUNDS:
            if not args.game or game==args.game:
                check(Path("fixtures")/game,(args.read or Path(tmp))/game,ticks,result,not args.read)


if __name__=="__main__":
    main()
