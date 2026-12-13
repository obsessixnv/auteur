"""Generate Sunfall's scene, bell tones, and hand-planned test inputs."""
from pathlib import Path
import math, struct, wave
root=Path("game")
scene=['world.gravity 0 0 0','9000.view 21.239311','9000.position 0 0 24','9000.target 0 0 0']
def add(*a):scene.extend(a)
def fmt(v):return f'{v:.7g}'
def pos(x,y,z):
    return ' '.join(map(fmt,((x-320)*(24-z)/960,(180-y)*(24-z)/960,z)))
counter=0
def box(x,y,w,h,z,c,angle=0,k=None):
    global counter
    if k is None:counter+=1;k=counter
    s=(24-z)/960
    cr=' '.join(fmt(int(c[i:i+2],16)/255) for i in [0,2,4])
    add(f'{k}.body static',f'{k}.shape box {fmt(w*s)} {fmt(h*s)} 0.008',f'{k}.position {pos(x,y,z)}',f'{k}.colour {cr}',f'{k}.roughness 0.86')
    if angle:add(f'{k}.rotation 0 0 {fmt(math.sin(angle*math.pi/360))} {fmt(math.cos(angle*math.pi/360))}')
    return k
labels=8000
def label(x,y,size,text):
    global labels
    labels+=1;z=.59
    add(f'{labels}.label {text}',f'{labels}.position {pos(x,y,z)}',f'{labels}.size {fmt(size*(24-z)/960)}')
def diamond(x,y,d,z,c,k=None):box(x,y,d,d,z,c,45,k)
def star(x,y,r,z,c):
    box(x,y,1.5,r*2.7,z,c)
    box(x,y,r*2,1.5,z+.01,c)
    diamond(x,y,r*.75,z+.02,c)
navy='060924';deep='020419';steel='192350';gilt='cc7429';amber='ffb22e';gold='ffe185';light='fff5cf';cream='ffdfa7';dark='030415'
add('# Night sky and brass cabinet')
box(320,180,660,380,-.30,deep)
box(320,180,625,345,-.25,gilt)
box(320,180,622,342,-.22,navy)
for x in [9,631]:
    for y in [9,351]:diamond(x,y,6,-.19,gold)
for x,y,s in [(44,52,5),(100,31,3),(133,31,2),(220,36,3),(276,40,6),(72,89,4),(257,91,5),(33,130,2),(293,128,3),(120,60,2),(208,68,2),(42,241,3),(290,265,3),(42,178,4),(290,194,4),(31,280,2),(300,230,2)]:
    star(x,y,s,-.18,gold if s>=4 else gilt)
# Stepped outline, then a smaller inner lip
for spread,z,c in [(18,-.13,gilt),(15,-.11,deep),(10,-.09,gold),(7,-.07,gilt),(4,-.05,deep)]:
    for n in range(3):
        box(166,71+46*(2+n/2),46*(2*n+1)+spread,46*(5-n)+spread,z+n*.004,c)
star(166,25,10,-.01,amber)
diamond(166,25,4,.03,light)
for x in [28,304]:
    for y in [148,286]:diamond(x,y,5,.05,gilt)
for y in range(5):
    for x in range(5):
        if abs(x-2)>y:continue
        X,Y=74+46*x,71+46*y
        box(X,Y,43,43,0,steel)
        diamond(X,Y,27,.02,'10173c')
        diamond(X,Y,5,.04,'495681')
# Plaque beneath the MCP feedback control.
box(166,316,270,39,.32,gilt)
box(166,316,266,35,.35,gold)
for x in [45,287]:diamond(x,316,7,.38,gilt)
box(478,180,286,326,-.10,gilt)
box(478,180,282,322,-.07,deep)
box(478,180,277,317,-.04,cream)
for x in [374,582]:star(x,42,8,0,gilt)
label(478,42,20,'SUNFALL')
label(478,65,9.3,'FILL ALL 19 CELLS WITH 5 PANES')
for i,x in enumerate([376,427,478,529,580]):
    box(x,114,48,72,0,gilt)
    box(x,114,45,69,.02,navy)
    box(x,90,36,13,.04,light)
    label(x,90,9,str(i+1))
