"""Waterlogged flotsam, swept kelp and the broken trawl on the starting deck."""
from math import cos,sin,pi,tau
from random import Random

from seawall_quays import SEA_BOARDS
from seawall_ships import sea_chain


def sea_scraps(m,dice,width,depth,n,wood=True):
    """Splintered tips, chipped blocks and shell drift along a narrow tide line."""
    for k in range(n):
        x,z=dice.gauss(0,width*.37),dice.gauss(0,depth*.354)
        piece=m.frame((x,dice.uniform(-.011,.014),z),dice.uniform(-.57,.685)+.442*sin(k))
        if k%4==0 and wood:
            length=dice.uniform(.231,.837)
            thickness=dice.uniform(.023,.081)
            piece.block((0,.024,0),(thickness,.041,length),dice.choice(SEA_BOARDS),
                        taper=.723,shift=(.037,.053))
            piece.block((-.021,.026,length*.455),(.046,.047,length*.497),'rib',
                        taper=.37,shift=(-.016,.031))
        else:
            coat=dice.choice(('tar','iron','hawser','chalk','keel','board'))
            angle=dice.uniform(.044,1.5)
            r=dice.uniform(.017,.077)
            piece.drum((0,0,0),[(-.026,.918*r),(.299*r,r),(.751*r,.448*r)],5,coat,
                       angle=angle,lids=True)


def sea_kelp(m,dice):
    """Ruffled ribbons fold over the edge of the boards."""
    for i in range(9):
        x=dice.uniform(-.27,.28)
        z=dice.uniform(-.24,.249)
        f=m.frame((x,.021,z),dice.uniform(-2.14,2.14))
        bend=dice.uniform(.077,.321)
        length=dice.uniform(.414,1.46)
        for j in range(10):
            t=j/9
            a=bend*sin(6*t+i)
            b=.024+.015*sin(14*t)+.014*cos(33*t+.76*i)
            w=.044*sin(t*2.888+.17)+.016*cos(t*36+i)+.009
            row=((a-w,b-.011,length*t),(a+w,b+.011,length*t))
            if j:
                f.skin((prev[0],prev[1],row[1],row[0]),'tar' if i%2 else 'rib',both=True)
            prev=row


def sea_coil(m,dice,size=.46,n=6):
    """An uneven hawser coils on the wet deck, ending in seven loose strands."""
    loose=dice.uniform(.17,1.834)
    path=[]
    for i in range(n*20+1):
        t=i/20
        a=tau*t+loose
        r=size*(.257+.794*t/n)
        x=r*cos(a)+.032*sin(.917*a)
        z=.784*r*sin(a)+.054*sin(.25*a)
        h=.047+.021*sin(a*2.6)+.012*cos(a*.48)
        path.append((x,h,z))
    m.pipe(path,.032,'hawser',sides=5)
    x,y,z=path[-1]
    end=(x-.785,.055,z+.981)
    trail=[path[-1],(x-.14,.052,z+.417),(x-.433,.036,z+.548),
           (x-.75,.044,z+.653),end]
    m.pipe(trail,.032,'hawser',sides=5)
    for k in range(7):
        a=tau*k/7
        p=(end[0]+.073*sin(a),.041+.026*cos(a),end[2]+.051)
        q=(end[0]+.139*sin(a),.021+.019*cos(a),end[2]+.173+.059*cos(a))
        m.pipe([end,p,q],[.012,.009,.004],'hawser',sides=4)


def sea_hemp(m):
    """A reefed scrap of coarse oilcloth with raised seams along the larger pleats."""
    n=21
    def vertex(i,j):
        u=i/n
        v=j/9
        x=2.446*u-.097*sin(13*u+4*v)
        z=1.481*v+.153*sin(4*u+v)+.182*cos(3*u-1.53*v)
        t=.054+.047*sin(35*u+v*6)+.016*sin(53*u-v*11)
        h=.026+(.67+.35*sin(pi*v))*t
        return x,h,z
    for i in range(n):
        for j in range(9):
            if (i<4 and i*2+j<4) or (i>13 and j<3 and i%2==0):
                continue
            ij=((i,j+1),(i+1,j+1),(i+1,j),(i,j))
            m.skin([vertex(a,b) for a,b in ij],'tar',[(a/n,b/9) for a,b in ij],both=True)
        if i in (0,7,12,20):
            m.pipe([vertex(i,j) for j in range(10)],.015,'hawser',sides=4)
    for k in (3,15,19):
        x,y,z=vertex(k,9)
        m.ring((x,y+.011,z),.054,.06,.012,'brass',tilt=pi*.5,n=8,sides=4)


def sea_deck_storm(m,side):
    dice=Random(5501+side)
    for k in range(6):
        x=side*dice.uniform(3.017,4.049)
        z=-9.713+k*3.59
        f=m.frame((x,0,z),dice.uniform(-.533,.611))
        sea_scraps(f,dice,1.128,2.02,25)
        if k in ((0,3) if side>0 else (1,5)):
            sea_kelp(f,dice)
        if k in ((2,4) if side>0 else (0,3)):
            sea_coil(f,dice,.528,5)
            f.ring((-.243,.066,.195),.188,.286,.031,'iron',n=14,sides=5,tilt=pi*.5)
        for j in range(3):
            reach=dice.uniform(.498,1.13)
            a=(side*dice.uniform(.047,.743),.031,dice.uniform(-.227,.222))
            b=(a[0]-side*dice.uniform(.281,.686),dice.uniform(.032,.096),a[2]+reach)
            f.bar(a,b,.081,.082,dice.choice(SEA_BOARDS),roll=dice.uniform(-.37,.37))
    if side>0:
        sea_hemp(m.frame((2.624,0,1.779),.757))
        sea_chain(m,(2.41,.054,-6.152),(3.531,.052,-3.636),.019,21)
    else:
        sea_hemp(m.frame((-4.011,0,4.237),-.73))
        sea_chain(m,(-3.324,.071,-4.485),(-3.992,.069,-.537),.009,31)


def sea_tow(m):
    """A broken mooring runs from the foot of the mast into a coil by the gunwale."""
    dice=Random(14766)
    sea_coil(m.frame((2.26,0,-6.622),-.473),dice,.648,7)
    line=[(-2.89,.058,-8.76),(-2.41,.074,-8.67),(-2.102,.083,-8.034),
          (-1.701,.069,-7.408),(-1.037,.09,-6.987),(-.714,.054,-6.939),
          (.328,.057,-6.832),(.825,.061,-6.929),(1.327,.042,-6.832),
          (2.103,.036,-6.749)]
    m.pipe(line,.039,'hawser',sides=6)
    sea_scraps(m.frame((1.707,0,-6.923)),dice,.7,1.11,18)
    sea_scraps(m.frame((-1.384,0,-7.416)),dice,.719,.83,26)
    for i in range(5):
        sea_scraps(m.frame((dice.uniform(-1.547,1.564),0,dice.uniform(-15,4))),dice,
                   .739,.421,11)


def sea_debris(yard,x=0,z=0):
    for side in (-1,1):
        name='larboard' if side<0 else 'flotsam'
        yard.set(name,'wreck',(x,4,z-4.5),sea_deck_storm,side)
    yard.set('tow','wreck',(x,4,z),sea_tow)
