"""Generate the desk's built-in shapes and the four local sounds."""
from pathlib import Path
from math import atan,degrees,sin,cos,pi,exp
import wave,struct
game=Path('game')
out=[]
def lines(*args):out.extend(args)
navy='142434'
iron='314358'
belt='263749'
steel='496077'
cream='fff7dc'
white='fffff6'
paper='ffeab9'
wheat='fcb255'
gold='ffca55'
blue='259dc8'
red='ff534e'
mint='45e898'
routes=['ff4c3b','00bed6','ffc022']
def rgb(c):return ' '.join(f'{v/255:.4f}' for v in bytes.fromhex(c))
def num(x):return f'{x:.6f}'.rstrip("0").rstrip(".") or "0"
def p(*a):return ' '.join(num(v) for v in a)
def scale(z):return (1-z/2000)/20
def pos(x,y,z):
    k=scale(z)
    return p((x-320)*k,(180-y)*k,z/20)
def body(i,x,y,z,w,h,col,angle=0,depth=0.7):
    k=scale(z)
    shp=('box '+p(w*k,h*k,depth/20)) if h else ('ball '+num(w*k/2))
    lines(f'{i}.body static',f'{i}.shape {shp}',f'{i}.position {pos(x,y,z)}',f'{i}.colour {rgb(col)}')
    if angle:lines(f'{i}.rotation 0 0 {p(sin(angle/2),cos(angle/2))}')
def label(i,x,y,z,h,s):
    lines(f'{i}.label {s}',f'{i}.position {pos(x,y,z)}',f'{i}.size {num(h*scale(z))}')
def val(k,v):lines(f'value.{k} {v}')
manifest=[2,1,3,2,3,1,1,3,2,1,2,3]
lines('# Pier Post   /   front elevation','world.gravity 0 0 0','1.view '+num(degrees(2*atan(180/2000))),'1.position 0 0 100','1.target 0 0 0','')
for name,v in dict(sent=0,bad=0,good=0,total=len(manifest),max_bad=2,port=manifest[0],age=0,flight=0,choice=0,launch=0,
                   first_window=180,shorten=8,flight_ticks=26,gate_entry=297,gate_exit=343,
                   pitch=122,belt_y=154,drop_y=296,clock_segments=15,screen_width=640,screen_height=360,px=20,
                   feed_in=90,slots_visible=4,tread_spacing=44,treads=11,layer_off=-89,layer_score=-61,layer_flash=56,layer_clock=-39,layer_cover=-36,layer_finish=-33,layer_title=-56).items():val(name,v)
lines('','# Shipping manifest in order from the gate to the back of the belt.')
for n,dest in enumerate(manifest):val(f'tag_{n}',dest)
lines('')
for sound in ['ping','bump','won','lost']:lines(f'sound.{sound} {sound}.wav')
lines('','# Enamel case and lettering')
body(2,320,180,-72,680,400,navy)
body(3,320,180,-70,628,348,iron)
body(4,320,180,-68,620,340,navy)
body(5,320,45,-66,610,61,cream)
body(6,320,45,-64,2,41,wheat)
body(7,512,45,-64,2,41,wheat)
# Envelope
body(8,49,39,-63,43,30,red)
body(9,49,39,-62,36,23,white)
body(10,40.5,35,-61,24,4,red,-0.65)
body(11,57.5,35,-61,24,4,red,0.65)
label(12,191,35,-60,22,'PIER POST')
label(13,167,63,-60,10,'CLICK A PORT TO MATCH THE DOTS')
label(14,416,35,-60,15,'SENT {sent}/{total}')
label(15,570,35,-60,15,'BAD {bad}/{max_bad}')
body(16,416,57,-64,161,13,iron)
for i in range(len(manifest)):
    body(20+i,344.5+13*i,57,-62,10,9,navy)
    body(40+i,344.5+13*i,57,-90,10,9,mint)
    body(60+i,344.5+13*i,57,-90,10,9,red)
for i in range(2):
    body(80+i,550+40*i,57,-64,33,13,iron)
    body(82+i,550+40*i,57,-90,29,9,red)
