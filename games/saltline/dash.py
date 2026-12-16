"""The Saltline instrument sheet. Regenerate with python3 -B games/saltline/dash.py."""
from html import escape
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
PAPER="f8f6ea"
ASH="b9c9cc"
NIGHT="071321"
RUST="ff6334"
SUN="ffc35d"
ICE="74e2cf"
ALERT="ff7058"
SANS="Nimbus Sans"
NARROW="Nimbus Sans Narrow"
MONO="Noto Sans Mono"


def text(x,y,size,label,ink=PAPER,spacing=0,face=SANS,align="start",weight=700):
    return (f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
            f'font-family="{face}" font-weight="{weight}" letter-spacing="{spacing}" xml:space="preserve" '
            f'fill="#{ink}">{escape(label)}</text>')


def box(x,y,w,h,ink=NIGHT,alpha=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{ink}" opacity="{alpha}"/>'


def slash(x,y,w,h,ink=RUST):
    return f'<path d="M{x+14} {y}h{w}l-14 {h}h-{w}z" fill="#{ink}"/>'


def beacon(x,y,k=1):
    # Three running waves and the white notch on the dispatcher's flag.
    return (f'<g transform="translate({x} {y}) scale({k})">'+
            '<path d="M0 0H63L47 47H0Z" fill="#ff6334"/>'+
            '<path d="M9 34L19 12H27L17 34ZM22 34L32 12H40L30 34ZM35 34L45 12H53L43 34Z" fill="#071321"/></g>')


def key(x,y,w,label,ink=PAPER,fill=NIGHT):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="40" fill="#{fill}" rx="4"/>'+
            text(x+w/2,y+28,23,label,ink,1,SANS,"middle"))


def intro():
    return (beacon(2,3)+text(84,36,26,"NORTH REACH",PAPER,4)+
            box(341,12,2,27,ASH,.65)+text(372,35,23,"RECOVERY  07",ASH,2,MONO)+
            '<g transform="translate(0 233) skewX(-8)">'+
            text(-4,0,166,"SALTLINE",PAPER,-3,NARROW)+'</g>'+
            box(2,285,70,6,RUST)+text(1,349,38,"01    THE CAUSEWAY",SUN,2,NARROW)+
            text(0,412,31,"An ambulance is slipping into the sea.",PAPER,0,SANS,weight=400)+
            text(0,454,31,"Pull it onto dry road in two minutes.",PAPER,0,SANS,weight=400)+
            box(2,527,417,82,RUST)+key(19,548,109,"ENTER")+text(157,580,27,"RESPOND",NIGHT,3)+
            '<path d="M365 552L383 568L365 584" stroke="#071321" stroke-width="6" fill="none"/>'+
            box(2,719,622,2,ASH,.55)+
            text(2,772,26,"W A S D",PAPER,2)+text(151,772,26,"Drive",ASH)+
            text(330,772,26,"SPACE",PAPER,2)+text(468,772,26,"Brake",ASH)+
            text(2,821,26,"E  /  Q",PAPER,2)+text(151,821,26,"Winch",ASH)+
            text(330,821,26,"I  /  K",PAPER,2)+text(468,821,26,"Crew winch",ASH)+
            text(2,889,22,"C  Camera    V  Cab    R  Retry    H  HUD",ASH,0,MONO))


# World value 'prompt' selects one row. The key is part of the prompt.
PROMPTS=[
    ("W","Drive to the slipway",PAPER),
    ("A / D","Steer along the causeway",PAPER),
    ("W","Keep your speed across the break",SUN),
    ("W","Follow the road down to the pier",PAPER),
    ("SPACE","Brake now and hold to stop",SUN),
    ("SPACE","Hold until you stop",SUN),
    ("W","Move closer to the ambulance",PAPER),
    ("S","Reverse to make room for the line",SUN),
    ("W + A","Ease forward and steer left",SUN),
    ("W + D","Ease forward and steer right",SUN),
    ("SPACE + E","Hold to attach the winch",ICE),
    ("SPACE + E","Stay on the brake and reel in",ICE),
    ("S + E","Reverse slowly while reeling in",SUN),
    ("SPACE","Stop and hold both vehicles",ICE),
    ("Q","Ease the load before the line snaps",ALERT),
    ("S","Back up for a clear line",SUN),
    ("SPACE","Brake to connect the winch",PAPER),
    ("SPACE","Hold steady",ICE),
    ("W","Approach the marked zone",PAPER),
    ("S","Reverse away from the water",ALERT),
    ("SPACE + I","Stay on the brake and reel in",ICE),
    ("S + I","Reverse slowly while reeling in",SUN),
    ("K","Ease the load before the line snaps",ALERT),
    ("SPACE","Brake before the slack runs out",SUN),
]


