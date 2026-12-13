"""Draw the garden in the camera's 640 by 360 design grid."""
from math import sin, cos, pi
from pathlib import Path
lines = ["# Hedge Bets", "world.gravity 0 0 0", "1.view 21.239311",
         "1.position 0 0 24","1.target 0 0 0"]
def emit(s): lines.append(s)
def value(name, val=0): emit(f"value.{name} {val}")
value("plot",1)
value("budget",9)
value("park",25)
for side in ("poppy","iris"):
    value(side+"_seeds",9)
    value(side+"_sealed",-1)
    value(side+"_patch")
    value(side+"_last")
for i in range(9): value("bed"+str(i))
def fmt(*args): return " ".join(f"{n:.8g}" for n in args)
def pos(x,y,z,hide=False):
    sc=(24-z)/960
    return fmt((x-320)*sc+(25 if hide else 0),(180-y)*sc,z)
def item(i,shape,x,y,z,c,hide=False,deg=0):
    emit(f"{i}.body static\n{i}.shape {shape}\n{i}.position {pos(x,y,z,hide)}\n{i}.colour {fmt(*c)}")
    if deg:
        emit(f"{i}.rotation 0 0 {fmt(sin(deg*pi/360),cos(deg*pi/360))}")
def box(i,x,y,w,h,z,c,hide=False,depth=.05,deg=0):
    s=(24-z)/960
    item(i,"box "+fmt(w*s,h*s,depth),x,y,z,c,hide,deg)
def seed(i,x,y,r,l,z,c,deg=0,hide=False):
    s=(24-z)/960
    item(i,"capsule "+fmt(r*s,l*s),x,y,z,c,hide,deg)
def dot(i,x,y,r,z,c,hide=False):
    item(i,"ball "+fmt(r*(24-z)/960),x,y,z,c,hide)
def label(i,x,y,h,s,z=.12):
    emit(f"{i}.label {s}\n{i}.position {pos(x,y,z)}\n{i}.size {h*(24-z)/960:.8g}")
pine=(.027,.129,.113)
stem=(.10,.28,.19)
sage=(.29,.50,.29)
ivory=(.99,.92,.72)
paper=(1,.975,.86)
sand=(.75,.59,.36)
oat=(.89,.79,.57)
gold=(1,.79,.035)
apricot=(1,.465,.26)
blue=(.39,.715,1)
orange=(.92,.095,.025)
indigo=(.125,.17,.76)
ink=(.052,.07,.08)
def flower(i,x,y,k,side,hidden):
    z=.144
    if side==0:
        seed(i,x,y,10*k,24*k,z,orange,45,hidden)
        seed(i+1,x,y,10*k,24*k,z+.012,orange,-45,hidden)
    else:
        for a in range(3): seed(i+a,x,y,7*k,30*k,z+.01*a,indigo,60*a,hidden)
    dot(i+3,x,y,8*k,z+.11*k,gold if side==0 else ivory,hidden)
emit("\n# Evergreen table and two instruction strips.")
box(2,320,180,672,388,-.28,pine)
box(3,320,26,612,36,-.14,ivory)
box(4,320,329,612,46,-.14,ivory)
box(5,320,26,186,36,-.07,gold)
label(6,121,26,18,"HEDGE BETS")
label(7,320,26,16,"PLOT {plot} / 9")
label(8,511,26,10,"BOTH PAY. TIE = WILD")
label(9,320,319,11.8,"BID IN SECRET. HIGH BID TAKES THE GOLD PLOT.")
label(10,320,340,11.8,"P1 NEEDS THE BIGGER PATCH. JOIN EDGES ONLY.")
for index,x in enumerate((28,610)):
    seed(15+index*2,x-3,26,3,7,.01,stem,35)
    seed(16+index*2,x+4,24,3,9,.03,sage,-35)
for index,x in enumerate((34,605)):
    seed(19+index*2,x-4,328,4,9,.01,stem,35)
    seed(20+index*2,x+5,326,4,12,.03,sage,-35)

emit("\n# Neighbours' seed trays. 100 and 200 are the two groups.")
for side,(x,name,short,keys,tint,dark) in enumerate(((98,"poppy","P1 POPPY","ASDF",apricot,orange),(542,"iris","P2 IRIS","HJKL",blue,indigo))):
    b=100*(side+1)
    box(b,x,175,168,244,-.145,paper)
    box(b+1,x,77,168,48,-.064,tint)
    flower(b+2,x-59,77,.76,side,False)
    label(b+6,x+20,77,14.4,short)
    label(b+7,x,120,13.4,"BEST PATCH {"+name+"_patch}")
    label(b+8,x,145,12.0,"SEEDS {"+name+"_seeds}")
    label(b+9,x,188,11,"LAST BID {"+name+"_last}",-.074)
    box(b+10,x,201,146,2,-.057,pine)
    box(b+11,x-38,216,74,19,-.048,gold)
    box(b+12,x+38,216,74,19,-.048,tint,True)
    label(b+13,x-38,216,10,"BID")
    label(b+14,x+38,216,10,"SEALED")
    box(b+15,x+40,188,17,15,-.05,paper,depth=.02)
    box(b+16,x+40,188,9,2,-.028,pine,depth=.015)
    for n in range(9):
        xx=x-64+n*16
        seed(b+20+n,xx,165,4.4,5.6,-.10,oat,30)
        seed(b+30+n,xx,165,4.4,5.6,-.068,dark,30)
    for n,key in enumerate(keys):
        xx=x-57+38*n
        box(b+40+n,xx,247,32,31,-.108,tint,depth=.037)
        label(b+50+n,xx,247,16,key,-.074)
        label(b+60+n,xx,278,13,str(n),-.074)
        box(b+70+n,xx,260,32,58,-.05,paper,True,.02)
        box(b+80+n,xx,260,16,3,-.028,sand,True,.015)
emit("\n# The four corner plots open first. The central crossing is last.")
box(30,320,175,244,244,-.16,stem)
for i,n in enumerate((1,5,2,6,9,7,3,8,4)):
    x,y=240+80*(i%3),95+80*(i//3)
    b=1000+i*20
    box(b,x,y,72,72,-.09,oat)
    box(b+1,x,y,77,77,-.022,gold,n!=1)
    label(b+2,x,y,23,str(n),.022)
    box(b+3,x,y,72,72,.067,apricot,True)
    flower(b+4,x,y,1,0,True)
    box(b+8,x,y,72,72,.067,blue,True)
    flower(b+9,x,y,1,1,True)
    box(b+13,x,y,72,72,.067,sage,True)
    seed(b+14,x-6,y+2,5,13,.145,pine,38,True)
    seed(b+15,x+6,y-2,5,17,.16,stem,-38,True)
    for direction,j in enumerate((i+1,i+3)):
        if j>=9 or (not direction and i%3==2): continue
        for side,color in enumerate((apricot,blue)):
            box(b+16+2*direction+side,x+(0 if direction else 40),
                y+(40 if direction else 0),28 if direction else 13,
                13 if direction else 28,.056,color,True)
emit("world.complete")
Path("game/game.world").write_text("\n".join(lines)+"\n")
