"""One engraved interface printed in four district-specific editions."""
from pathlib import Path
from math import cos, sin, tau

from dial import title,meter,opponent,pause,cinema,tideclock,finial
from engraver import (Press,PAPER,GOLD,ICE,SALT,INK,SERIF,ROMAN,SANS,SHADOW,
                      group,rect,line,ring,type_line,divider,verify)
from relief import Surface
from shoal import chapters


VERBS=[
    "Rest at the pump and save",
    "Defeat the watch to free the brake",
    "Open the lower stair",
    "Release the dock chain",
    "Take the salvage",
    "Turn the tide wheel",
    "A nearby enemy keeps watch",
    "Ascend the stair",
    "Cast at the far ring",
    "Face the ring across the gap",
    "Barred from above. Try the west stair.",
    "Release both chains in the dock",
    "Find the brass wheel before the gate"
]
LESSONS={
    1:"Aim at an enemy or the far ring.",
    2:"The hook slips. Cast as she sings.",
    3:"R  /  LT      Pull the shield aside.",
    4:"The tide returns you to the last landing.",
    5:"Progress saved. Medicine refilled. The watch returns.",
    6:"Face a nearby foe to lock on.",
    14:"An extra vial. Carry four doses of medicine.",
    15:"An iron heart. Your life increases.",
    16:"Honed steel. Your cuts strike harder.",
    17:"The lower stair is open.",
    18:"One dock chain remains.",
    19:"The gate is rising.",
    20:"The tide has lifted the upper gate.",
}
HINTS=[
    "W A S D    Move      ·      Mouse    Look      ·      Shift    Run",
    "Left stick    Move      ·      Right stick    Look      ·      East    Run",
    "F  /  R3     Lock on       ·       J  /  RB     Strike",
    "Space  /  A     Evade just before the blow.",
    "Q  /  LB     Drink medicine while you have space.",
    "K  /  RT     Commit to a heavy cut.",
    "R  /  LT     Hook the shield. Strike before it returns.",
    "Space  /  A     Evade across the gunner’s aim.",
    "R  /  LT     Catch her heart while she sings.",
    "She reels. Strike now.",
    "Space  /  A     Evade through the rising wave.",
    "G  /  D-pad down     Hold for directions.",
    "The western stair runs beneath the warning bell.",
    "Release one chain on each side dock.",
    "The lifeboat marks a cache of salvage.",
    "E  /  Y     Rest at a lantern pump to save.",
    "The bright ring will carry your weight.",
    "P  /  BACK     See controls and pause.",
    "A clean escape restores stamina.",
]
TASKS=[
    "Cross to the far quay",
    "Clear the watch and turn the wheel",
    "Take the stair behind the gate",
    "Find the bell on the west stair",
    "Reach the upper landing across the breach",
    "Open the lower stair from above",
    "Climb past the pillars to the upper wheel",
    "Release the port chain on the west dock",
    "Release the starboard chain on the east dock",
    "Turn the wheel above the dock",
    "Reach the last pump",
    "Enter the Widow’s Sound",
    "Break her song with the harpoon",
    "Strike while she reels",
    "Wait for an opening"
]