box(376,114,47,71,.06,amber,k=1100)
box(376,123,42,47,.08,steel,k=1101)
for i in range(5):
    box(-60,125,34,32,.16,'179565',k=1110+i)
    box(-60,125,10,4,.18,light,-45,1120+i)
    box(-60,125,20,4,.2,light,45,1130+i)
label(478,166,12,'MOVES {moves}   SET {fitted}/5')
box(478,184,250,10,.05,navy)
for i in range(12):
    box(368+i*20,184,17,6,.07,'f18d23' if i<3 else 'ffe06c',k=1200+i)
for i,(key,hint) in enumerate([('1-5','PICK PANE'),('ARROWS','SLIDE'),('Q / E','TURN      -1'),('SPACE','TRY FIT   -1'),('Z','LIFT LAST'),('ENTER','RESTART')]):
    y=207+i*24
    box(393,y,82,20,.02,'f5ae5a')
    label(393,y,10.5,key)
    label(524,y,11.3,hint)
# Pane rack and numbered tiles. Each piece contains a rigid set of cells.
shapes=[[(0,0),(1,0),(2,0),(1,1)],[(0,0),(1,0),(1,1),(2,1)],[(0,0),(1,0),(2,0),(0,1)],[(0,0),(1,0),(0,1)],[(0,0),(1,0),(0,1),(1,1)]]
palette=[('ca0d34','ff375b','ffac91'),('008e89','18ebbd','abffcb'),('de460a','ffa513','fff78b'),('4331b3','9a51ff','fccdff'),('0b4ba4','169bf9','7ffaff')]
for i,shape in enumerate(shapes):
    base,mid,hi=palette[i]
    for j in range(len(shape)):
        k=2000+i*10+j
        box(-60,130,11.5,11.5,.11,mid,k=k)
        diamond(-60,130,4,.13,hi,k=k+100)
        t=3000+i*100+j*10
        box(-60,140,41,41,.14,base,k=t)
        box(-60,140,39,39,.16,mid,k=t+1)
        diamond(-60,140,26,.18,base,t+2)
        diamond(-60,140,22,.20,mid,t+3)
        diamond(-60,140,12,.22,hi,t+4)
        diamond(-60,140,7,.24,mid,t+5)
        box(-60,140,8,2,.26,hi,45,t+6)
for i in range(4):
    box(-60,140,45,45,.11,gold,k=4000+i)
    box(-60,140,38,7,.29,dark,45,4010+i)
    box(-60,140,38,7,.30,dark,-45,4020+i)
    box(-60,140,34,4,.31,'ff3723',45,4030+i)
    box(-60,140,34,4,.32,'ff3723',-45,4040+i)
for key,val in dict(moves=12,fitted=0,selected=1,filled=0,notice=0).items(): add(f'value.{key} {val}')
for i in range(5):
    for key,val in dict(x=1,y=2,turn=0,slot=0).items():add(f'value.{key}{i} {val}')
def bell(name,notes):
    rate=22050; span=notes[-1][0]+.45
    with wave.open(str(root/(name+'.wav')),'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','NONE'))
        def sample(t):
            v=0
            for start,f in notes:
                u=t-start
                if u<0 or u>.45:continue
                v+=(math.sin(u*f*math.tau)+.23*math.sin(2.03*u*f*math.tau))*min(u*250,1)*math.exp(-11*u)*min(1,(.45-u)*80)
            return int(v*6000)
        wav.writeframes(b''.join(struct.pack('<h',sample(n/rate)) for n in range(int(rate*span))))
    add(f'sound.{name} {name}.wav')
bell('turn',[(0,587)])
bell('clink',[(0,784),(.06,1175)])
bell('bump',[(0,147),(.07,123)])
bell('dawn',[(0,523),(.1,659),(.2,784),(.31,1046),(.42,1568)])
bell('dusk',[(0,330),(.15,247),(.30,165)])
add('world.complete')
(root/'game.world').write_text('\n'.join(scene)+'\n')
def route(name,events):
    log=[]
    for i,action in enumerate(events.split()):
        t=90+i*24
        log.extend([f'{t} 1 +{action}',f'{t+3} 1 -{action}'])
    (root/(name+'.log')).write_text('\n'.join(log)+'\n')
    print(name,t+1)
common='ccw right up up fit two cw left up fit three cw right right fit '
route('win',common+'four cw cw left down fit five right down fit')
route('lose',common+'five down fit four left down cw fit cw lift right fit four ccw')
