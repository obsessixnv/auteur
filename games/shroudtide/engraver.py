"""Assemble the original vector plates used on the 640 by 360 stage."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from xml.sax.saxutils import escape
import argparse
import struct
import subprocess
import zlib


HERE=Path(__file__).resolve().parent
PAPER="#f2ead8"
GOLD="#dfb679"
ICE="#a2dcd9"
SALT="#c3bbb0"
INK="#091012"
SERIF="Noto Serif Display"
ROMAN="Noto Serif"
SANS="Noto Sans"
SHADOW="#06090a"


def paint(name,*stops,radial=False,axis="y"):
    key="radialGradient" if radial else "linearGradient"
    p="" if radial else f' x2="{"100%"if axis=="x"else "0"}" y2="{"100%"if axis=="y"else "0"}"'
    s=f'<{key} id="{name}"{p}>'
    for k,color,alpha in stops:
        s+=f'<stop offset="{k}" stop-color="{color}" stop-opacity="{alpha}"/>'
    return s+f'</{key}>'


def pigments():
    return "".join((
        paint("shade",(0,INK,.89),(.57,INK,.824),(1,INK,0),radial=True),
        paint("cinder",(0,"#8e2924",.02),(.59,"#791818",0),(1,"#b73018",.83),radial=True),
        paint("coal",(0,INK,0),(.18,INK,.77),(.82,INK,.77),(1,INK,0),axis="x"),
        paint("shadeout",(0,SHADOW,.924),(.56,SHADOW,.732),(1,SHADOW,0),axis="x"),
        paint("patina",(0,"#ffe5ae",.04),(.24,"#b39261",.814),(.5,"#ffd48c",1),
              (.76,"#b39261",.814),(1,"#ffe5ae",.04),axis="x"),
        paint("gold",(0,"#ffffed",1),(.45,"#dcc19a",1),(.65,"#af814d",1),(1,"#edd3a3",1)),
        paint("marble",(0,"#fcfbed",1),(.56,"#f1e8d1",1),(.74,"#d4c7aa",1),(1,"#927962",1)),
        paint("blood",(0,"#ffad82",1),(.15,"#e74f38",1),(.77,"#b12925",1),(1,"#751415",1)),
        paint("air",(0,"#dbdd9b",1),(.27,"#accb8e",1),(.76,"#6b9868",1),(1,"#397162",1)),
        paint("lift",(0,"#c7fcfa",1),(.48,"#82cbd1",1),(1,"#389fac",1)),
        paint("black",(0,SHADOW,.93),(.87,SHADOW,.876),(1,SHADOW,.793)),
        paint("wolf",(0,SHADOW,0),(.36,SHADOW,.54),(.78,SHADOW,.77),(1,SHADOW,.926))))


def group(x,y,body,*,scale=1,angle=0,alpha=1):
    return f'<g transform="translate({x} {y}) rotate({angle}) scale({scale})" opacity="{alpha}">{body}</g>'


def rect(x,y,w,h,fill=INK,alpha=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" opacity="{alpha}"/>'


def line(path,colour=GOLD,width=.6,fill="none",alpha=1):
    return (f'<path d="{path}" stroke="{colour}" stroke-width="{width}" fill="{fill}" '
            f'stroke-linecap="round" stroke-linejoin="round" opacity="{alpha}"/>')


def ring(x,y,r,colour=GOLD,width=.6,fill="none",alpha=1):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{colour}" '
            f'stroke-width="{width}" opacity="{alpha}"/>')


def type_line(x,y,label,px,colour=PAPER,font=SANS,*,weight=500,tracking=0,
              align="middle",shadow=.86,italic=False):
    style=f'font-family="{font}" font-size="{px}" font-weight="{weight}" letter-spacing="{tracking}"'
    if italic:style+=' font-style="italic"'
    def letters(a,b,fill,outline,stroke,alpha):
        return (f'<text x="{a}" y="{b}" {style} text-anchor="{align}" fill="{fill}" '
                f'stroke="{outline}" stroke-width="{stroke}" stroke-linejoin="round" '
                f'opacity="{alpha}">{escape(str(label))}</text>')
    result=letters(x,y+.67,SHADOW,SHADOW,1.43,shadow)if shadow else ""
    return result+letters(x,y,colour,"none",0,1)


def divider(x,y,w):
    return rect(x,y,w,.61,"url(#patina)")


@dataclass
class Print:
    name:str
    w:int
    h:int
    ink:str
    scale:int=3
    x:int=0
    y:int=0


class Press:
    def __init__(self):
        self.items={}
        self.draws=[]
        self.defaults={}

    def die(self,name,w,h,image,scale=3):
        if name in self.items:raise ValueError(name)
        self.items[name]=Print(name,w,h,image,scale)

    def send(self,name,x,y,*,size=None,show=None,alpha=None,control=None):
        die=self.items[name]
        u,v=(die.w,die.h)if size is None else size
        if not (x>=0 and y>=0 and x+u<=640 and y+v<=360):
            raise ValueError(f"{name} outside film")
        self.draws.append((name,(x,y,u,v),show,alpha,control))

    def panel(self,name,x,y,w,h,image,*,scale=3,**fields):
        self.die(name,w,h,image,scale)
        self.send(name,x,y,**fields)

    def center(self,name,y,w,h,image,**fields):
        self.panel(name,(640-w)/2,y,w,h,image,**fields)

    def arrange(self):
        ordered=sorted(self.items.values(),key=lambda d:(-d.h*d.scale,-d.w*d.scale,d.name))
        choices=[]
        for width in range(2048,4097,64):
            shelves=[]
            place={}
            bottom=0
            for d in ordered:
                w,h=d.w*d.scale+4,d.h*d.scale+4
                if w>width:break
                options=[r for r in shelves if r[0]+w<=width and r[2]>=h]
                if not options:
                    options=[[0,bottom,h]]
                    shelves.append(options[0])
                    bottom+=h
                column=min(options,key=lambda r:(r[2],width-r[0]-w))
                place[d.name]=column[0]+2,column[1]+2
                column[0]+=w
            if len(place)==len(ordered) and bottom<=4096:choices.append((width*bottom,width,bottom,place))
        if not choices:raise ValueError("plate size")
        pixels,w,h,placement=min(choices)
        if pixels>8388608:raise ValueError(f"atlas needs {pixels} px")
        for key,(x,y) in placement.items():
            die=self.items[key]
            die.x=x;die.y=y
        return w,h

    def svg(self,debug=False):
        w,h=self.arrange()
        data=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        data+='<defs>'+pigments()+'</defs>'
        if debug:data+=rect(0,0,w,h,"#415052")
        for d in self.items.values():
            if debug:data+=rect(d.x,d.y,d.w*d.scale,d.h*d.scale,"#192532")
            data+=group(d.x,d.y,d.ink,scale=d.scale)
        return data+'</svg>'

    def proof(self,keys):
        result='<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 640 360">'
        result+='<defs>'+pigments()+'</defs>'+rect(0,0,640,360,"#435155")
        for name,(x,y,w,h),show,alpha,control in self.draws:
            if name not in keys:continue
            d=self.items[name]
            result+=group(x,y,f'<g transform="scale({w/d.w} {h/d.h})">{d.ink}</g>')
        return result+"</svg>"

    def world(self,site):
        self.arrange()
        site.lines.append(f"world.atlas models/watchface{site.index}.png")
        site.values(self.defaults,"ui_")
        for id,(name,rect,show,alpha,control) in enumerate(self.draws,8000):
            d=self.items[name]
            site.lines.append(f"{id}.panel "+" ".join(map(str,rect)))
            # The engine advances by a single cell, not a whole horizontal strip.
            frames=1
            if control and control.startswith("digits "):frames=10
            if control and control.startswith("frame "):frames=int(control.split()[2])
            if d.w%frames:raise ValueError(f"{name} has a partial cell")
            site.lines.append(f"{id}.crop {d.x} {d.y} {d.scale*d.w//frames} {d.scale*d.h}")
            if show:site.lines.append(f"{id}.show ui_{show}")
            if alpha:site.lines.append(f"{id}.opacity ui_{alpha}")
            if control:site.lines.append(f"{id}.{control}")


def raster(svg):
    return subprocess.run(["rsvg-convert","--format","png"],input=svg.encode("utf-8"),
                           stdout=subprocess.PIPE,check=True).stdout


def imprint(payload,svg):
    # The source seal detects an outdated prebuilt plate on machines
    # without the fonts. No native rasterizer is required for a game build.
    seal=b"tEXtSource\0"+sha256(svg.encode("utf-8")).hexdigest().encode("ascii")
    block=struct.pack(">I",len(seal)-4)+seal+struct.pack(">I",zlib.crc32(seal))
    return payload[:33]+block+payload[33:]


def verify(png,svg):
    digest=sha256(svg.encode("utf-8")).hexdigest().encode("ascii")
    if len(png)>16777216 or b"tEXtSource\0"+digest not in png[:168]:
        raise ValueError("Rebuild the dial sheet with python3 games/shroudtide/engraver.py")


if __name__=="__main__":
    from instruments import watchface
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--chapter",type=int,choices=range(4))
    parser.add_argument("--proof",nargs="+")
    parser.add_argument("--layout",action="store_true")
    args=parser.parse_args()
    if (args.proof or args.layout) and not args.out:
        parser.error("put --proof and --layout previews in a separate --out file")
    for i in ([args.chapter or 0] if args.chapter is not None or args.out else range(4)):
        dest=args.out or HERE/f"watchface{i}.png"
        p=watchface(i)
        svg=p.proof(args.proof) if args.proof else p.svg(args.layout)
        data=imprint(raster(svg),svg)
        verify(data,svg)
        dest.write_bytes(data)
        print(dest.name,len(data),p.arrange(),len(p.draws),"panels")
