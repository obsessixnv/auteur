"""Black-box checks of the offline command. Needs eng, FFmpeg and Python 3."""
import concurrent.futures
import csv
import os
from pathlib import Path
import random
import re
import struct
import subprocess as sp
import tempfile
import zlib

ENG = Path(os.environ.get("ENG","target/debug/eng")).resolve()
ROOT = Path(os.environ.get("LOOK_RUN","target/check-look"))
ROOT.mkdir(parents=True,exist_ok=True)


def png(colours, width, height, pitch, slope):
    # Small lossless print with a variable palette, angle and coverage.
    def chunk(tag, data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    content = b"".join(b"\0"+b"".join(colours[((x+y//slope)//pitch+y//25)%len(colours)]
                         for x in range(width)) for y in range(height))
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,2,0,0,0))+
            chunk(b"IDAT",zlib.compress(content))+chunk(b"IEND",b""))


def run(film,refs,out,notes=None,error=None):
    cmd=[ENG,"look",film,"--against",refs,"--out",out]
    if notes:
        cmd+=["--review",notes]
    r=sp.run(cmd,capture_output=True,text=True,timeout=60)
    if error:
        if not r.returncode or error not in r.stderr:
            raise RuntimeError(f"expected {error}, saw {r.returncode} {r.stderr[:500]}")
        return
    if r.returncode:
        raise RuntimeError(r.stderr[:1200])
    rows=(out/"frames.tsv").read_text()
    report=(out/"report.md").read_text()
    key=re.search(r"^look ([0-9a-f]{16}) ",r.stdout)[1]
    return key,rows,report


def scores(text):
    return list(csv.DictReader(text.splitlines(),delimiter="\t"))


def trial(seed):
    rng=random.Random(seed)
    root=Path(tempfile.mkdtemp(prefix=str(seed)+"-",dir=ROOT))
    frames,refs,out,review=root/"film",root/"targets",root/"out",root/"notes.md"
    frames.mkdir()
    refs.mkdir()
    description="A woven field of cool and warm stripes with rhythmic crossings."
    (refs/"look.md").write_text(description)
    def paint():
        return png([bytes(rng.randrange(18,230) for _ in range(3)) for _ in range(5)],
                   256,144,rng.randint(10,44),rng.randint(2,7))
    a,b=paint(),paint()
    (refs/"a.png").write_bytes(a)
    (refs/"b.png").write_bytes(b)
    rogue=png([bytes((0,0,0))],256,144,5,4)
    start=rng.randint(10,1200)
    count=rng.randint(12,25)
    fault=rng.randint(2,count-3)
    def path(i):
        return frames/f"tick_{i+start:06}.png"
    for i in range(count):
        path(i).write_bytes(rogue if i==fault else [a,b][i%2])
    key,tsv,report=run(frames,refs,out)
    assert (key,tsv,report)==run(frames,refs,out)
    assert "Draft" in report and description in report
    rows=scores(tsv)
    assert len(rows)==count
    for i,row in enumerate(rows):
        assert int(row["index"])==i+start
        if i==fault:
            assert float(row["total"])<50
        else:
            assert int(row["match"])==1+i%2 and float(row["total"])==100
    assert f"Inspect tick {start+fault} first" in report
    review.write_text(f"for {key}\nrating 5\n")
    run(frames,refs,out,review,"written comparison")
    reason="The dark flash interrupts alternating stripes on the two reference prints."
    review.write_text(f"for {key}\nrating 5\n{reason}\n")
    check,post,written=run(frames,refs,out,review)
    assert check==key and post==tsv and reason in written and "Agent assessment" in written
    # Change the pattern on a single frame, without moving the anomaly.
    path(1).write_bytes(paint())
    run(frames,refs,out,review,"different film")
    path(1).write_bytes(b)
    (refs/"a.png").write_bytes(paint())
    run(frames,refs,out,review,"different film")
    (refs/"a.png").write_bytes(a)
    assert (out/"report.md").read_text()==written
    video=root/"clip.mp4"
    sp.run(["ffmpeg","-v","error","-nostdin","-threads","1","-framerate","30","-start_number",str(start),
            "-i",frames/"tick_%06d.png","-c:v","libx264","-preset","ultrafast","-crf","15",
            "-threads","1","-pix_fmt","yuv420p",video],check=True,timeout=60)
    _,mp4,prose=run(video,refs,out)
    recorded=scores(mp4)
    assert len(recorded)==count and f"Inspect frame {fault} first" in prose
    assert float(recorded[fault]["total"])<50
    assert all(float(row["total"])>75 for i,row in enumerate(recorded) if i!=fault)
    path(fault).unlink()
    run(frames,refs,out,error="missing film frame")
    path(fault).write_bytes(b"incomplete")
    run(frames,refs,out,error="could not decode")
    (refs/"a.png").unlink()
    (refs/"b.png").unlink()
    run(frames,refs,out,error="no reference images")
    (refs/"a.png").write_bytes(a)
    run(root/"absent.mp4",refs,out,error="regular file")
    return f"{seed} frames {count} wrong tick {start+fault} MP4 index {fault} repeat yes stale vetoes 2"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    failed=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        cases={seed:pool.submit(trial,seed) for seed in range(51101,51121)}
        for seed,job in cases.items():
            try:
                print(job.result(),flush=True)
            except Exception as e:
                import traceback
                print(seed,"FAILED")
                traceback.print_exc()
                failed.append(seed)
    print("verified",20-len(failed),"of 20, failed seeds",failed)
    assert not failed
