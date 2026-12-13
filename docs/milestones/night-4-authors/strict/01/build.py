"""Write the Last Light pier, sound cues and two ordinary keyboard recordings."""
from pathlib import Path
import math, struct, random, wave
from chart import MAP, board, trace

g=Path('game')
out=['# LAST LIGHT / Bellweather Pier', 'world.gravity 0 0 0','950.view 21.239311','950.position 0 0 24','950.target 0 0 0']
def line(key,*vals):
    out.append(str(key)+' '+' '.join(str(v) if not isinstance(v,float) else f'{v:.8f}'.rstrip('0').rstrip('.') or '0' for v in vals))
def rgb(hexadecimal):
    return [int(hexadecimal[i:i+2],16)/255 for i in [0,2,4]]
def part(i,x,y,z,shape,c,a=0,rough=.83):
    line(f'{i}.body','static')
    line(f'{i}.position',(x-320)/40,(180-y)/40,z/40)
    line(f'{i}.shape',*shape)
    line(f'{i}.colour',*rgb(c))
    if a:line(f'{i}.rotation',0,0,math.sin(math.radians(a)/2),math.cos(math.radians(a)/2))
    if rough!=.83:line(f'{i}.roughness',rough)
def box(i,x,y,w,h,z,c,depth=1,a=0):
    part(i,x,y,z-depth/2,['box',w/40,h/40,depth/40],c,a)
def ball(i,x,y,r,z,c,rough=.2):part(i,x,y,z-r,['ball',r/40],c,rough=rough)
def label(i,x,y,size,caption,z=11):
    f=(960-z)/960
    line(f'{i}.label',caption);line(f'{i}.position',(x-320)*f/40,(180-y)*f/40,z/40);line(f'{i}.size',size*f/40)
def val(key,v):line('value.'+key,v)
def group(s):out.append('\n# '+s)
water='145369'; deep='092F48'; foam='65B4AE'; spray='AFE8D2'; ivory='FFF1BC'; ink='102235'; scarlet='F34024'; gold='FFC02D'; rust='AA5329'; brass='E79437'; teal='19F3B1'; iron='244056'
glass=['FF6042',teal,'B87BFF']
floor,k,lenses,goals=board(MAP)
def px(p):return 149+40*p.real,49+40*p.imag
for key,v in [('cell',1),('origin_x',-171/40),('origin_y',131/40),('duration',2700),('left',45),('start',-1),('walk',9),('heave',15),('remaining',0),('pushed',-1),('dir',0),('repeat',0),('queued',0),('locked',0),('pushes',0),('stuck',0),('bump',0)]:val(key,v)
for i,p in enumerate([k,*lenses]):
    val('x'+str(i),int(p.real));val('y'+str(i),int(p.imag))
group('The sea and wind')
box(1,320,180,750,450,-17,deep,3)
box(2,320,180,720,425,-16,water)
rng=random.Random(826)
for i in range(3,76):
    x=rng.randint(0,640); y=rng.randint(2,360)
    if 120<x<455 and 23<y<309 and (round((x-149)/40)+round((y-49)/40)*1j) in floor: x=rng.randint(0,115)
    box(i,x,y,rng.randint(5,36),rng.choice([1,1.5,2.4]),-15+i*.002,rng.choice(['256F7F','2B7E85','12445E','328D91']))
for j,(x,y) in enumerate([(19,191),(93,43),(30,299),(404,272),(161,75),(353,18),(273,291),(428,125),(80,121)]):
    for q,(dx,dy,w) in enumerate([(-6,0,13),(4,-2,7),(11,1,6)]):box(80+j*3+q,x+dx,y+dy,w,1.6,-14+q*.05,foam)