def advice(keys,label,colour):
    return (box(0,0,816,82,NIGHT,.91)+box(0,0,6,82,colour)+
            key(26,21,159,keys,NIGHT,colour)+text(210,52,30,label,PAPER))


def figures(size,w,h,ink=PAPER):
    return ''.join(text((i+.5)*w,.5*h+.339*size,size,str(i),ink,0,NARROW,"middle") for i in range(10))


def dial():
    return (box(0,0,324,106,NIGHT,.86)+box(0,0,6,106,RUST)+
            beacon(25,19,.58)+text(75,41,20,"NORTH REACH",ASH,3)+
            text(27,85,29,"TOW POINT",PAPER,0,NARROW)+
            text(285,84,21,"M",SUN))


def timer():
    return (box(0,0,237,85,NIGHT,.86)+
            '<path d="M42 20v7m-6 -7h12M52 32L58 26M42 36v9l6 5" stroke="#ffc35d" stroke-width="4" fill="none"/>'+
            '<circle cx="42" cy="45" r="18" stroke="#ffc35d" stroke-width="4" fill="none"/>'+
            box(142,31,6,6,PAPER)+box(142,48,6,6,PAPER)+
            box(0,81,237,4,"33424d"))


def tach():
    return (box(0,0,287,125,NIGHT,.79)+
            text(194,86,23,"KM/H",ASH,1)+box(22,99,238,5,"455461"))


def line():
    return (box(0,0,354,150,NIGHT,.9)+box(0,0,354,4,ICE)+
            text(24,43,22,"WINCH",ASH,3)+text(300,42,22,"kN",PAPER,0)+
            box(265,37,5,5,PAPER)+box(24,62,306,8,"435461")+
            box(272,55,3,23,ALERT)+text(24,117,22,"LINE",ASH,3)+
            box(154,111,5,5,PAPER)+text(197,117,21,"M",PAPER)+
            text(239,116,22,"E / Q",ICE,1,MONO))


def verdict(header,detail,ink):
    return (beacon(0,0,.8)+text(67,28,21,"RECOVERY  07    /    REPORT",ASH,2)+
            text(0,139,92,header,ink,0,NARROW)+box(4,170,73,6,ink)+
            text(1,233,29,detail,PAPER,0,SANS,weight=400))


def tiles():
    # The art is authored at 1920 × 1080. The whole sheet fits in 4 megapixels.
    yield "shade",320,8,'<rect width="320" height="8" fill="url(#shadow)"/>'
    yield "intro",753,907,intro()
    yield "range",324,106,dial()
    yield "time",237,85,timer()
    yield "speed",287,125,tach()
    yield "tow",354,150,line()
    yield "large",570,93,figures(96,57,93)
    yield "medium",330,63,figures(56,33,63)
    yield "small",260,46,figures(40,26,46)
    yield "sun",260,46,figures(40,26,46,SUN)
    yield "gear",80,43,box(0,0,40,43,RUST)+box(40,0,40,43,SUN)+text(20,33,30,"D",NIGHT,0,NARROW,"middle")+text(60,33,30,"R",NIGHT,0,NARROW,"middle")
    for colour in (RUST,SUN,ICE,ALERT):
        yield colour,48,16,box(0,0,48,16,colour)
    for i,arguments in enumerate(PROMPTS):
        yield "prompt"+str(i),816,82,advice(*arguments)
    for i,(label,message,colour) in enumerate([
        ("AMBULANCE SAFE","Four wheels on dry road. Both vehicles secured.",ICE),
        ("UNIT DOWN","Keep the truck upright and out of the water.",ALERT),
        ("LINE PARTED","Avoid a hard pull after paying out slack.",ALERT),
        ("TIME EXPIRED","The slipway is under water. Make another run.",SUN)
    ],1):
        yield "end"+str(i),799,248,verdict(label,message,colour)
    yield "score",370,76,text(0,49,26,"SCORE",ASH,2)
    yield "retry",666,115,(key(0,4,50,"R",NIGHT,SUN)+text(70,35,27,"Retry")+
                           key(206,4,111,"ENTER",NIGHT,PAPER)+text(333,35,27,"File report")+
                           text(0,103,23,"ESC    Exit",ASH,0,MONO))
    yield "filed",657,62,text(0,42,27,"REPORT FILED     /     ESC    EXIT",ICE,2)
    yield "crew",354,46,box(0,0,354,46,NIGHT,.88)+text(25,31,20,"CREW 02    /    WINCH",SUN,2,MONO)
    yield "second",108,42,box(0,0,108,42,NIGHT)+text(12,30,22,"I / K",SUN,1,MONO)


