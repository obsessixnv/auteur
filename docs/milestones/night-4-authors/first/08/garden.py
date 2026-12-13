"""Generate Pipe Bloom's miniature garden on a 640 x 360 drawing grid."""
from math import sin, cos, radians
from pathlib import Path
lines = ['# PIPE BLOOM   /   a greenhouse in miniature','world.gravity 0 0 0',
         '1.view 16.260205','1.position 0 0 35','1.target 0 0 0','']
ink='123436'
pine='235452'
mint='98e5bd'
tile='3b756d'
gold='ffbd43'
snow='fff7dc'
copper='d47846'
clay='ff995d'
sky='2fbcff'
water='178cee'
foam='95ffff'
rose='ff5979'
leaf='9ada56'
lime='d9fc6b'
jade='47af64'
navy='194060'
shade='152833'
dirs=[(0,-1),(1,0),(0,1),(-1,0)]
initial=[2,2,1,3,2, 0,1,1,3,0, 1,2,0,3,1, 0,3,2,0,1]
def f(v): return ('%.7f'%v).rstrip('0').rstrip('.') if v else '0'
def pos(x,y,z): return ' '.join(map(f,[(x-320)/36,(180-y)/36,z/36]))
def value(name,v): lines.append(f'value.{name} {v}')
def colour(c): return ' '.join(f(int(c[k:k+2],16)/255) for k in (0,2,4))
serial=2
def nextid():
    global serial
    serial+=1
    return serial
def block(x,y,z,w,h,col,d=1,angle=0,id=None):
    k=id or nextid()
    geom='box '+' '.join(f(v/36) for v in [w,h,d]) if h else 'ball '+f(w/36)
    lines.extend([f'{k}.body static',f'{k}.shape {geom}',f'{k}.position {pos(x,y,z)}',f'{k}.colour {colour(col)}'])
    if angle:
        t=radians(angle)*.5
        lines.append(f'{k}.rotation 0 0 {f(sin(t))} {f(cos(t))}')
def dot(x,y,z,r,col,id=None): block(x,y,z,r,0,col,id=id)
def label(x,y,size,text,depth=1):
    k=nextid()
    lines.extend([f'{k}.label {text}',f'{k}.position {pos(x,y,depth)}',f'{k}.size {f(size/36)}'])
def title(name): lines.extend(['','# '+name])
title('The flood clock starts when you turn your first elbow')
for k,v in [('turns',0),('elapsed',0),('flood',0),('limit',1800),('wet',2),('cursor',6),('columns',5),('rows',4),('pitch',60),('origin_x',200),('origin_y',87),('scale',36),('arm_reach',11),('cuff_reach',24),('channel_reach',12),('flood_floor',-3),('head_x',-2.5),('head_y',0.916667),('heading',1)]:
    value(k,v)
for i,n in enumerate(initial): value('pipe_'+str(i),n)
title('Cabinet and instructions')
block(320,180,-6,664,380,ink)
block(320,28,-4,600,34,snow)
block(320,28,-2,7,34,ink)
block(473,28,-2,5,34,ink)
label(172,28,21,'PIPE BLOOM')
label(396,28,13,'TURNS {turns}')
label(548,28,13,'FLOOD {flood}%')
for x in [45,292]:
    for j in range(4):
        dx,dy=dirs[j]
        dot(x+dx*7,28+dy*7,0,5,rose)
    dot(x,28,3,5,gold)
label(320,329,13,'ARROWS MOVE    Q/E TURN    OR CLICK A PIPE',16)
title('Greenhouse beds')
for cx in [89,551]:
    block(cx,177,-4,138,240,pine)
    block(cx,177,-3,130,232,ink)
    block(cx,177,-2,125,227,mint)
block(320,177,-4,304,244,pine)
for i in range(20):
    x=200+i%5*60
    y=87+i//5*60
    block(x,y,-1,57,57,tile,id=700+i)
    for dx,dy in [(-23,-23),(23,23)]:
        dot(x+dx,y+dy,-.5,1.9,mint)
