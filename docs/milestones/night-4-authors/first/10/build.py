"""Generate Sunset Slalom's board, its inlays and four small synthesised cues."""
import math, wave, struct
from pathlib import Path
lines = ['# SUNSET SLALOM', 'world.gravity 0 -34 0', 'world.substeps 8']
for name, value in {'gates':0, 'tilt_x':0, 'tilt_z':0, 'max_tip':0.18, 'response':0.105, 'drag':1.16, 'brake':10, 'prev_x':-6.1, 'prev_z':2, 'elapsed':0, 'spawn_x':-6.1, 'spawn_z':2}.items():
    lines.append(f'value.{name} {value}')
for name in ['amber','ice','cup','drop']:
    lines.append(f'sound.{name} {name}.wav')

def write_num(values):
    return ' '.join(f'{v:.8g}' for v in values)

def part(i,shape,dims,xyz,tint,yaw=0,rough=.7):
    lines.extend([f'{i}.body {"dynamic" if i==10 else "static"}',
                  f'{i}.shape {shape} {write_num(dims)}',f'{i}.position {write_num(xyz)}',
                  f'{i}.colour '+write_num([int(tint[j:j+2],16)/255 for j in (0,2,4)]),
                  f'{i}.roughness {rough}'])
    if yaw: lines.append(f'{i}.rotation 0 {math.sin(yaw/2):.10f} 0 {math.cos(yaw/2):.10f}')

def box(i,x,y,z,w,h,d,c,rot=0,rough=.7):
    part(i,'box',(w,h,d),(x,y,z),c,rot,rough)
def slab(i,x1,x2,z1,z2,c):
    box(i,(x1+x2)/2,-.37,(z1+z2)/2,x2-x1,.74,z2-z1,c)

ink='112544'
blue='245278'
dark='0C1731'
cream='FFF1C9'
amber='FFB226'
ice='46E4E6'
gold='FEB656'
green='6BFF83'
lines.append('\n# Enamel playfield. Four contiguous slabs leave one opening.')
cx,cz,R=5.85,-2,1.0
slab(1,-8,cx-R,-4.25,4.25,blue)
slab(2,cx+R,8,-4.25,4.25,blue)
slab(3,cx-R,cx+R,-4.25,cz-R,blue)
slab(4,cx-R,cx+R,cz+R,4.25,blue)
box(5,cx,-.66,cz,2*R,.2,2*R,dark)
for k in range(4):
    a=math.pi*(.25+.5*k)
    box(6+k,cx+1.24*math.sin(a),-.37,cz+1.24*math.cos(a),1.04,.74,.48,blue,a)
lines.append('\n# Marble')
part(10,'ball',(.38,),(-6.1,.38,2),'FF392B',rough=.09)
lines.append('\n# The cup has a faceted brass lip and a retracting cover.')
box(11,cx,-.067,cz,1.997,.132,1.997,ink)
for k in range(2):
    box(97+k,cx,-.006,cz,1.09,.017,.127,cream,math.pi*(.25+.5*k))
for k in range(8):
    a=math.pi*.25*k
    box(12+k,cx+1.085*math.sin(a),-.012,cz+1.085*math.cos(a),.971,.034,.17,gold,a,rough=.3)
lines.append('\n# Inlaid rim and fascia. No guard rails at the edges.')
for side in [-1,1]:
    i=20+4*((side+1)//2)
    box(i,0,-.076,4.17*side,16.002,.156,.17,ink)
    box(i+1,7.92*side,-.076,0,.17,.156,8.17,ink)
    box(i+2,0,-.35,4.252*side,16.01,.12,.02,amber)
    box(i+3,7.755*side,-.008,0,.065,.019,8.17,cream)
for k in range(2):
    box(28+k,0,-.008,4*(1-2*k),15.57,.019,.065,cream)

for k,(x,z,c) in enumerate([(-2.85,2,amber),(2.85,-2,ice)]):
    lines.append(f'\n# Gate {k+1} and its paired signal lamps')
    i=30+k*30
    intervals=[(-4.25,z-1.26),(z+1.26,4.25)]
    for j,(lo,hi) in enumerate(intervals):
        v=(lo+hi)/2
        ytip=hi-.08 if j==0 else lo+.08
        box(i+j,x,.29,v,.41,.62,hi-lo,ink)
        box(i+j+2,x,.62,v,.31,.05,hi-lo-.03,c)
        box(i+j+4,x,.37,ytip,.55,.81,.31,c)
        part(i+j+6,'ball',(.181,),(x,.824,ytip),cream,rough=.24)
        part(i+j+8,'ball',(.146,),(x,.38,ytip),green,rough=.17)
    for j in range(5):
        box(i+10+j,x,-.008,z+(j-2)*.44,.095,.019,.215,c)
    for j,s in enumerate((-1,1)):
        box(i+15+j,x-.68,-.009,z+.127*s,.39,.021,.107,c,.75*s)
    midz=z + (-2.32 if k==0 else 2.32)
    box(i+17,x,.61,midz,1.13,.21,1.4,c)
    if k==0:
        box(i+18,x,.723,midz,.158,.024,.91,ink)
        box(i+19,x-.106,.723,midz-.322,.37,.024,.163,ink,.55)
        box(i+20,x,.723,midz+.414,.56,.024,.147,ink)
    else:
        for j in range(3):
            box(i+18+j,x,.723,midz+.427*(j-1),.638,.024,.143,ink)
        for j in range(2):
            box(i+21+j,x+.246*(1-2*j),.723,midz+.214*(2*j-1),.145,.024,.428,ink)

lines.append('\n# Compass points trace an S across the open stretch.')
for k in range(7):
    t=(k+1)/8
    box(90+k,(-1+2*t)*2.21,-.008,2*math.cos(math.pi*t),.117,.019,.117,'89B3C4',math.pi/4)
lines.extend(['','100.view 36.5','100.position 0 16.5 6.7','100.target 0 0 -0.19',
              '101.label SUNSET SLALOM      GATES {gates}/2','101.position 0 0 -6.25','101.size 0.46',
              '102.label ARROWS OR WASD TO TILT    SPACE TO BRAKE','102.position 0 0 4.94','102.size 0.34',
              'world.complete',''])
Path('game/game.world').write_text('\n'.join(lines))
for name,notes in [('amber',[659,988]),('ice',[784,1175]),('cup',[659,784,988,1319]),('drop',[392,330,247,165])]:
    with wave.open(f'game/{name}.wav','wb') as snd:
        rate=22050
        snd.setparams((1,2,rate,0,'NONE','not compressed'))
        for tick in range(int(rate*(len(notes)*.087+.28))):
            a=0
            for index,hz in enumerate(notes):
                t=tick/rate-index*.087
                if 0 < t < .36:
                    u=math.tau*hz*t
                    a+=(math.sin(u)+.14*math.sin(2*u))*min(1,t/.004)*math.exp(-13*t)*min(1,(.36-t)/.05)
            snd.writeframesraw(struct.pack('<h', int(a*9300)))
