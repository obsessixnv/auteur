from pathlib import Path
from math import sin,cos,pi
g=Path('game')
out=['# CHIMNEY CHASE','world.gravity 0 0 0','1.view 17.06153','1.position 0 0 60','1.target 0 0 0']
values=dict(turn=1,goal=24,you=0,rival=0,stamina=2,capacity=2,rival_pace=3,step=1,origin=-12,wind=4,next=2,remaining=0,from_you=0,from_rival=0,duration=15,leap=0,body_height=.61,rear_leg=-.38,front_leg=.4,toe=.05,low_jump=.34,high_jump=.99,rival_jump=.72,perch=1.49,stretch=.19)
for k,v in values.items():out.append(f'value.{k} {v}')
for i,v in enumerate([4,2,6,5,2,6,5,4,0]):out.append(f'value.stride{i+1} {v}')
def num(v):return f'{v:.6g}'
def vec(*v):return ' '.join(map(num,v))
def colour(c):return vec(*[int(c[i:i+2],16)/255 for i in [0,2,4]])
n=1000
def body(shape,x,y,z,c,angle=0,id=None):
    global n
    if id is None:id=n;n+=1
    out.extend([f'{id}.body static',f'{id}.shape {shape}',f'{id}.position '+vec(x,y,z),f'{id}.colour '+colour(c)])
    if angle:out.append(f'{id}.rotation '+vec(0,0,sin(angle/2),cos(angle/2)))
def box(x,y,z,w,h,d,c,angle=0,id=None):body('box '+vec(w,h,d),x,y,z,c,angle,id)
def ball(x,y,z,r,c,id=None):body('ball '+num(r),x,y,z,c,id=id)
def label(x,y,z,sz,name):
    global n
    out.extend([f'{n}.label {name}',f'{n}.position '+vec(x,y,z),f'{n}.size {sz}'])
    n+=1
ink='15172e';slate='242548';cream='fff4ce';sun='ffaf32';rose='ec485a';mint='34e0cb';peach='ffa17b'
out+=['','# Sky and the mill district']
box(0,0,-10,44,24,.25,'ed7969')
box(0,3,-9.6,44,8.5,.25,'ffab72')
box(0,5.2,-9.4,44,4,.2,'ffc979')
ball(7.7,3.8,-7,1.95,'ffeb99')
for i,x in enumerate(range(-17,18,2)):
    h=[2.5,3.25,2.1,3.85,3.1][i%5]
    box(x,h-3,-6,1.95,6,.45,'cd677c')
    box(x+.46,h+.35,-6,.36,.7,.4,'cd677c')
    for j in range(2):box(x-.51+j*.48,h-.53,-5.7,.22,.38,.1,'ffc580')
for x,y,w in [(-8,4.75,3.5),(-1,4.15,3.6),(10,4.9,1.7),(-7,-1.7,4.2),(4,-1.6,3.3)]:
    box(x,y,-4,w,.13,.1,'ffdfa7')
    box(x+.35,y+.24,-4,w*.5,.13,.1,'ffdfa7')
out+=['','# Two rows of eaves and chimney pots']
def roofs(y,c,other):
    box(0,y-1.6,-2,35,3.2,.35,ink)
    for i in range(-5,6):
        x=i*3
        wall=[ink,'242343','36305b','202648'][i%4] if not other else ['383256','332742',ink,'1f2341'][i%4]
        box(x,y-1.63,-1.22,2.78,2.86,1.25,wall)
        box(x,y-.23,-.52,2.88,.18,1.4,ink)
        box(x,y-.08,-.48,2.94,.16,1.5,c,id=(300 if other else 400) if i==0 else None)
        for k in range(3):
            box(x+.73*(k-1),y-1.55,-.55,.39,.82,.16,['ffb449','fe8a45','575274','ffc981','575274'][(i*3+k)%5])
        if i not in (-5,-4,4):
            box(x-1.02,y+.27,-1.15,.38,.54,.48,wall)
            box(x-1.02,y+.58,-1.13,.53,.12,.55,ink)
    for j in range(24):
        x=j-12
        box(x,y-.36,.28,.14 if j%3 else .22,.16 if j%3 else .27,.05,cream if j%3 else c)
    # Last chimney with a gold flag and a band of ivory brick
    box(12,y+.65,-1.1,1.48,1.3,1.2,'883847')
    box(12,y+.44,-.45,1.5,.17,.12,'ffdba1')
    box(12,y+1.29,-1.06,1.78,.26,1.4,ink)
    box(12,y+1.43,-1.06,1.84,.12,1.4,cream)
    box(12.69,y+2.18,-.56,.09,1.48,.08,ink)
    box(13.45,y+2.5,-.5,1.46,.65,.1,sun)
    box(13.31,y+2.5,-.43,.2,.65,.1,cream)
    ball(12.69,y+2.97,-.56,.105,sun)
    box(-11,y-1.58,.44,6.45,1.34,.3,cream)
    box(-14.18,y-1.58,.63,.36,1.34,.12,c)
    label(-10.93,y-1.58,.71,.46,'RIVAL {rival}/{goal}' if other else 'YOU {you}/{goal}')