block(260,147,0,57,57,gold,d=.4,id=721)
title('Tank and outlet')
block(89,85,0,80,30,navy)
block(89,118,0,76,77,navy)
block(89,113,1,64,75,sky)
block(89,83,2,64,9,foam)
for x,y,r in [(72,98,4),(96,110,3),(105,123,4),(75,126,2)]:
    dot(x,y,2,r,foam)
for y in [74,153]:
    block(89,y,3,89,10,copper)
    block(89,y-3,4,89,4,gold)
block(149,87,1,44,20,shade)
block(149,87,2,44,16,clay)
block(149,87,4,44,8,sky)
block(132,87,5,7,24,gold)
block(150,84,6,9,4,foam,angle=-35)
block(150,90,6,9,4,foam,angle=35)
label(88,176,15,'TANK')
block(89,194,-1,93,2,jade)
label(89,212,11,'FIRST TURN')
label(89,229,11,'STARTS THE')
label(89,255,18,'30 SEC')
label(89,278,11,'FLOOD CLOCK')
title('Rose bed and rising water')
label(551,84,14,'FLOWER')
label(551,106,11,'FLOOD LINE')
block(551,126,-1,104,4,rose,id=779)
for xx in [503,599]:
    block(xx,126,0,5,9,rose)
block(551,221,0,7,52,jade)
for x,y,angle,c in [(538,216,-32,jade),(564,205,32,jade),(539,214,-32,leaf),(563,203,32,leaf)]:
    block(x,y,1 if c==jade else 2,23,11,c,angle=angle)
dot(551,190,0,9,jade)
for i,(x,y) in enumerate([(544,183),(558,183),(551,178)]):
    dot(x,y,1,8,rose,id=751+i)
for i in range(8):
    t=radians(i*45)
    dot(551+16*cos(t),176+16*sin(t),-40,11,rose,id=760+i)
dot(551,176,-40,10,gold,id=768)
block(496,267,0,56,20,shade)
block(496,267,1,56,16,clay)
block(496,267,2,56,8,snow)
block(496,267,-40,56,8,sky,id=770)
block(515,267,4,7,24,gold)
block(551,264,3,65,41,copper)
block(551,263,4,57,39,clay)
block(551,242,5,76,12,copper)
block(551,239,6,76,6,gold)
block(551,266,6,8,8,rose,angle=45)
block(551,288+81,10,121,162,water,id=780)
block(551,288,11,121,4,foam,id=781)
# An opaque lip masks the parts of the flood gauge below the planter.
block(551,298,12,129,20,ink)
block(551,295,13,135,5,pine)
block(551,360,12,129,111,ink)
# Keep instructions clear of the moving gauge.
block(320,328,14,593,36,mint)
title('Elbows. Each tile has two arms, two ferrules and two water channels')
for i,n in enumerate(initial):
    x=200+i%5*60
    y=87+i//5*60
    k=1000+i*10
    for j in range(2):
        dx,dy=dirs[(n+j)%4]
        a=90 if dx else 0
        block(x+11*dx,y+11*dy,1,19,39,shade,angle=a,id=k+j)
        block(x+11*dx,y+11*dy,2,16,38,clay,angle=a,id=k+2+j)
        block(x+24*dx,y+24*dy,3,22,6,gold,angle=a,id=k+4+j)
        block(x+12*dx,y+12*dy,4,8,36,snow,angle=a,id=k+6+j)
        block(x+12*dx,y+12*dy,5 if i in (0,5) else -40,8,36,sky,angle=a,id=k+8+j)
title('Drop at the open end')
dot(230,147,7,6,water,id=790)
dot(228,145,11,2,foam,id=791)
lines.extend(['','world.complete'])
Path('game/game.world').write_text('\n'.join(lines)+'\n')
