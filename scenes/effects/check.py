"""Check the real pixels, including two films started after an impact.

Run at the repo root with a built eng, graphics adapter and FFmpeg.
Requires a real render. A missing renderer fails this check.
"""
from pathlib import Path
import subprocess as sp
import tempfile
import sys

ENG = Path(sys.argv[1]) if len(sys.argv)>1 else Path("target/debug/eng")
HERE = Path("scenes/effects")
RULES = HERE/"rules"


def run(mode, *args, rules=RULES, text=""):
    result = sp.run([ENG,mode,HERE/"drop.world","--rules",rules,
                     "--inputs",HERE/"both.log",*args],
                    text=True,input=text,stdout=sp.PIPE,timeout=120,check=True)
    return result.stdout.splitlines()


def frame(d,t):
    return d/f"tick_{t:06}.png"


def rgb(path):
    pixels = sp.check_output(["ffmpeg","-v","error","-i",path,"-pix_fmt","rgb24",
                              "-f","rawvideo","-"],timeout=20)
    assert len(pixels)==640*360*3
    return pixels


def visible(a, b, tick, left, minimum):
    real, plain = (rgb(frame(d,tick)) for d in (a,b))
    changed = {i//3 for i in range(0,len(real),3) if real[i:i+3]!=plain[i:i+3]}
    assert len(changed)>=minimum, (tick,len(changed))
    assert all((i%640 < 320)==left for i in changed), "changed the other station"
    print(tick,len(changed),"changed pixels on the", "left" if left else "right")
    return changed


def check(tmp):
    # Compile a control with exactly the same physics, camera, inputs and
    # state transitions. The two calls that put particles in the scene go.
    plain=tmp/"control"
    plain.mkdir()
    lines=(RULES/"drop.ts").read_text().splitlines()
    control=[s for s in lines if "w.effect(" not in s]
    assert len(lines)-len(control)==2
    (plain/"drop.ts").write_text("\n".join(control)+"\n")
    a,b,c = (tmp/name for name in ("first","second","plain"))
    for d, rules in [(a,RULES),(b,RULES),(c,plain)]:
        run("film","--out",d,"--ticks","205","--hashes",d.with_suffix(".hash"),rules=rules)
    run("run","--ticks","205","--hashes",tmp/"run.hash")
    assert a.with_suffix(".hash").read_bytes()==b.with_suffix(".hash").read_bytes()==(tmp/"run.hash").read_bytes()
    first=a.with_suffix(".hash").read_text().splitlines()
    reference=c.with_suffix(".hash").read_text().splitlines()
    assert len(first)==len(reference)==206
    for t in range(206):
        real=frame(a,t).read_bytes()
        assert real==frame(b,t).read_bytes(),t
        active=68<=t<=109 or 142<=t<=168
        assert (first[t]!=reference[t])==active,t
        if not active:
            assert real==frame(c,t).read_bytes(), ("persistent debris",t)
    for earlier,later,left,minimum in [(81,87,True,800),(151,154,False,110)]:
        x=visible(a,c,earlier,left,minimum)
        y=visible(a,c,later,left,minimum//2)
        assert len(x.symmetric_difference(y))>minimum, "static decal"
        # This process has never rendered a previous frame. It has only the
        # active launch data after running the simulation to the given tick.
        lines=run("live", text=f"step {earlier-1}\nstatus\nfilm 1\nquit\n")
        launch="67 dust" if left else "141 sparks"
        assert any(line.startswith(f"effect {launch} ") for line in lines),lines
        cold,=[Path(s) for s in lines if s.endswith(".png")]
        assert cold.read_bytes()==frame(a,earlier).read_bytes(), earlier
    print("206 pictures identical, two mid-burst starts matched, no debris outside either lifetime.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    with tempfile.TemporaryDirectory(dir="target") as path:
        check(Path(path))
