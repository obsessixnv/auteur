"""Print a single lossless atlas and the declarative screen for Saltwake."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path

from PIL import Image

from engraving import BRASS, DULL, GLINT, INK, PAPER, RED, SALT, SEA, S, blank, put, text, title
from instruments import cordial, gauge, guide, player_plate, target, threat, trauma, vow
import labels

ROOT = Path(__file__).resolve().parents[2]
VALUES = {
    "title":1, "play":0, "hp":1, "stamina":1, "boss":0, "bosshp":1, "lock":0,
    "bottles":3, "pause":0, "shade":0, "enemyhp":1, "posture":0, "enemy":0, "hurt":0,
    "boon":0, "danger":0, "harpoon":1, "cinema":0,
    "zone":0,"hint":0,"quest":0,"caption":0,"alert":0,"end":0,
}


@dataclass
class Panel:
    name: str
    art: Image.Image
    box: tuple
    alpha: str = ""
    condition: tuple = ()
    fill: str = ""


def draw(copy):
    panels=[]
    def place(name,art,x,y,alpha="",show=(),fill="",size=(),anchor="cc"):
        w,h=size or (art.width/S,art.height/S)
        # Supersample type on the same grid as the full-resolution gauges.
        # Printed cards are packed at a little above 720p. Preserve the
        # full 1080p grid on dialogue, weapon labels and the title.
        role=name.split()[0]
        density={"guide":2.4, "zone":2.25, "hint":2.25, "alert":2.1, "end":2.25}.get(role,S)
        if not size and density < S:
            art=art.resize((round(w*density),round(h*density)),Image.Resampling.LANCZOS)
        x-=dict(l=0,c=w/2,r=w)[anchor[0]]
        y-=dict(t=0,c=h/2,b=h)[anchor[1]]
        if x<0 or y<0 or x+w>640.001 or y+h>360.001:
            raise ValueError(f"{name} outside the screen: {(x,y,w,h)}")
        for value in (alpha,show[0] if show else "",fill):
            assert not value or value in VALUES,value
        panels.append(Panel(name,art,(x,y,w,h),alpha,show,fill))

    place("blood",trauma(),320,180,"hurt",size=(640,360))
    black=blank(3,3,(1,4,7,255))
    place("shade",black,320,180,"shade",size=(640,360))
    place("top bar",black,320,19,"cinema",size=(640,38))
    place("bottom bar",black,320,341,"cinema",size=(640,38))

    place("instrument",player_plate(),5,6,"play",anchor="lt")
    for field,w,y,h,c in [("hp",137,17,5,"#c43732"),("stamina",106,26,3,"#6dc1ad"),
                          ("harpoon",76,33,2,"#e8c077")]:
        place(field,gauge(w,h,c),45,y,"play",fill=field,anchor="lt")
    for n in range(5):
        place(f"cordials {n}",cordial(n),46,333,"play",show=("bottles",n))
    for n in (1,2):
        place(f"vow {n}",vow(n==1),141,37,"play",show=("boon",n))
    place("unseen attack",threat(),320,248,"danger")

    for boss in (False,True):
        wid,h=(316,5) if boss else (147,3)
        field,vis=("bosshp","boss") if boss else ("enemyhp","lock")
        place(field+" base",target(boss),320,304,vis,anchor="ct")
        place(field,gauge(wid,h,"#bc3735"),320,324,vis,fill=field,anchor="ct")
        place(vis+" guard",gauge(wid,2,"#e0b664"),320,328+h,vis,fill="posture",anchor="ct")
    for i,name in enumerate(("Thrall","Warden","Pike","Bellfounder","Rain cantor"),1):
        place(name,text(name.upper(),10,"roman",PAPER,.94),320,314.3,"lock",show=("enemy",i))
    place("title",title(),320,13,"title",anchor="ct")
    for field,draw_label,x,y,anchor in [
        ("quest",labels.quest,640,22,"rc"),
        ("zone",labels.zone,320,65,"cc"),
        ("hint",labels.hint,320,285,"cc"),
        ("alert",labels.alert,320,67,"cc"),
        ("end",labels.ending,320,170,"cc"),
        ("caption",labels.caption,320,340,"cc"),
    ]:
        for i,value in enumerate(copy[field],1):
            if field=="hint" and value.lower().endswith("skip"):
                place("skip",draw_label(value),633,19,show=(field,i),anchor="rc")
            else:
                place(f"{field} {i}",draw_label(value),x,y,show=(field,i),anchor=anchor)
    place("guide backing",blank(3,3,(0,0,0,137)),320,180,"pause",size=(640,360))
    place("guide",guide(),320,180,"pause")
    return panels


def pack(panels):
    """Best-fit decreasing shelves. Choose the most compact legal width."""
    unique={id(p.art):p.art for p in panels}
    ordered=sorted(unique.values(),key=lambda i:(-i.height,-i.width))
    best=None
    pad=3
    for width in range(2048,4097,32):
        rows=[]
        positions={}
        bottom=0
        for img in ordered:
            height=img.height+pad*2
            span=img.width+pad*2
            candidates=[s for s in rows if s[1]>=height and s[0]+span<=width]
            if candidates:
                # Short labels can fill a space beside a tall panel. Save
                # the wide shelves for the next line of dialogue.
                shelf=min(candidates,key=lambda s:(-s[0],s[1]-height))
            else:
                if span>width:
                    break
                shelf=[0,height,bottom]
                rows.append(shelf)
                bottom+=height
            positions[id(img)]=(shelf[0]+pad,shelf[2]+pad)
            shelf[0]+=span
        else:
            if bottom<=4096 and (best is None or width*bottom<best[0]):
                best=(width*bottom,(width,bottom),positions)
    if not best or best[0]>8388608:
        raise ValueError(f"Screen sheet too large ({best and best[0]} pixels)")
    _,dims,positions=best
    atlas=Image.new("RGBA",dims)
    for symbol in ordered:
        # A filter footprint at the outer edge of a tile extends half a
        # texel into its neighbour. Extrude one ring into the 3-pixel gutter.
        x,y=positions[id(symbol)]
        w,h=symbol.size
        atlas.paste(symbol,(x,y))
        atlas.paste(symbol.crop((0,0,w,1)),(x,y-1))
        atlas.paste(symbol.crop((0,h-1,w,h)),(x,y+h))
        atlas.paste(atlas.crop((x,y-1,x+1,y+h+1)),(x-1,y-1))
        atlas.paste(atlas.crop((x+w-1,y-1,x+w,y+h+1)),(x+w,y-1))
    return atlas,positions


def build(dest,copy):
    dest=Path(dest)
    panels=draw(copy)
    atlas,positions=pack(panels)
    path=Path("models/hud/folio.png")
    (dest/path).parent.mkdir(exist_ok=True,parents=True)
    atlas.save(dest/path,compress_level=7)
    assert (dest/path).stat().st_size<=16*1024**2
    rows=[f"world.atlas {path.as_posix()}"]
    rows.extend(f"value.ui_{k} {v}" for k,v in VALUES.items())
    for i,p in enumerate(panels,50000):
        x,y=positions[id(p.art)]
        rows.append(f"{i}.panel "+" ".join(f"{n:.4f}".rstrip("0").rstrip(".") for n in p.box))
        rows.append(f"{i}.crop {x} {y} {p.art.width} {p.art.height}")
        if p.alpha:
            rows.append(f"{i}.opacity ui_{p.alpha}")
        if p.condition:
            k,n=p.condition
            rows.append(f"{i}.show ui_{k} {n}")
        if p.fill:
            rows.append(f"{i}.fill ui_{p.fill} x")
    (dest/"hud.world").write_text("\n".join(rows)+"\n",encoding="utf-8")
    print(f"{len(panels)} panels, {atlas.width} × {atlas.height}, {(dest/path).stat().st_size} bytes")
    return panels


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--text",type=Path,default=ROOT/"src/game/text.json")
    args=parser.parse_args()
    build(args.out,json.loads(args.text.read_text(encoding="utf-8")))
