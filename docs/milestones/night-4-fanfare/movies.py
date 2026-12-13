"""Two cold films per route plus a verified soundtrack from the game's own WAVs."""
import hashlib
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

from routes import build, Flight, CHECKS
from build import HERE, ROOT
from review_audio import FRAME, RATE, SOUND, mix, pcm, same_video, similarity
from studio import ENG

EXPECTED = {"win":[("433","bell"),("830","bell"),("1159","finish")],
            "lose":[("433","bell"),("598","snag")], "short":[("463","snag")]}


def picture(out,tick):
    return out/f"tick_{tick:06}.png"


def render(game,source,n,out,cues):
    out.mkdir()
    trace=out/"trace.txt"
    result=sp.run([ENG,"film","game.world","--rules","rules","--inputs",source,
                   "--out",out,"--hashes",trace,"--ticks",str(n)],cwd=game, text=True,
                  capture_output=True, timeout=330,check=True)
    states=trace.read_text().splitlines()
    assert len(states)==n+1 and all(row.split()[0]==str(i) for i,row in enumerate(states))
    assert result.stdout.splitlines()[-1]==f"ok tick {n} hash {states[-1].split()[1]}"
    assert len(list(out.glob("tick_*.png")))==n+1
    assert SOUND.findall(result.stdout)==cues
    return states


def audio(game,take,reference,name,out,frames,cues):
    signal=mix(game,cues,frames)
    if sys.byteorder!="little":
        signal.byteswap()
    sp.run(["ffmpeg","-v","error","-y","-i",take/"film.mp4","-f","s16le","-ar",str(RATE),
            "-ac","1","-i","pipe:0","-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac",
            "-b:a","192k","-movflags","+faststart",out],input=signal.tobytes(),timeout=60,check=True)
    same_video(out,reference/"film.mp4",frames,True)
    wave=pcm(sp.check_output(["ffmpeg","-v","error","-i",out,"-map","0:a:0","-f","s16le","-"],timeout=60))
    if sys.byteorder!="little":
        signal.byteswap()
    assert len(signal)<=len(wave)<len(signal)+1024
    offsets=[(int(t)+1)*FRAME for t,_ in cues]+[len(signal)]
    match=[similarity(signal[a:b],wave[a:b]) for a,b in zip(offsets,offsets[1:])]
    assert min(match)>.97
    print(name,"cues",cues,"lowest correlation",f"{min(match):.6f}",
          "MP4",hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)


def check(name, game, route, start, state, folder, write, *, directory=HERE, expected=EXPECTED):
    cues=expected[name]
    path=folder/name
    path.mkdir()
    source=path/"route.log"
    source.write_text(route)
    # Hold the last picture for a second while the final sound plays.
    last=start+60
    a,b=path/"a",path/"b"
    recorded=render(game,source,last,a,cues)
    assert recorded[start]==f"{start} {state}"
    assert recorded==render(game,source,last,b,cues)
    digest=hashlib.sha256()
    for i in range(last+1):
        p=picture(a,i).read_bytes()
        assert p==picture(b,i).read_bytes(),(name,i)
        digest.update(hashlib.sha256(p).digest())
    print(name,last+1,"states and pictures matched, PNG digest",digest.hexdigest(),flush=True)
    clip=path/(name+".mp4")
    audio(game,a,b,name,clip,last+1,cues)
    if write:
        shutil.copyfile(clip,directory/clip.name)
    else:
        assert clip.read_bytes()==(directory/clip.name).read_bytes()
    return a


def sheet(views,folder,write, *, directory=HERE,
          frames=(("win",1),("win",420),("short",464),("win",1160))):
    args=[]
    for name,tick in frames:
        args+=["-i",picture(views[name],tick)]
    path=folder/"course.png"
    sp.run(["ffmpeg","-v","error",*args,"-filter_complex",
            "[0][1]hstack=inputs=2[top];[2][3]hstack=inputs=2[bottom];[top][bottom]vstack=inputs=2",
            "-frames:v","1",path],check=True)
    if write:
        shutil.copyfile(path,directory/path.name)
    else:
        assert path.read_bytes()==(directory/path.name).read_bytes()
    print("sheet",hashlib.sha256(path.read_bytes()).hexdigest())


if __name__=="__main__":
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run from project root, assertions enabled")
    write = "--write" in sys.argv
    flight=Flight(build())
    logs=flight.routes()
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as tmp:
        folder=Path(tmp)
        views={name:check(name,flight.game,logs[name],n,state,folder,write)
               for name,n,_,_,state in CHECKS}
        sheet(views,folder,write)
