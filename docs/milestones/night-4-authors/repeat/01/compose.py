"""Draw the side elevation of the cavern and the game's sprites."""
from math import sin,cos,pi,atan,degrees
from random import Random
from pathlib import Path
lines=[]
def add(s): lines.append(s)
def group(s): add('\n# '+s)
def fmt(v): return ('%.7f'%v).rstrip('0').rstrip('.')
def rgb(s): return ' '.join(fmt(int(s[i:i+2],16)/255) for i in (0,2,4))
def numbers(*args): return ' '.join(fmt(q) for q in args)
def body(id,shape,x,y,z,c,angle=0):
    add(f'{id}.body static\n{id}.shape {shape}\n{id}.position {numbers(x,y,z)}\n{id}.colour {rgb(c)}')
    if angle: add(f'{id}.rotation 0 0 {numbers(sin(angle/2),cos(angle/2))}')
def box(i,x,y,z,w,h,d,c,a=0):
    body(i,'box '+numbers(w,h,d),x,y,z,c,a)
def ball(i,x,y,z,r,c):
    body(i,'ball '+fmt(r),x,y,z,c)
def rod(i,x,y,z,r,length,a,c):
    body(i,'capsule '+numbers(r,length),x,y,z,c,a)
def label(i,x,y,z,t,c):
    add(f'{i}.label {t}\n{i}.size {fmt(c)}\n{i}.position {numbers(x,y,z)}')
def diamond(i,x,y,z,l,c):
    box(i,x,y,z,l,l,.08,c,pi/4)
add('world.gravity 0 0 0')
add(f'1.view {fmt(degrees(2*atan(5.625/45)))}\n1.position 0 0 45\n1.target 0 0 0')
group('Flight constants and round state. All speeds are metres per second.')
for k,v in dict(start_x=-8.18,start_y=-.55,seconds=9,duration=540,thrust=4.8,response=.13,reach=.17,
                stream_a=-2.24,stream_b=2.79,spread=1.40,wind=1.64,elapsed=0,flight=0,
                vx=0,vy=0,flies=0,one=0,two=0,three=0,
                first_x=-4.79,first_y=1.77,second_x=.30,second_y=-1.85,third_x=7.21,third_y=1.72).items():
    add(f'value.{k} {v}')
group('Lantern. The copper frame defines the hit box.')
x,y=-8.18,-.55
box(10,x,y,0,.8,1.02,.08,'bd4c23')
box(11,x,y,.09,.665,.81,.065,'ff992b')
box(12,x,y+.46,.17,.89,.135,.06,'ffe190')
box(13,x,y-.46,.18,.89,.135,.06,'ffbf56')
box(14,x-.346,y,.16,.081,.78,.06,'ffe48f')
box(15,x+.346,y,.16,.081,.78,.06,'ffe48f')
box(16,x,y+.565,.13,.51,.10,.05,'ffb555')
ball(17,x,y+.7,.04,.176,'f9c779')
ball(18,x,y+.7,.149,.111,'332342')
ball(19,x,y-.13,.215,.21,'ffed50')
diamond(20,x,y+.029,.247,.25,'ffec56')
ball(21,x,y-.17,.336,.12,'fffdd7')
group('Three fireflies. The folded wings and light move together.')
for n,(x,y) in enumerate([(-4.79,1.77),(.30,-1.85),(7.21,1.72)]):
    i=30+n*10
    ball(i,x,y,0,.245,'ffaf0c')
    ball(i+1,x,y,.127,.188,'fff85b')
    rod(i+2,x-.172,y+.26,-.036,.10,.235,.81,'cbfff6')
    rod(i+3,x+.172,y+.26,-.036,.10,.235,-.81,'cbfff6')
    ball(i+4,x,y+.212,.088,.121,'302247')
    ball(i+5,x-.036,y+.021,.284,.077,'ffffdd')
    diamond(i+6,x-.445,y-.07,-.008,.085,'fff187')
    diamond(i+7,x+.39,y+.221,-.014,.102,'fff5ab')
group('Air currents. Each column has three moving arrows and six streaks.')
for s,cx in enumerate([-2.24,2.79]):
    for j in range(3):
        q=60+s*20+2*j
        x=cx+(.36 if j==1 else -.25)
        y=2.3*(j-1)
        for k,m in enumerate([-1,1]):
            box(q+k,x+.119*m,y,-.55,.306,.088,.025,'89fff1',m*(1 if s==0 else -1)*.65)
    for j in range(6):
        x=cx+[-.90,.09,.83,-.63,.66,-.083][j]
        box(66+20*s+j,x,(j-2.5)*1.12,-.57,.060,.16+j%3*.13,.025,'64d4e4')
