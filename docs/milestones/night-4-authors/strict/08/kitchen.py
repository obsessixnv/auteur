"""Generate Soup Stop's small theatre from front-facing coloured tiles."""
from pathlib import Path
import math, struct, wave
root=Path('game')
out=['# SOUP STOP / all distances in metres, 60 frames per second',
     'world.gravity 0 0 0','9000.view 21.239311','9000.position 0 0 24','9000.target 0 0 0']
values=dict(clock=1800,seconds=30,served=0,waste=0,veg=0,cut=0,flight=0,destination=0,
            source=0,transfer=0,flash=0,mistake=0,sent=0,mixed=0,misses=0,wrong=0,
            chop_ticks=48,travel=1.5,zone_start=390,zone_end=510,launch=150,duration=1800)
for i in range(6):
    values['filled'+str(i)]=0
    values['item'+str(i)]=0
    values['pos'+str(i)]=0
for k,v in values.items(): out.append('value.%s %s'%(k,v))
ink='162338'; deep='22304c'; edge='355170'; tile='8fb9ae'; ivory='fff2c7'; white='fffdf2'
red='f75140'; amber='ffbc49'; lime='a9e056'; green='35c859'; purple='c57aea'; mint='61edc4'
veg=[red,green,purple]
objs=set()
nextid=0
lab=8000
def pt(x,y,z):
    s=(24-z)/960
    return '%.7f %.7f %.5f'%((x-320)*s,(180-y)*s,z)
def box(x,y,w,h,c,z=0,id=None,a=0):
    global nextid
    if id is None:
        nextid+=1
        id=nextid
    assert id not in objs,id
    objs.add(id)
    s=(24-z)/960
    color=' '.join('%.4f'%((int(c[j:j+2],16)/255)**1.52) for j in [0,2,4])
    out.extend([f'{id}.body static',f'{id}.shape box {w*s:.7f} {h*s:.7f} 0.01',f'{id}.position '+pt(x,y,z),f'{id}.colour '+color])
    if a:out.append(f'{id}.rotation 0 0 {math.sin(a/2):.7f} {math.cos(a/2):.7f}')
def parked(id,w,h,c,z,a=0):
    box(-100-id%200*5,-150,w,h,c,z,id,a)
def label(x,y,size,text,z=.55):
    global lab
    lab+=1
    out.extend([f'{lab}.label {text}',f'{lab}.position '+pt(x,y,z),f'{lab}.size {size*(24-z)/960:.7f}'])
def plate(x,y,w,h,c,z):
    box(x,y,w-6,h,c,z)
    box(x,y,w,h-6,c,z+.012)
def face(x,y,skin,hair,shirt,style):
    # Portrait in the service window
    box(x,y+21,39,19,shirt,.145)
    box(x,y+14,12,9,skin,.16)
    box(x,y-4,38,33,hair,.18)
    box(x,y+1,44,8,skin,.195)
    box(x,y,34,29,skin,.21)
    box(x,y-14,35,7,hair,.225)
    if style==0:
        box(x+11,y-9,11,9,hair,.24)
        box(x-6,y-19,22,10,hair,.24)
    elif style==1:
        box(x,y-16,40,9,red,.24)
        box(x-3,y-11,47,5,amber,.255)
    else:
        box(x+14,y-20,14,14,hair,.24)
        box(x-9,y-10,15,7,hair,.255)
    for dx in [-7,7]:
        box(x+dx,y,3.8,5,ink,.27)
        box(x+dx*1.6,y+5,5,2.7,'fa8470',.27)
    box(x,y+8,8,2.5,ink,.27)
    box(x,y+21,4,4,white,.28)
def chef(x,apron,skin):
    y=200
    box(x,y+20,51,17,white,.12)
    box(x,y+20,30,17,apron,.14)
    box(x,y-2,41,31,ink,.16)
    box(x,y,51,10,skin,.17)
    box(x,y,36,26,skin,.19)
    for dx in (-8,8):
        box(x+dx,y-1,4,5,ink,.21)
        box(x+dx*1.5,y+5,6,3,'f79172',.21)
    box(x,y+6,10,4,ink,.22)
    box(x,y+4,12,2,skin,.24)
    box(x,y-16,44,11,white,.21)
    for dx in (-15,0,15):
        box(x+dx,y-25-(4 if dx==0 else 0),19,15,white,.245+dx*.001)
    box(x,y-12,44,4,apron,.28)
    box(x,y+15,29,5,apron,.28)

out.append('# Bistro wall, marquee and patience meter')
box(320,180,660,385,ink,-.22)
box(320,193,652,70,tile,-.19)
for i in range(16):box(16+41*i,193,3,68,'649597',-.17)
box(320,196,658,3,'649597',-.15)
plate(99,20,179,30,amber,0)
label(99,20,17,'SOUP STOP')
plate(324,20,252,30,ivory,0)
label(324,20,16,'SERVED {served}/3')
plate(545,20,170,30,mint,0)
label(545,20,15,'{seconds} S LEFT')
box(320,43,621,7,deep,0)
box(320,43,620,6,amber,.022,1000)
# Left edge of the moving bar is hidden by the view, with a bezel to mask it
box(5,43,11,10,ink,.045)
for i in range(32):
    box(10+20*i,55,20,9,red if i%2 else ivory,.015)
    box(10+20*i,60,15,4,red if i%2 else ivory,.034)
