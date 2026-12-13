"""Generate the projection-aligned scenery from game/ with python3 -B ../garden.py."""
from math import tan, radians, sin, cos
from pathlib import Path
lines=[]
def emit(s=""):
    lines.append(s)
def fmt(num):
    s=f"{num:.5f}".rstrip("0").rstrip(".")
    return "0" if s=="-0" else s
def vec(*a):
    return " ".join(map(fmt,a))
def colour(s):
    return vec(*(int(s[n:n+2],16)/255 for n in (0,2,4)))
f=180/tan(radians(9))
scale=20
def projection(x,y,z):
    k=(1-z/f)/scale
    return (x-320)*k,(180-y)*k,z/scale
def pos(x,y,z):
    return vec(*projection(x,y,z))
id_counter=1000
def body(x,y,z,shape,c,i=None,angle=0,gloss=None):
    global id_counter
    if i is None:
        i=id_counter
        id_counter+=1
    k=(1-z/f)/scale
    emit(f"{i}.body static")
    emit(f"{i}.shape {shape[0]} "+vec(*(a*k for a in shape[1:])))
    emit(f"{i}.position "+pos(x,y,z))
    if angle:
        t=radians(angle)*.5
        emit(f"{i}.rotation "+vec(0,0,sin(t),cos(t)))
    emit(f"{i}.colour "+colour(c))
    if gloss is not None:emit(f"{i}.roughness {gloss}")
def rect(x,y,z,w,h,d,c,**kw):
    body(x,y,z,["box",w,h,d],c,**kw)
def sphere(x,y,z,r,c,**kw):
    body(x,y,z,["ball",r],c,**kw)
def pill(x,y,z,r,length,angle,c,**kw):
    body(x,y,z,["capsule",r,length],c,angle=angle,**kw)
def label(i,x,y,s,text,z=180):
    emit(f"{i}.label {text}")
    emit(f"{i}.position "+pos(x,y,z))
    emit(f"{i}.size "+fmt((1-z/f)*s/scale))
def val(key,value):
    emit(f"value.{key} "+(fmt(value) if type(value)==float else str(value)))
emit("# Six Suns Orchard")
emit("world.gravity 0 0 0")
emit("1.view 18")
emit("1.position "+vec(0,0,f/scale))
emit("1.target 0 0 0")
val("day",1)
val("days",6)
val("water",2)
val("cans",2)
val("packed",0)
val("sold",0)
val("totals",0)
for name,goal,first in zip(["apple","peach","plum"],[6,7,5],[1,3,5]):
    val(name,0)
    val(name+"_goal",goal)
    val(name+"_pour",0)
    val(name+"_bloom",first)
val("bloom_days",2)
val("sun_step",projection(100,0,-260)[0]-projection(0,0,-260)[0])
val("offstage",40)
val("bloom_step",projection(204,0,85)[0]-projection(0,0,85)[0])
val("sign_step",projection(204,0,118)[0]-projection(0,0,118)[0])
emit("\n# Sky, sun, clouds and distant hills")
rect(320,135,-350,820,650,8,"9ee4f5")
sphere(70,98,-260,26,"ffda48",i=2)
for x,y,s in [(164,89,.85),(405,104,1),(573,75,.72),(8,138,.7)]:
    pill(x,y,-212,s*10,s*61,90,"fffdf2")
    sphere(x-12*s,y-9*s,-202,15*s,"fffdf2")
    sphere(x+7*s,y-13*s,-202,18*s,"fffdf2")
for x,y,r,c in [(15,280,130,"64b4aa"),(221,274,139,"65b5ab"),(472,284,157,"6bb1ae"),(651,275,116,"5cafaa"),(107,273,102,"91c579"),(360,291,134,"8dc381"),(583,271,105,"89c675")]:
    sphere(x,y,-250,r,c)
rect(320,300,-22,720,170,7,"b8df75")
emit("\n# Low slatted fence")
for y in (201,216):
    rect(320,y,-20,700,7,4,"dfad70")