for j,(x,y) in enumerate([(44,51),(62,36),(23,33)]):
    for q in [-1,1]:box(111+j*2+q//2,x+q*3.1,y,8,2,-12+q*.2,spray,a=q*26)
group('Bellweather Light, storm reef and strike lamp')
for i,(x,y,w,h,c,a) in enumerate([
    (61,236,107,9,foam,0),(60,230,101,16,deep,0),(60,223,80,22,ink,0),(26,223,24,16,iron,25),(91,223,25,20,iron,-23),
    (53,217,58,18,'355569',0),(66,216,34,11,'627578',0),(28,245,30,2,spray,0),(83,242,46,2,foam,0),
    (60,209,46,12,ink,0),(60,198,38,12,ivory,0),(60,187,35,12,scarlet,0),(60,173,32,16,ivory,0),
    (60,157,30,16,scarlet,0),(60,141,27,17,ivory,0),(60,128,25,11,scarlet,0),(60,121,43,6,ink,0),
    (60,108,29,21,ink,0),(60,108,21,15,'416E78',0),(60,95,34,6,scarlet,0),(60,90,22,6,scarlet,0),
    (60,85,11,6,scarlet,0),(60,80,3,7,ink,0),(60,78,6,5,gold,0),(60,199,13,16,ink,0),
    (63,198,2,2,gold,0),(60,172,7,9,ink,0),(60,141,6,8,ink,0),(60,141,3,5,gold,0),
    (46,170,3,68,'B57C58',0),(40,115,2,9,ink,0),(80,115,2,9,ink,0),(60,111,42,1.6,ink,0),
    (60,254,13,2,foam,0),(61,262,23,2,foam,0),(60,275,9,2,foam,0),
]):box(120+i,x,y,w,h,-10+i*.18,c,a=a)
for i,(x,y,w,h,c) in enumerate([(60,108,19,14,ivory),(28,106,38,7,gold),(92,106,38,7,gold),(13,100,10,3,ivory),(107,100,10,3,ivory)]):
    box(160+i,x,y,w,h,-60-i*.1,c)
group('Timber deck / open water defines the playable footprint')
timber=['CB894B','D99555','DB9B5B','DA9752','E5A463']
for p in floor:
    j=int(p.imag*8+p.real)
    x,y=px(p);i=200+j*4
    box(i,x,y,39.96,39.96,-2,'563833',6)
    box(i+1,x,y-9.85,38.85,18.95,-.35,timber[(j*3)%5],2)
    box(i+2,x,y+9.85,38.85,18.95,0,timber[(j*3+1)%5],2)
    box(i+3,x+15,y+14,2.3,2.3,.25,'86482D')
for j,(r,c) in enumerate([(1,4),(3,2),(3,5)]):
    x,y=px(c+r*1j)
    for t,(w,h,z,col,angle) in enumerate([(33,33,-7,ink,0),(29,29,-5,iron,0),(17,17,-3,ink,45),(14,14,-1,brass,45),(9,9,1,ink,45),(4,4,2,'A7B9A5',45)]):
        box(440+j*6+t,x,y,w,h,z,col,a=angle)
group('Numbered sockets and corresponding Fresnel lenses')
for j,p in enumerate(goals):
    x,y=px(p); i=500+j*10
    for q,(w,h,z,c,a) in enumerate([(36,36,1.1,ink,0),(32,32,1.5,glass[j],0),(25,25,2.1,ink,0),(19,19,2.2,ink,45)]):
        box(i+q,x,y,w,h,z,c,a=a)
    for t in range(j+1):box(i+4+t,x+(t-j/2)*6,y,3,11,2.9,glass[j])
for j,p in enumerate(lenses):
    x,y=px(p); i=600+j*20
    # The small indexed glass plates move in groups of eleven bodies.
    for q,(w,h,z,c,a) in enumerate([(30,30,3.8,ink,0),(28,28,4.2,brass,0),(23,23,4.7,ink,0),(22,22,4.8,ink,45),(20,20,5.6,glass[j],0),(20,20,5.7,glass[j],45),(7,2,6.1,ivory,-20),(2,2,6.3,ivory,0)]):
        dx,dy=[(-6,-8),(-9,-5)][q-6] if q>=6 else (0,0)
        box(i+q,x+dx,y+dy,w,h,z,c,a=a)
    for t in range(j+1):box(i+8+t,x+(t-j/2)*5.5,y+1,3.1,10,6.6,ink)
group('Keeper in yellow oilskins')
x,y=px(k)
for q,(dx,dy,w,h,z,c) in enumerate([
    (-6,13,8,6,3,ink),(6,13,8,6,3.1,ink),(0,5,21,16,3.2,ink),(0,5,17,13,3.5,gold),
    (-11,5,5,11,3.9,gold),(11,5,5,11,4,gold),(-11,10,5,5,4.2,ink),(11,10,5,5,4.3,ink),
    (0,-4,20,14,4.6,ink),(0,-5,16,8,4.8,'FFD0A0'),(-4,-5,2,3,5.2,ink),(4,-5,2,3,5.2,ink),
    (0,0,8,3,5.3,'A95D32'),(0,-12,21,8,5.6,ink),(0,-12,18,6,5.9,gold),(0,-9,27,4,6.1,gold),
    (0,-12,5,4,6.2,ivory),(0,4,16,3,6.25,scarlet),(0,9,2,6,6.3,ink),
]):box(700+q,x+dx,y+dy,w,h,z,c)
group('Brass watch panel')
for i,(x,y,w,h,z,c) in enumerate([
    (548,170,164,282,-2,ink),(548,170,158,276,-1,brass),(548,170,153,271,0,ivory),
    (548,57,152,5,.5,scarlet),(548,105,130,13,.5,ink),(492,105,12,7,-24,scarlet),
    (548,105,124,7,-24,'098578'),(548,205,126,2,.9,rust),
    (320,335,606,36,1,ink),(320,335,598,30,2,ivory),
    (32,335,8,8,2.5,brass),(608,335,8,8,2.5,brass)]):
    if i not in (5,6):box(800+i,x,y,w,h,z,c)
for j in range(20):box(860+j,489.1+j*6.2,105,5.5,7,1.7,'098578' if j>1 else scarlet)
for j,c in enumerate(glass):
    box(820+j,508+j*40,157,26,17,1,ink)
    box(825+j,508+j*40,157,20,12,1.7,'596A68')
    box(830+j,508+j*40,157,20,12,-30,c)
    for t in range(j+1):box(840+j*3+t,508+j*40+(t-j/2)*5,157,2.4,8,3,ivory)
for j,(x,y,h,t) in enumerate([
    (551,45,13.4,'LAST LIGHT'),(551,80,12.5,'TIDE IN {left}S'),(551,131,12,'LENSES {locked}/3'),(551,186,11,'PUSHES {pushes}'),
    (551,225,10.5,'ARROWS / WASD'),(551,246,10.5,'WALK OR PUSH'),(551,266,10.5,'NO PULLING'),(551,291,11.3,'R TO RETRY'),
    (320,337,14,'PUSH LENSES ONTO MATCHING SOCKETS')
]):label(900+j,x,y,h,t)
group('Storm surge at high tide')
for j,(x,y,width) in enumerate([(189,257,40),(229,252,40),(269,255,40),(309,260,40),(349,256,40),(389,252,40)]):
    bottom=309 if j<3 else 269
    box(1000+j*3,x,(y+bottom)/2,width,bottom-y,-60,'18788B')
    box(1001+j*3,x-2,y,width-4,2,-60,foam)
    box(1002+j*3,x+4,y+2,18,2,-60,spray)
for j,(x,y,width) in enumerate([(180,280,10),(239,295,18),(218,273,16),(259,303,15),(221,275,9),(275,263,12),(348,264,16)]):
    box(1020+j,x,y,width,2,-60,foam)
group('Cues')
for name,tones in {
    'wood':[(0,.08,186,.14),(.01,.06,103,.18)],
    'haul':[(0,.19,88,.19),(.03,.16,99,.13),(.12,.12,141,.13)],
    'edge':[(0,.1,127,.23),(.07,.11,67,.23)],
    'lock':[(0,.44,660,.19),(.09,.5,990,.15),(.16,.3,1320,.06)],
    'horn':[(0,.61,139,.13),(0,.66,207,.12)],
    'shine':[(0,.69,440,.17),(.14,.66,660,.15),(.27,.54,880,.13),(.41,.6,1100,.11)],
    'wash':[(0,1.36,103,.2),(0,1.5,155,.15),(.68,1.35,84,.18),(.68,1.35,126,.19)]
}.items():
    line('sound.'+name,name+'.wav')
    rate=16000
    frames=[]
    for n in range(int(rate*max(start+duration for start,duration,_,_ in tones))):
        sample=0
        for start,duration,freq,amp in tones:
            t=n/rate-start
            if 0<=t<duration:
                phase=math.tau*t*freq
                sample+=amp*min(1,t/.01)*(1-t/duration)**1.8*(math.sin(phase)+.1*math.sin(3*phase))
        frames.append(int(sample*32760))
    with wave.open(str(g/(name+'.wav')),'wb') as audio:
        audio.setparams((1,2,rate,0,'NONE','NONE'))
        audio.writeframes(struct.pack('<'+'h'*len(frames),*frames))
out.append('world.complete')
(g/'game.world').write_text('\n'.join(out)+'\n')
(g/'play.keys').write_text('up up\ndown down\nleft left\nright right\nw up\ns down\na left\nd right\nr retry\n')
for name,path in [('win','uLLruuulldRldDDurruUUluRddrRRdrU'),('lose','uLLLrruuulldRldddurruUUluRddrRRdrU')]:
    trace(MAP,path)
    time=100
    lines=[]
    for b in path:
        act=dict(zip('urdl',['up','right','down','left']))[b.lower()]
        lines.extend([f'{time} 1 +{act}',f'{time+5} 1 -{act}'])
        time+=32 if b.isupper() else 22
    (g/(name+'.log')).write_text('\n'.join(lines)+'\n')
    print(name,'final input',lines[-2])
