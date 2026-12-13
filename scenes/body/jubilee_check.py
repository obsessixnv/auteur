"""Check both films, the timed pictures and all four silhouettes.

Pass the directory containing the binaries (target/release or target/debug),
the timing log and two film directories with adjacent <name>.hashes files.
Run from the root with FFmpeg on the path.
"""
import hashlib
from pathlib import Path
import subprocess as sp
import sys

BIN, TIMING, FIRST, SECOND = map(Path, sys.argv[1:])
HERE = Path("scenes/body")

def copies():
    digest = hashlib.sha256()
    for folder in (FIRST, SECOND):
        assert len(list(folder.glob("tick_*.png"))) == 601
    for i in range(601):
        name = f"tick_{i:06}.png"
        picture = (FIRST/name).read_bytes()
        assert picture == (SECOND/name).read_bytes(), name
        digest.update(picture)
    print(f"601 identical PNGs, SHA256 {digest.hexdigest()}")
    hashes = FIRST.with_suffix(".hashes")
    assert hashes.read_bytes() == SECOND.with_suffix(".hashes").read_bytes()
    assert len(hashes.read_text().splitlines()) == 601
    with sp.Popen(["ffmpeg","-v","error","-start_number","1","-i",FIRST/"tick_%06d.png",
                   "-f","rawvideo","-pix_fmt","rgba","-"],stdout=sp.PIPE) as stream:
        sp.run([BIN/"examples/jubilee","--compare",TIMING,hashes],stdin=stream.stdout,check=True)
        assert stream.wait() == 0

def figures():
    # Keep the stage, four painted panels, lighting and camera. Omit
    # every moving object and all joints to get the empty background.
    path = Path("target/jubilee/empty.world")
    path.parent.mkdir(parents=True,exist_ok=True)
    lines = (HERE/"jubilee.world").read_text().splitlines()
    def keep(line):
        key = line.partition(".")[0]
        return not key.isdecimal() or int(key)<1000
    path.write_text("".join(line+"\n" for line in lines if keep(line)))
    sp.run([BIN/"eng","film",path,"--ticks","1","--size","1920x1080",
            "--out",path.with_suffix("")],stdout=sp.PIPE,check=True)
    # The camera is fixed. Sample the inner 144 x 240 px of each station
    # from shoulders to shins. Above the subjects the lights cast moving
    # shadows, so count only the central region of each painted panel.
    decode = ["-vf","crop=1920:240:0:716,scale=480:60:flags=area",
              "-pix_fmt","rgb24","-f","rawvideo","-"]
    blank = sp.check_output(["ffmpeg","-v","error","-i",
                             path.with_suffix("")/"tick_000000.png",*decode])
    assert len(blank)==480*60*3
    indices = [[3*(480*y+x) for y in range(0,60,2) for x in range(c-18,c+18,2)]
               for c in (70,183,297,410)]
    smallest = [540]*4
    moving = [0]*4
    previous = None
    with sp.Popen(["ffmpeg","-v","error","-i",FIRST/"tick_%06d.png",*decode],
                  stdout=sp.PIPE) as stream:
        faint = []
        for tick in range(601):
            frame = stream.stdout.read(len(blank))
            assert len(frame)==len(blank)
            for s,area in enumerate(indices):
                def changed(other):
                    return sum(abs(frame[i]-other[i])+abs(frame[i+1]-other[i+1])
                               +abs(frame[i+2]-other[i+2])>100 for i in area)
                visible = changed(blank)
                if visible<=150:
                    faint.append((tick,s,visible))
                smallest[s]=min(smallest[s],visible)
                if previous is not None and tick%10==0 and changed(previous)>15:
                    moving[s]+=1
            if tick%10==0:
                previous = frame
        assert stream.wait()==0
    print(f"minimum changed samples vs empty panels out of 540 per seat {smallest}")
    print(f"ten-tick intervals with visible motion out of 60 per seat {moving}")
    assert not faint, (len(faint),faint[:10])
    assert min(moving)>=20

copies()
figures()