def pack():
    """Pack along the lowest edge, leaving a four-pixel sampling gutter."""
    sprites=sorted(tiles(),key=lambda item:-item[2])
    def fit(width):
        starts={4}
        out={}
        for name,w,h,drawing in sprites:
            def surface(x):
                return max((b+d+4 for a,b,c,d,_ in out.values() if a<x+w+4 and a+c+4>x),default=4)
            y,x=min((surface(x),x) for x in starts if x+w+4<=width)
            out[name]=(x,y,w,h,drawing)
            starts.add(x+w+4)
        return width,max(y+h+4 for _,y,_,h,_ in out.values()),out
    w,h,layout=min((fit(size) for size in range(1664,4097,32)),key=lambda t:t[0]*t[1])
    if w*h>4194304:
        raise ValueError(f"Oversize sheet {w} × {h}")
    return w,h,layout


def bake(output):
    w,h,layout=pack()
    items="".join(f'<svg x="{x}" y="{y}" width="{width}" height="{height}" overflow="hidden">{content}</svg>'
                  for x,y,width,height,content in layout.values())
    art=f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">
<defs><linearGradient id="shadow">
<stop offset="0" stop-color="#04101c" stop-opacity=".96"/>
<stop offset=".48" stop-color="#04101c" stop-opacity=".82"/>
<stop offset="1" stop-color="#04101c" stop-opacity="0"/>
</linearGradient></defs>
{items}</svg>"""
    subprocess.run(["rsvg-convert","-o",output],input=art.encode(),check=True)
    print(f"{w} × {h}, {len(layout)} sprites")


VALUES=("display prompt kph reverse revs clock_min clock_sec clock_bar range "
        "winch winch_whole winch_frac line_whole line_frac line_bar "
        "danger stable verdict buttons points hud operator report_fade report_age").split()


def build(path,lines):
    shutil.copy(HERE/"dash.png",path/"models/dash.png")
    lines.append("world.atlas models/dash.png")
    lines.extend(f"value.{key} 0" for key in VALUES)
    _,_,tileset=pack()
    def panel(n,key,x,y,show,width=None,height=None,mode=None,cells=1):
        left,top,w,h,_=tileset[key]
        rect=(x,y,width or w,height or h)
        lines.extend([f"{n}.panel "+" ".join(f"{v/3:.7f}" for v in rect),
                      f"{n}.crop {left} {top} {w//cells} {h}",f"{n}.show {show}"])
        if mode:
            lines.append(f"{n}.{mode}")
        if n>=860:
            lines.append(f"{n}.opacity report_fade")
    def digits(n,key,x,y,show,name,count):
        panel(n,key,x,y,show,tileset[key][2]*count//10,mode=f"digits {name} {count}",cells=10)
    idle="display 0"
    driving="display 1"
    panel(810,"shade",0,0,idle,1110,1080)
    panel(811,"intro",94,86,idle)
    panel(812,"range",56,52,driving)
    digits(813,"sun",252,102,driving,"range",3)
    panel(814,"time",1627,52,driving)
    digits(815,"medium",1695,64,driving,"clock_min",2)
    digits(816,"medium",1780,64,driving,"clock_sec",2)
    panel(817,SUN,1627,133,driving,237,4,"fill clock_bar x")
    panel(818,"speed",56,905,driving)
    digits(819,"large",69,908,driving,"kph",3)
    panel(820,"gear",264,919,driving,40,43,"frame reverse 2",2)
    panel(821,RUST,78,1004,driving,238,5,"fill revs x")
    panel(822,"tow",1510,880,"winch")
    digits(823,"small",1719,887,"winch","winch_whole",2)
    digits(824,"small",1781,887,"winch","winch_frac",1)
    digits(825,"small",1611,962,"winch","line_whole",2)
    digits(826,"small",1671,962,"winch","line_frac",1)
    panel(827,ICE,1534,942,"winch",306,8,"fill line_bar x")
    panel(828,ALERT,1534,942,"danger",306,8,"fill line_bar x")
    panel(829,"crew",1510,156,"operator")
    for i in range(len(PROMPTS)):
        panel(830+i,"prompt"+str(i),552,948,f"prompt {i+1}")
    panel(854,"second",1737,966,"operator")
    panel(855,ICE,552,1026,"stable",816,4,"fill stable x")
    panel(860,"shade",0,0,"verdict",1230,1080)
    for i in range(1,5):
        panel(860+i,"end"+str(i),98,252,f"verdict {i}")
    panel(865,"score",98,526,"verdict 1")
    digits(866,"medium",226,528,"verdict 1","points",4)
    panel(867,"retry",98,685,"buttons 1")
    panel(868,"filed",98,685,"buttons 2")


if __name__=="__main__":
    bake(HERE/"dash.png")