for x in range(0,647,29):
    pill(x,206,-13,4,30,0,"f4ca89")
emit("\n# Trees and fruit")
for n,(x,name,tone,high,shade,fruit) in enumerate([(116,"apple","379652","65b847","1e7549","fa3924"),(320,"peach","6BA127","98c337","478636","ff9228"),(524,"plum","15806f","31a783","136562","9f4bd6")]):
    rect(x,198,8,19,80,10,"864324")
    pill(x-13,192,9,5,45,38,"994928")
    pill(x+14,191,9,5,45,-43,"994928")
    for dx,y,r,z,c in [(-32,160,40,9,shade),(32,160,40,9,shade),(0,160,44,16,tone),(-12,128,40,12,high),(24,133,35,21,tone),(-43,143,28,21,tone)]:
        sphere(x+dx,y,z,r,c)
    for dx,y,r in [(-15,117,10),(-46,148,11),(27,137,12),(-7,166,12),(46,170,10)]:
        sphere(x+dx,y,72,r,fruit,gloss=.23)
        pill(x+dx+2,y-r-2,70,1.8,7,-24,"764726")
        pill(x+dx+7,y-r-4,73,3,6,72,"baca38")
    for sign in (-1,1):
        for d in (0,1,2):
            pill(x+sign*(25+5*d),232-2*(d%2),28,2.1,8+4*(d%2),sign*(22*d-36),"408743")
emit("\n# Stall header")
rect(320,29,116,700,60,7,"4c5435")
rect(320,26,124,700,59,5,"fff4d0")
rect(320,2,129,700,5,3,"f89247")
label(10,110,21,15,"SIX SUNS")
label(11,302,21,14,"DAY {day}/{days}")
label(12,510,21,14,"WATER {water}/{cans}")
label(13,320,43,10,"FILL EACH ORDER BY DAY 6. ONE POUR GIVES 1 FRUIT, 2 IN BLOOM.")
emit("\n# Market signs")
for n,(x,name,letter,colourhex) in enumerate(zip([116,320,524],["apple","peach","plum"],["A","S","D"],["ee3b31","ef942f","9f4bd6"])):
    future=1+2*n
    rect(x,281,93,191,81,6,"673e28")
    rect(x+40*scale/(1-100/f),277,100,193,82,4,"00bff5",i=100+n)
    rect(x,277,110,182,71,5,"fff2cc")
    rect(x,244,115,182,6,3,"e4c49b")
    goal=[6,7,5][n]
    for unit in range(goal):
        step=182/goal
        rect(x+40*scale/(1-121/f)-91+step*(unit+.5),244,121,step-1.6,6,2,colourhex,i=400+n*10+unit)
    rect(x+40*scale/(1-118/f),282,118,166,19,2,"b2ec91",i=500+n)
    label(20+n,x,262,13,letter+"  "+name.upper())
    label(30+n,x,282,12,"ORDER {"+name+"}/{"+name+"_goal}  +{"+name+"_pour}")
    label(40+n,x,301,10,f"BLOOM {future}-{future+1}")
    for m in range(2):
        sphere(x+40*scale/(1-80/f)+22+8*m,224-13*m,80,6,"39dfff",i=200+2*n+m,gloss=.25)
rect(116,301,118,124,17,2,"ffcb53",i=210)
for n,(dx,y) in enumerate([(-38,125),(10,143),(25,179),(-32,172)]):
    for j in range(5):
        a=j*6.283185/5
        sphere(116+dx+cos(a)*4,y+sin(a)*4,85,3.8,"fff0fa",i=300+n*6+j)
    sphere(116+dx,y,85,3.8,"ffd53b",i=305+n*6)
rect(320,352,122,690,61,6,"fff2cc")
label(50,320,340,11,"A S D OR CLICK TREES TO TOGGLE WATER. CHOOSE TWO.")
emit("world.complete")
Path("game.world").write_text("\n".join(lines)+"\n")