def inscription(press):
    for i,stage in enumerate(chapters()):
        plate=rect(0,0,292,49,"url(#shade)")
        plate+=type_line(146,12,["I","II","III","IV"][i],8,GOLD,ROMAN,tracking=1.3)
        plate+=divider(38,15,216)
        plate+=type_line(146,35,stage["name"],16.63,PAPER,SERIF,tracking=1.19)
        plate+=divider(31,42,230)
        press.center("port"+str(i),37,292,49,plate,show=f"port {i+1}",alpha="wash")
    press.die("notice",211,19,rect(0,0,211,19,"url(#coal)"),2)
    press.send("notice",115,65,size=(410,25),show="notice",alpha="wash")
    for i,label in LESSONS.items():
        press.center("news"+str(i),68,371,19,
            type_line(185.5,13,label,8.94,PAPER if i<14 else GOLD,ROMAN,tracking=.07),
            scale=2,show=f"notice {i}",alpha="wash")
    # Keep prompts and teaching messages in the same slot. A nearby use
    # action always takes precedence over a reminder about the controls.
    press.die("message",248,23,rect(0,0,248,23,"url(#coal)"),2)
    press.send("message",112,274,size=(416,27),show="message")
    for i,label in enumerate(VERBS,1):
        key="E  /  Y" if i in (1,3,4,5,6,8) else "R  /  LT" if i==9 else ""
        text=type_line(168,14.2,(key+"      "if key else "")+label,10.06,PAPER,ROMAN,weight=550)
        text+=divider(49,20,238)
        press.center("verb"+str(i),277,336,21,text,show=f"verb {i}")
    for i,label in enumerate(HINTS,1):
        text=type_line(191,13.4,label,9.21,GOLD if i in (9,10,11) else PAPER,weight=550)
        press.center("hint"+str(i),277,382,21,text,scale=2,show=f"hint {i}")
    press.center("clean",98,147,17,type_line(73.5,12,"CLEAN ESCAPE",7.17,ICE,SANS,
                 tracking=1.18),show="clean",alpha="clean")
    route=rect(0,0,394,48,"url(#shade)")
    route+=divider(26,3,342)+divider(26,44,342)
    route+=type_line(197,16,"S O U N D I N G S",6.99,ICE,SANS,tracking=1)
    route+=group(48,24,tideclock(12))
    press.center("course",58,394,48,route,show="guide")
    arrows=""
    for i in range(16):
        point=line("M0 -9L6 5L0 2L-6 5Z",GOLD,.73,"#dab775")
        arrows+=group(i*28+14,14,point,angle=i*22.5)
    press.die("bearing",448,28,arrows)
    press.send("bearing",454,68,size=(28,28),show="guide",control="frame ui_direction 16")
    for i,label in enumerate(TASKS,1):
        press.center("task"+str(i),78,319,19,type_line(159.5,13,label,9.51,PAPER,ROMAN),
                     scale=2,show=f"goal {i}")


def relevant(name,chapter):
    if name.startswith("line") and name[4:].isdigit():
        return int(name[4:]) in ((1,2,3),(4,),(5,),range(6,16))[chapter]
    if name in ("masthead","begin","monogram"):return chapter==0
    if name in ("hold","cut","choice","boss","boss_bar","high0","high1","hint9","hint10","hint11"):
        return chapter==3
    if name.startswith("port"):return name=="port"+str(chapter)
    if name.startswith("task"):
        return int(name[4:])in ((1,2,3),(3,4,5,6,7),(3,8,9,10),(11,12,13,14,15))[chapter]
    return True


def watchface(chapter):
    out=Press()
    out.defaults=dict(title=1,invite=1,play=0,heart=0,hp=1,damage=1,breath=1,line=1,
                      scar=0,duel=0,boss=0,lock=0,rival=0,phase=0,enemy=0,film=0,
                      box=0,voice=0,caption=0,fade=0,choice=0,end=0,
                      endfade=0,pause=0,port=0,notice=0,wash=0,guide=0,
                      clean=0,message=0,verb=0,hint=0,goal=0,direction=0,
                      stick=0)
    title(out);meter(out);opponent(out);inscription(out);cinema(out);pause(out)
    if chapter!=0:out.defaults.update(title=0,invite=0,film=1,box=1)
    out.items={k:v for k,v in out.items.items() if relevant(k,chapter)}
    out.draws=[row for row in out.draws if row[0]in out.items]
    return out


def focus(models):
    # Four small inlaid wedges, held at a fixed distance from the lens.
    m=Surface()
    for i in range(4):
        a=tau*i/4
        def at(x,y):
            return ((x*cos(a)-y*sin(a))*.001,(x*sin(a)+y*cos(a))*.001,0)
        m.tri(at(-5.8,20),at(0,9),at(5.8,20),double=True)
    m.write(models,"watch_lock","Four bone inlays on the focus ring")


def art(models):
    for i in range(len(chapters())):
        name=f"watchface{i}.png"
        atlas=Path(__file__).with_name(name).read_bytes()
        verify(atlas,watchface(i).svg())
        (models/name).write_bytes(atlas)
    focus(models)


def place(site,layout):
    watchface(site.index).world(site)
    site.body(7630,"watch_lock",colour=(.98,.916,.742),glow=(1.017,.879,.613))