roofs(2,mint,False)
roofs(-3.8,rose,True)
out+=['','# Stray cats, each part follows its body']
def cat(base,y,fur,trim):
    x=-12
    def part(i,u,v,z,w,h,c,angle=0):box(x+u,y+v,z,w,h,.2,c,angle,base+i)
    part(0,0,.61,.8,1.18,.61,fur)
    part(1,.38,1.15,.82,.94,.79,fur)
    part(2,.07,1.52,.83,.31,.39,fur,pi/4)
    part(3,.68,1.52,.83,.31,.39,fur,pi/4)
    part(4,.3,1.2,1,.14,.21,cream)
    part(5,.72,1.2,1,.14,.21,cream)
    part(6,.86,.98,1,.24,.14,trim)
    part(7,.26,.81,1.08,.7,.18,trim)
    part(8,-.4,.99,1,.89,.18,trim,-.34)
    part(9,-.85,.75,.73,.22,.86,fur,.8)
    part(10,-1.13,1.1,.73,.21,.45,fur)
    part(11,-1.13,1.36,.74,.21,.21,trim)
    part(12,-.38,.22,.77,.27,.44,fur)
    part(13,.4,.22,.77,.27,.44,fur)
    part(14,-.33,.09,.93,.35,.17,cream)
    part(15,.45,.09,.93,.35,.17,cream)
cat(100,2,'101728',mint)
cat(200,-3.8,'1a1128','ff5062')
out+=['','# Scoreboard']
box(0,7.28,0,35,3.46,.32,ink)
box(0,7.39,.21,30,2.38,.24,cream)
box(-14.8,7.39,.36,.4,2.38,.12,mint)
box(14.8,7.39,.36,.4,2.38,.12,rose)
label(-8.92,7.38,.45,.77,'CHIMNEY CHASE')
label(5.37,7.92,.45,.48,'FIRST TO 24 GETS THE CHIMNEY')
label(5.37,6.89,.45,.42,'RIVAL +3 EACH TURN. TIES LOSE!')
box(0,-7.76,.15,36,3.26,.32,ink)
box(0,-7.22,.42,30,2.33,.22,cream)
label(-12.42,-6.7,.62,.44,'TURN {turn}/8')
label(-6.97,-6.7,.62,.44,'ENERGY {stamina}/2')
label(-.76,-6.7,.62,.44,'RECOVER +1')
label(5.34,-6.7,.62,.44,'SPRINT +{wind}')
label(11.45,-6.7,.62,.44,'NEXT +{next}')
out.append('world.complete')
(g/'game.world').write_text('\n'.join(out)+'\n')
(g/'play.keys').write_text('d sprint\na recover\nright sprint\nleft recover\n')
for name,seq in [('win','daddada'),('lose','ddadaadd')]:
    log=[]
    for i,c in enumerate(seq):
        action='sprint' if c=='d' else 'recover'
        log.extend([f'{30*i} 1 +{action}',f'{30*i+1} 1 -{action}'])
    (g/(name+'.log')).write_text('\n'.join(log)+'\n')