group('The coral edge of each rock is solid. All rock bodies are 100 through 116.')
# Static rocks, with progressively inset darker bands.
rocks=[(0,5.55,23,3.10,0),(0,-5.55,23,3.10,0),(-10.52,0,2.04,13,0),(10.52,0,2.04,13,0)]
for x,y,l in [(-4.8,-3.02,4.52),(.26,3.04,4.56),(5.30,-3.04,4.68),
              (-8.93,3.67,1.95),(-6.34,4.35,2.2),(-3.31,4.36,1.57),(-1.35,4.22,2.56),
              (3.97,4.35,2.42),(6.3,4.51,1.72),(8.99,3.66,1.99),
              (-8.20,-4.24,1.86),(-.74,-4.4,2.06),(8.69,-3.95,2.39)]:
    rocks.append((x,y,l,l,pi/4))
for n,(x,y,w,h,a) in enumerate(rocks):
    box(100+n,x,y,-.086,w,h,.12,'fd967e',a)
group('Rock faces. Inset layers share the silhouettes of the solid stone.')
for n,(x,y,w,h,a) in enumerate(rocks):
    for layer,(z,inset,color) in enumerate([(.095,.186,'97537c'),(.205,.38,'543963'),(.32,.93,'2b2249')]):
        scale=(45-z)/(45+.086)
        box(120+n+layer*20,x*scale,y*scale,z,(w-inset)*scale,(h-inset)*scale,.065,color,a)
# irregular internal facets
for n,(x,y,l) in enumerate([(-4.8,-3.02,4.52),(.26,3.04,4.56),(5.30,-3.04,4.68)]):
    sign=1 if y>0 else -1
    x*=.985
    diamond(180+3*n,x+.30,y+.24*sign,.44,l-.99,'221c3c')
    diamond(181+3*n,x-.55,y-.59*sign,.55,.321,'67477a')
    diamond(182+3*n,x-.84,y-.30*sign,.56,.14,'b96283')
group('Deep cave walls. Distant turquoise silhouettes are scenery.')
box(200,0,0,-6.8,29,18,.2,'18667d')
rng=Random(72)
for layer,(z,col) in enumerate([(-5.4,'1a546e'),(-4.17,'1d435f'),(-2.61,'223553')]):
    for s in [-1,1]:
        for j in range(8):
            i=210+20*layer+10*int(s==1)+j
            x=-11.2+j*3.1+rng.uniform(-.45,.45)
            y=s*(4.68+.46*layer+rng.uniform(-.58,.58))
            w=rng.uniform(3.35,5.28)
            box(i,x,y,z,w,w,.16,col,pi/4)
for j in range(30):
    x=rng.uniform(-10,10)
    y=rng.uniform(-4,4)
    h=rng.uniform(.034,.079)
    diamond(280+j,x,y,-1.71,h,rng.choice(['518796','4ba5ae','6194ac']))
group('Top stripe. Ink, saffron and mint paper.')
ink='201932'
box(320,0,4.83,1,24,1.75,.12,ink)
box(321,-6.38,4.688,1.26,5.904,1.07,.08,'ffda84')
box(322,-.37,4.688,1.26,5.78,1.07,.08,'bff5e3')
box(323,6.03,4.688,1.26,6.54,1.07,.08,'ffe1a6')
label(324,-5.94,4.66,1.44,'WICKLIGHT',.46)
diamond(325,-8.70,4.67,1.385,.492,'bc452c')
diamond(326,-8.70,4.68,1.48,.26,'fff8b6')
label(327,-.37,4.66,1.46,'FIREFLIES {flies}/3',.401)
label(328,4.52,4.66,1.46,'FLAME {seconds}S',.378)
for j in range(9):
    box(330+j,6.337+j*.297,4.665,1.45,.221,.445,.07,'f57331')
    box(340+j,6.337+j*.297,4.665,1.35,.221,.445,.07,'713851')
group('Control strip')
box(350,0,-4.95,1,25,1.92,.1,ink)
box(351,0,-4.709,1.25,18.64,.976,.06,'c7eee4')
label(352,0,-4.68,1.42,'ARROWS / WASD   CATCH ALL 3   R TO RESTART',.363)
for i,x in enumerate([-8.59,8.59]):
    diamond(353+i,x,-4.67,1.45,.264,'32667c')
add('world.complete')
Path('game/game.world').write_text('\n'.join(lines)+'\n')