lines('','# Belt, sliding tread lines, right-hand dispatch clock')
body(90,194,154,-65,425,114,iron)
body(91,194,154,-64,423,101,belt)
for i in range(11):body(100+i,44*i,154,-62,4,100,steel)
body(111,409,155,-58,17,133,navy)
body(112,201,207,-55,410,8,steel)
for i in range(3):body(113+i,58+61*i,208,-52,5,0,cream)
body(116,520,148,-51,208,126,iron)
body(117,520,148,-49,198,116,cream)
label(118,520,119,-45,19,'PORT {port}')
label(119,520,183,-45,11,'BEAT THE CLOCK')
# The dark clock face masks the score until the shutter closes.
label(170,520,151,-46,15,'SCORE  {good}')
body(120,520,151,-42,170,21,navy)
body(171,520,118,-89,193,43,cream)
body(172,520,183,-89,193,29,cream)
body(173,520,183,-89,158,7,mint)
body(174,520,183,-89,158,7,red)
body(175,508,118,-89,23,9,mint,-.76)
body(176,527,113,-89,39,9,mint,.77)
body(177,520,116,-89,40,9,red,.7854)
body(178,520,116,-89,40,9,red,-.7854)
body(179,167,63,-89,290,15,cream)
body(180,167,63,-89,264,6,mint)
body(181,167,63,-89,264,6,red)
for i in range(15):
    body(130+i,443+11*i,151,-39,9,13,red if i<3 else gold if i<6 else mint)
# Scanner
body(150,320,154,-50,154,132,gold)
body(151,320,154,-48,144,122,navy)
body(152,320,154,-46,140,110,iron)
body(153,320,98,-42,93,22,gold)
label(154,320,98,-40,12,'GATE')
for i in range(2):
    body(155+i,263+114*i,99,-42,6,0,cream)
    body(157+i,263+114*i,212,-42,6,0,cream)
for i in range(3):
    body(160+2*i,32+i*71,92,-51,14,4,cream,-0.52)
    body(161+2*i,32+i*71,98,-51,14,4,cream,0.52)
lines('','# Parcels, 10 IDs per group, with paper tape and a one-to-three dot postage band')
for i,port in enumerate(manifest):
    j=200+10*i
    x=297-122*i
    y=154
    z=37-5*i
    body(j,x,y,z,82,66,'f6a253',depth=3)
    body(j+1,x,y-2,z+2,82,62,'ffc87c')
    body(j+2,x,y-2,z+3,18,62,'ffedc5')
    body(j+3,x,y-1,z+4,82,34,routes[port-1])
    for n in range(port):
        body(j+4+n,x+(n-(port-1)/2)*21,y-1,z+4.7,13,0,white)
lines('','# Destination hoppers and end-of-shift ticket, behind the controls')
body(400,320,286,-54,610,116,iron)
body(401,320,314,50,582,48,cream)
label(402,320,302,52,15,'SHIFT WON!     {good}/{total} DELIVERED')
label(403,320,326,52,15,'SHIFT LOST     {bad} BAD DELIVERIES')
body(404,320,302,54,583,25,iron)
body(405,320,326,54,583,25,iron)
body(406,320,326,46,562,8,mint)
body(407,320,302,46,562,8,red)
for i,x in enumerate([120,320,520]):
    j=420+10*i
    body(j,x,258,50,174,48,navy)
    body(j+1,x,260,52,166,35,routes[i])
    body(j+2,x,242,54,166,6,belt)
    for n in range(i+1):
        body(j+3+n,x+(n-i/2)*21,261,53,13,0,white)
    body(j+6,x,242,46,166,6,mint)
    body(j+7,x,242,46,166,6,red)
lines('','world.complete')
(game/'game.world').write_text('\n'.join(out)+'\n')
def sound(name,notes):
    rate=22050
    raw=[]
    for f,d in notes:
        for i in range(int(rate*d)):
            t=i/rate
            volume=min(1,t/.004)*max(0,1-t/d)**1.5
            v=volume*(sin(2*pi*f*t)+.18*sin(4*pi*f*t))
            raw.append(int(v*8500))
    with wave.open(str(game/(name+'.wav')),'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','not compressed'))
        wav.writeframes(struct.pack(f'<{len(raw)}h',*raw))
sound('ping',[(784,.08),(1046.5,.15)])
sound('bump',[(220,.12),(146.8,.23)])
sound('won',[(523.25,.1),(659.25,.1),(784,.1),(1046.5,.4)])
sound('lost',[(311.1,.17),(233.1,.16),(155.6,.4)])