out.append('# Tickets and hungry customers')
for i,(x,name,tint,pair) in enumerate([(111,'J  SUNSET','ffc36b',[0,1]),(320,'K  GARDEN','a7e6a3',[1,2]),(529,'L  BLUSH','e1b5ef',[2,0])]):
    plate(x,110,201,87,ivory,.062)
    box(x-65,110,60,75,tint,.099)
    face(x-65,112,['ffbd84','c77c52','ffe0aa'][i],['723f36','4c303a','864038'][i],[red,deep,green][i],i)
    box(x+32,81,123,20,tint,.11)
    label(x+32,81,13,name)
    for j,k in enumerate(pair):
        y=105+j*28
        box(x-17,y,16,16,deep,.14)
        box(x-17,y,11,11,veg[k],.16)
        word=['TOMATO','LEEK','ONION'][k]
        label(x+3+len(word)*5.05,y,12,word)
        box(x+81,y,16,16,'d7cfb1',.18)
        parked(1100+i*2+j,16,16,'26a74e',.215)
        parked(1110+i*2+j,5,8,white,.242,.79)
        parked(1120+i*2+j,5,13,white,.262,-.73)
    # When a ticket goes out, a gold star appears over the guest
    parked(1130+i,60,75,mint,.32)
    parked(1140+i,24,24,ivory,.345,.7854)
    parked(1150+i,24,24,amber,.363)
    parked(1160+i,6,13,ink,.39,.79)
    parked(1170+i,6,21,ink,.42,-.73)
    parked(1180+i,60,75,edge,.33)
    parked(1190+i,37,6,ivory,.37)
out.append('# The two cooks and three enamel pots')
chef(65,amber,'ffd099')
chef(575,mint,'c98661')
for i,(x,c) in enumerate([(193,'ff9c46'),(320,'6bd6a3'),(447,'ce92ed')]):
    box(x,221,92,9,deep,.05)
    box(x,199,102,9,ink,.071)
    plate(x,202,79,38,ink,.09)
    plate(x,202,71,31,c,.125)
    box(x,186,85,8,ink,.16)
    box(x,183,77,5,white,.18)
    box(x,187,69,4,'ae572f',.2)
    box(x,204,25,22,ivory,.17)
    label(x,204,15,'JKL'[i])
    for j,k in enumerate([[0,1],[1,2],[2,0]][i]):
        dx=22*j-11
        box(x+dx,175,17,15,deep,.075)
        box(x+dx,175,13,11,'73888e',.1)
        parked(1200+i*2+j,13,11,veg[k],.15)
    for j in range(3):parked(1210+i*3+j,4,9,white,.22,.16-.15*j)
out.append('# Chopping board, cleaver and three progress lights')
box(67,255,140,51,'b96541',.03)
box(65,253,130,45,'ffce83',.05)
for j in range(3):
    box(13,266-13*j,14,10,deep,.1)
    parked(1250+j,10,6,mint,.14)
box(46,235,26,7,ink,.35,1260,-.12)
box(69,239,28,15,'d9ebed',.37,1261,-.12)
box(69,246,28,3,white,.39,1262,-.12)
box(109,251,8,21,'d79759',.07)
# One pile on the board, six trays on the belt and one in the air
for n in range(8):
    base=1300+n*20
    if 1<=n<=6:
        parked(base,37,37,ink,.26)
        parked(base+1,33,33,ivory,.28)
    for k in range(3):
        for j in range(4):
            w,h=[(11,10),(6,12),(9,9)][k]
            parked(base+2+4*k+j,w,h,[veg[k],veg[k],['cf3630','8fd743','9e55c3'][k],veg[k]][j],.31+.015*j,.16 if k==1 else .7854 if k==2 else 0)
out.append('# Conveyor and mint pickup zone')
box(324,255,374,52,'a8b7b2',.015)
box(324,255,374,44,deep,.038)
box(450,255,120,51,mint,.055)
box(450,255,111,41,'58d6aa',.07)
for j in range(11):
    parked(1500+j,12,4,'7792a5',.09)
    parked(1511+j,12,4,'7792a5',.09)
for j in range(5):
    parked(1560+j,5,14,'7792a5',.125,.82)
    parked(1570+j,5,14,'7792a5',.145,-.82)
for j in range(2):
    box(390+j*120,255,5,51,ivory,.18)
box(578,255,122,50,'f8dfbf',.06)
label(578,244,11,'WASTE {waste}')
box(578,264,103,15,deep,.11)
for i,c in enumerate([red,amber,mint]):
    parked(1530+i,95,9,c,.15)
out.append('# Instructions')
plate(163,320,308,66,amber,.435)
plate(477,320,308,66,mint,.435)
label(163,300,14,'1  HOLD TO CHOP')
label(163,322,12,'A TOMATO  S LEEK  D ONION')
label(163,342,12,'SPACE TO SEND')
box(163,342,174,18,ivory,.46)
parked(1540,174,18,mint,.48)
label(477,300,14,'2  CATCH IN MINT')
label(477,322,12,'TAP J K OR L FOR THE POT')
label(477,342,11,'FILL ALL 3 BEFORE TIME!')
# Tiny synthetic kitchen cues
for name,notes in {'chop':[275],'send':[450,600],'add':[660,880],'serve':[660,830,990,1320],'miss':[198,148],'end':[330,247,165]}.items():
    out.append('sound.'+name+' '+name+'.wav')
    with wave.open(str(root/(name+'.wav')),'wb') as sound:
        sound.setparams((1,2,16000,0,'NONE','NONE'))
        frames=[]
        for freq in notes:
            length=.055 if name=='chop' else .095
            for i in range(int(16000*length)):
                t=i/16000
                env=min(t*500,1)*(1-t/length)**2
                phase=2*math.pi*freq*t
                frames.append(int(8000*env*(math.sin(phase)+.28*math.sin(2.07*phase))))
        sound.writeframes(struct.pack('<%dh'%len(frames),*frames))
out.append('world.complete')
(root/'game.world').write_text('\n'.join(out)+'\n')
print(len(objs),'bodies',lab-8000,'labels')
