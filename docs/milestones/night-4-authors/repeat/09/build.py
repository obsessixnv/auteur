from math import *
from pathlib import Path
import struct,wave
root=Path("game")
lines=[]
def emit(s): lines.append(str(s))
def comment(s): emit("\n# "+s)
def vec(seq): return ' '.join(f'{v:.5f}'.rstrip('0').rstrip('.') for v in seq)
def box(n,x,y,z,w,h,d,c,rotation=0,rough=None):
    emit(f"{n}.body static\n{n}.shape box {vec((w,h,d))}\n{n}.position {vec((x,y,z))}\n{n}.colour {vec(c)}")
    if rotation: emit(f"{n}.rotation 0 {sin(rotation/2):.7f} 0 {cos(rotation/2):.7f}")
    if rough: emit(f'{n}.roughness {rough}')
def label(n,x,y,z,size,s):
    emit(f"{n}.label {s}\n{n}.position {vec((x,y,z))}\n{n}.size {size}")
night=(.027,.058,.103)
rim=(.11,.20,.27)
metal=(.38,.54,.59)
paper=(1,.92,.72)
white=(1,.99,.94)
yellow=(1,.66,.05)
red=(1,.055,.022)
green=(.23,1,.28)
dyes=[(.04,.67,.95),(1,.57,.018),(.96,.155,.38)]
inks=[(.024,.20,.37),(.53,.19,.018),(.48,.04,.145)]
routes=[2,1,3,1,2,3,3,2,1]
lead=-2.95
spacing=3.45
lane=-1.73
emit("world.gravity 0 0 0\n900.view 22.5\n900.position 0 24 8\n900.target 0 0 0")
comment("Shift and conveyor")
for name,v in dict(sent=0,good=0,bad=0,limit=2,total=len(routes),running=0,age=0,depart=0,choice=0,first_x=lead,pitch=spacing,flight=30,slow=180,ramp=11,origin=lead,bay=0,dune=0,rose=0).items(): emit(f"value.{name} {v}")
for i,r in enumerate(routes): emit(f"value.route{i} {r}")
for name in ['send','stamp','buzzer','fanfare']: emit(f"sound.{name} {name}.wav")
comment("Stamped metal counter and top panel")
box(1,0,-.7,0,29,1,14,night)
box(2,0,-.16,0,17.1,.24,10.8,rim)
box(3,0,.06,-4.58,17.6,.44,1.41,night)
box(4,-4.92,.34,-4.52,7.56,.18,1.25,yellow)
box(5,1.61,.34,-4.52,5.25,.18,1.25,paper)
box(6,6.53,.34,-4.52,4.36,.18,1.25,paper)
label(10,-4.05,.59,-4.47,.60,"NIGHT POST")
label(11,1.61,.59,-4.47,.47,"GOOD {good}/{total}")
label(12,5.86,.59,-4.47,.45,"BAD {bad}/{limit}")
for j in range(3): box(20+j,-8.04+j*.39,.48,-4.52,.23,.05,.79,night,.37)
for j in range(2):
    box(25+j,7.61+j*.48,.47,-4.52,.36,.078,.7,night)
    box(27+j,7.61+j*.48,-2,-4.52,.32,.098,.62,red)
comment("Intake belt. Move treads and both locator tabs with the mail.")
box(30,0,.02,lane,26,.36,3.55,night)
for j in range(2):
    z=lane+(-1 if j==0 else 1)*1.57
    box(31+j,0,.29,z,26,.36,.225,metal,rough=.37)
    box(33+j,lead,.51,z,2.4,.09,.257,yellow)
    box(35+j,lead,.565,z,.42,.045,.244,paper)
