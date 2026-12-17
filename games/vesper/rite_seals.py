"""Print the thorns, quills and seal used on the stone before a strike.

The project includes the resulting PNG. Only a new engraving needs librsvg.
"""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import subprocess

HERE=Path(__file__).parent
INK="150718"
OXIDE="510816"
RUBY="af1021"
SCARLET="ed2727"
CINDER="ff6637"
GILT="ffc078"


def path(d,fill="none",stroke="none",width=1,opacity=1):
    return (f'<path d="{d}" fill="{fill if fill=="none" else "#"+fill}" '
            f'stroke="{stroke if stroke=="none" else "#"+stroke}" '
            f'stroke-width="{width}" opacity="{opacity}" stroke-linejoin="round" '
            'stroke-linecap="round"/>')


def circle(x,y,r,colour,stroke="none",width=1,opacity=1):
    fill="none" if colour=="none" else "#"+colour
    line="none" if stroke=="none" else "#"+stroke
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{line}" '
            f'stroke-width="{width}" opacity="{opacity}"/>')


def cut(d,layers):
    return "".join(path(d,stroke=c,width=w,opacity=a) for c,w,a in layers)


def group(inside,pose):
    return f'<g transform="{pose}">{inside}</g>'


def grit(rng,x,y,rx,ry,count):
    flakes=[]
    for i in range(count):
        u=rng.triangular(-1,1,0)
        v=rng.triangular(-1,1,0)
        size=rng.uniform(.9,6.65)*(1-.32*abs(u))
        chips=path("M0 -1 L.34 -.1 -.19 1 -.26 .18Z",
                   rng.choice([OXIDE,INK,SCARLET,CINDER,RUBY]))
        flakes.append(group(chips,f"translate({x+u*rx:.2f} {y+v*ry:.2f}) "
                            f"rotate({rng.randrange(360)}) scale({size:.2f})"))
    return "".join(flakes)


def briar(rng):
    # The upper edge faces the unthreatened side. The polished thorn
    # sweeps down towards the attacker on the inside of the arc.
    a=grit(rng,512,259,506,178,480)
    for i in range(24):
        x=rng.uniform(60,945)
        y=208+.000207*(512-x)**2
        span=rng.uniform(31,157)
        end=x+rng.uniform(-50,50)
        a+=cut(f"M{x:.2f} {y:.2f}l{rng.uniform(-20,20):.2f} {span*.25:.2f}"
               f"L{end:.2f} {y+span*.43:.2f}l6 {span*.078:.2f} "
               f"{rng.uniform(-15,15):.2f} {span*.29:.2f}",
               [(INK,rng.uniform(2,7),.67),(RUBY,1,.6)])
    vein="M9 269 Q512 147 1015 269"
    a+=cut(vein,[(INK,127,.126),(OXIDE,84,.2),(INK,51,.77),(RUBY,29,.94),
                (SCARLET,15,1),(CINDER,5,.9)])
    for sign in (-1,1):
        half=path("M4 -18 Q204 -12 492 60 Q250 8 51 24 Q91 29 141 61 "
                  "Q95 45 13 40Z",RUBY,INK,4)
        half+=path("M38 5 Q201 -3 464 54 Q211 10 38 14Z",CINDER)
        half+=cut("M41 -37 Q117 -5 212 -26 T437 32",
                  [(INK,16,.91),(RUBY,8,1),(SCARLET,3,.9)])
        for k in range(3):
            leaf=path("M-24 0Q35 8 88 71Q44 48 10 54Q31 44 -24 0Z",RUBY,INK,6)
            leaf+=path("M-14 3Q13 11 76 63Q44 44 31 44Z",CINDER)
            leaf+=circle(29,20,7,INK,SCARLET,4)
            x=106+130*k
            half+=group(leaf,f"translate({x} {round(.000224*x*x)})")
        half+=path("M28 -22Q63 -87 146 -60Q93 -61 52 -1Z",RUBY,INK,5)
        half+=path("M35 -22Q78 -71 125 -62Q86 -66 35 -17Z",SCARLET)
        a+=group(half,f"translate(512 208) scale({sign} 1)")
    thorn="M512 135Q538 181 580 203Q522 244 512 377Q502 244 444 203Q487 178 512 135Z"
    a+=path(thorn,OXIDE,INK,10)
    a+=path("M512 146Q527 189 565 203Q517 231 512 350Q506 221 460 203Z",RUBY,SCARLET,4)
    a+=path("M512 161L530 204L512 284L493 204Z",CINDER)
    a+=path("M512 173L519 203L512 242L504 203Z",GILT)
    return a


def quill(rng):
    # The paired sections echo the feathers in the west and east streets.
    a=grit(rng,252,268,252,239,236)
    a+=cut("M256 49Q255 258 256 456",[(OXIDE,86,.18),(INK,28,.8),(RUBY,18,.97)])
    for sign in (-1,1):
        wing=path("M0 29C6 137 153 212 184 344Q121 273 63 282"
                  "Q94 326 166 383Q81 361 20 307Q23 247 0 217Z",OXIDE,INK,11)
        wing+=path("M0 32C34 166 140 207 182 335Q103 235 9 223Z",SCARLET)
        wing+=path("M22 124Q48 180 128 238Q53 188 27 206Z",CINDER)
        wing+=path("M36 246Q87 238 172 322Q112 270 57 275L42 272Z",RUBY)
        wing+=path("M32 269Q79 331 151 374Q82 350 31 295Z",SCARLET)
        wing+=cut("M22 312Q56 389 145 401Q78 378 78 414",
                  [(INK,14,.77),(RUBY,7,1),(CINDER,2,1)])
        wing+=circle(78,416,10,CINDER,INK,4)
        a+=group(wing,f"translate(256 0) scale({sign} 1)")
    a+=path("M256 34L274 263L256 464L238 263Z",SCARLET,INK,5)
    a+=path("M256 65L264 254L256 404L248 254Z",CINDER)
    a+=path("M256 96L260 215L256 250L252 215Z",GILT)
    a+=circle(256,291,32,INK,RUBY,7)
    a+=path("M256 266Q284 312 256 313Q228 312 256 266Z",CINDER)
    return a


def rose(rng):
    a=grit(rng,256,256,250,250,260)
    for r,colour,w in [(184,INK,27),(193,RUBY,7),(180,CINDER,4),(118,OXIDE,9),(96,SCARLET,3)]:
        a+=circle(256,256,r,"none",colour,w)
    for i in range(10):
        petal=path("M0 -226Q14 -173 53 -163Q8 -153 0 -81Q-8 -153 -53 -163Q-14 -173 0 -226Z",
                   OXIDE,INK,5)
        petal+=path("M0 -211Q5 -163 30 -163Q4 -163 0 -111Q-4 -163 -30 -163Q-5 -163 0 -211Z",
                    SCARLET,RUBY,4)
        petal+=path("M0 -193L8 -163L0 -143L-8 -163Z",CINDER)
        a+=group(petal,f"translate(256 256) rotate({36*i})")
    for i in range(36):
        angle=i*tau/36
        a+=circle(256+214*cos(angle),256+214*sin(angle),2 if i%3 else 5,RUBY)
    return a


def print_plate():
    rng=Random(13981)
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" '
         'viewBox="0 0 1024 1024">'+briar(rng)+group(quill(rng),"translate(0 512)")+
         group(rose(rng),"translate(512 512)")+'</svg>')
    subprocess.run(["rsvg-convert","-o",HERE/"rite_seals.png"],input=svg.encode(),check=True)


if __name__=="__main__":
    print_plate()
