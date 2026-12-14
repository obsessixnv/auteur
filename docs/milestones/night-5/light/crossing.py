"""Replay Cima Alta headlessly and compare two full-size films per mode."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess as sp
import sys

ENG = Path(os.environ.get("ENG","target/debug/eng"))
SCENE = Path("scenes/look/crossing")
TICKS = 360
SIZE = "1920x1080"


def main(dest):
    if not dest.resolve().is_relative_to(Path("target").resolve()):
        raise ValueError("use a new folder under target")
    dest.mkdir(parents=True)
    source = [SCENE/"show.world","--rules",SCENE/"rules","--ticks",str(TICKS)]
    run = dest/"run.txt"
    sp.run([ENG,"run",*source,"--hashes",run],check=True,timeout=180)
    expected=run.read_bytes()
    assert len(expected.splitlines())==TICKS+1
    print("windowless",sha256(expected).hexdigest(),"end",expected.splitlines()[-1].decode(),flush=True)
    results = {}
    for mode in ["pbr","judge"]:
        for take in ["a","b"]:
            root=dest/f"{mode}-{take}"
            tape=root.with_suffix(".txt")
            cmd=[ENG,"film",*source,"--out",root,"--size",SIZE,
                 "--render",mode,"--hashes",tape]
            print(" ".join(map(str,cmd)),flush=True)
            out=sp.run(cmd,stdout=sp.PIPE,text=True,timeout=600,check=True)
            print(out.stdout.splitlines()[-1],flush=True)
            assert tape.read_bytes()==expected,"drawing changed the simulation"
            assert len(list(root.glob("tick_*.png")))==TICKS+1
            if take=="a":
                first=root
        movie=(first/"film.mp4").read_bytes()
        assert movie==(root/"film.mp4").read_bytes()
        digest=sha256()
        pictures=set()
        for i in range(TICKS+1):
            frame=f"tick_{i:06}.png"
            png=(first/frame).read_bytes()
            assert png==(root/frame).read_bytes(),(mode,i,"frame differs")
            digest.update(png)
            pictures.add(sha256(png).digest())
        assert len(pictures)==TICKS+1,"the car stopped during a shot"
        print(mode,len(pictures),"distinct, identical PNGs and state rows",
              digest.hexdigest(),"MP4",sha256(movie).hexdigest(),flush=True)
        results[mode]=digest.hexdigest()
    assert results["pbr"]!=results["judge"]


if __name__=="__main__":
    main(Path(sys.argv[1]))