for j in range(24): box(40+j,-10.35+j*spacing/4,.24,lane,spacing/4-.052,.135,2.85,(.088,.15,.199))
box(66,-8.67,.46,lane,1.76,.55,2.88,(.045,.076,.099))
box(67,-7.635,.54,lane,.23,.56,3.57,red)
for j in range(5): box(68+j,-8.36,.76,lane+(j-2)*.558,.75,.05,.229,yellow,.40)
comment("Guidance strip and chute wells")
box(73,0,.14,.475,16.61,.49,.935,paper)
label(74,0,.54,.54,.383,'CLICK A BIN FOR THE LEFT BOX - BEAT THE RED LINE')
for j in range(3):
    i=100+j*10
    x=(j-1)*5.35
    c=dyes[j]
    box(i,x,.069,2.97,5.02,.44,3.66,inks[j])
    box(i+1,x,.287,2.24,4.34,.08,1.69,night)
    box(i+2,x,.465,1.39,5.012,.394,.39,c)
    box(i+3,x,.499,3.92,5.02,.455,1.75,c)
    for k in range(2): box(i+4+k,x+(k-.5)*4.69,.506,2.30,.33,.417,1.77,c)
    for k in range(j+1): box(i+6+k,x+(k-j*.5)*.51,.351,2.31,.29,.035,.844,c,.21)
    box(i+9,x,.76,4.65,4.85,.074,.117,inks[j])
    key = ["bay","dune","rose"][j]
    label(140+j,x,.89,4.06,.412,key.upper()+" {"+key+"}/3")
comment("Cargo case, tape, colour tag and raised ink numerals. IDs grouped in tens.")
for j,r in enumerate(routes):
    n=200+j*10
    x=lead+j*spacing
    box(n,x,.7,lane,2.47,.78,2.01,(.75,.41,.178))
    box(n+1,x,1.105,lane,2.46,.065,1.97,(1,.68,.33))
    box(n+2,x,1.145,lane,2.47,.04,.445,paper)
    box(n+3,x,1.178,lane,1.565,.063,1.72,inks[r-1])
    box(n+4,x,1.23,lane,1.437,.067,1.59,dyes[r-1])
    if r==1:
        parts=[(.057,0,.187,1.14),(-.088,-.435,.189,.389,.94),(0,.475,.686,.181)]
    else:
        parts=[(0,k*.475,.809,.176) for k in [-1,0,1]]
        parts.extend([(.31,-.23,.19,.40),(.31 if r==3 else -.31,.23,.19,.40)])
    for k,part in enumerate(parts):
        dx,dz,w,d=part[:4]
        box(n+5+k,x+dx,1.278,lane+dz,w,.032,d,night,part[4] if len(part)>4 else 0)
emit("world.complete")
(root/"game.world").write_text('\n'.join(lines)+'\n')
def pickup(name,notes,duration):
    rate=22050
    frames=[]
    for j in range(round(duration*rate)):
        t=j/rate
        val=0
        for start,end,pitch,gain in notes:
            if start<t<end:
                a=t-start
                env=min(1,a/.005,(end-t)/.018)*exp(-a*3)
                val+=gain*env*(sin(2*pi*pitch*a)+.25*sin(2*pi*2.008*pitch*a))
        frames.append(struct.pack('<h', int(18000*max(-1,min(val,1)))))
    with wave.open(str(root/(name+'.wav')),'wb') as f:
        f.setparams((1,2,rate,len(frames),'NONE','NONE'))
        f.writeframes(b''.join(frames))
pickup('send',[(0,.04,332,.4),(.032,.069,620,.23)],.07)
pickup('stamp',[(0,.12,659.3,.48),(.064,.22,987.76,.42)],.225)
pickup('buzzer',[(0,.25,146.83,.56),(0,.25,139,.37),(.14,.37,110,.48)],.38)
pickup('fanfare',[(i*.09,i*.09+.26,n,.42) for i,n in enumerate([523.25,659.25,783.99,1046.5])],.54)
def record(name,plays):
    lines=[]
    for tick,r in plays:
        lines.extend([f"{tick} 1 +pointer_inside +pointer_x={320+(r-2)*207} +pointer_y=321 +pointer_click +pointer_down",f"{tick+1} 1 -pointer_click -pointer_down"])
    (root/(name+'.log')).write_text('\n'.join(lines)+'\n')
record("win",zip([60,172,301,399,498,622,706,814,901],routes))
record("lose",[(60,1),(174,3)])
