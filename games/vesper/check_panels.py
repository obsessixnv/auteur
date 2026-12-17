"""Check the packed HUD, lettering and boss advice without opening a window.

Usage from the repo root: python3 -B games/vesper/check_panels.py
Requires FFmpeg for the raw alpha and colour measurements.
"""
from itertools import combinations
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import illuminations as ui


def bounds(w,h,sheet):
    assert 0<min(w,h) and max(w,h)<=4096 and w*h<=ui.SHEET_PIXELS
    assert len(sheet)==len(list(ui.tiles()))
    for name,(x,y,a,b,_) in sheet.items():
        assert min(x,y,w-x-a,h-y-b)>=2,name
    for (n,(x,y,a,b,_)),(m,(u,v,c,d,_)) in combinations(sheet.items(),2):
        assert x+a+2<=u or u+c+2<=x or y+b+2<=v or v+d+2<=y,(n,m)


def lettering(w,h,sheet):
    path=ui.HERE/"illuminations.png"
    with path.open("rb") as file:
        header=file.read(24)
    assert struct.unpack(">II",header[16:])==(w,h),"Bake the current sheet"
    pixels=subprocess.check_output(["ffmpeg","-v","error","-i",path,"-f","rawvideo",
                                    "-pix_fmt","rgba","pipe:1"])
    assert len(pixels)==w*h*4
    count=0
    for name,(x,y,a,b,body) in sheet.items():
        if "<text" not in body or name in ("logo","hand","begin"):
            continue
        def ink(i,j):
            # Ignore the dark wash behind the words at the side of the screen.
            k=((y+j)*w+x+i)*4
            return pixels[k+3]>3 and pixels[k]>95
        assert not any(ink(i,j) for i in range(a) for j in (0,b-1)),name
        assert not any(ink(i,j) for j in range(b) for i in (0,a-1)),name
        assert any(ink(i,j) for i in range(a) for j in range(b)),name
        count+=1
    assert count>80
    return count


def summit():
    with TemporaryDirectory() as folder:
        site=SimpleNamespace(index=5,root=Path(folder),lines=[])
        (site.root/"models").mkdir()
        ui.build(site)
    rows=dict(line.split(" ",1) for line in site.lines)
    seen=set()
    for name,value in rows.items():
        if not name.endswith(".show"):
            continue
        assert value!="ui_quiet","Empty banner still covers the Cantor"
        if value.startswith("ui_tutorial "):
            key=name.split(".")[0]
            seen.add(int(value.split()[1]))
            x,y,w,h=map(float,rows[key+".panel"].split())
            assert x>=480 and x+w<=640 and 0<=y and y+h<=60,(value,x,y,w,h)
            assert rows[key+".opacity"]=="ui_boss"
    assert seen==set(ui.COUNSEL)=={7,15,16,20}


if __name__=="__main__":
    width,height,layout=ui.pack()
    bounds(width,height,layout)
    count=lettering(width,height,layout)
    summit()
    print(f"{len(layout)} crops, {count} labels clear on all edges, {len(ui.COUNSEL)} cues in upper right")
