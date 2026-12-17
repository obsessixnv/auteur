"""The Inverted Dock. A decaying ship hangs upside down over the nave."""
from math import cos, sin, pi
from random import Random

from seawall_coast import sea_fly
from seawall_needles import sea_arch, sea_halfarc
from seawall_quays import SEA_BOARDS
from seawall_ships import sea_chain, sea_line, sea_torn


def sea_nave(m):
    """One transverse vault and its two tall clerestory bays."""
    for side in (-1,1):
        aisle=m.frame((34*side,0,0),-side*pi*.5)
        aisle.block((0,-4,0),(17.96,19.5,3.8))
        aisle.block((0,5.91,0),(18.034,.712,4.442),taper=.917)
        for k in (-1,0,1):
            x=k*7.921
            aisle.block((x,14.61,0),(1.41,17.598,2.573),taper=.906)
            aisle.drum((x,0,1.468),[(-8,1.337),(0,.973),(1,1.191),(1.45,.698),
                       (14,.567),(14.54,.834),(19.436,.683),(21.644,.473)],8)
            aisle.block((x,2.106,2.306),(1.881,19.11,2.183),taper=.368,shift=(0,-.394))
        for sign in (-1,1):
            x=3.958*sign
            sea_arch(aisle,(x,15.292,0),3.345,5.483,.815,2.678,stones=7,seam=.016)
            sea_arch(aisle,(x,15.292,1.351),3.132,5.369,.485,.872,stones=7)
            aisle.block((x,11.284,.173),(.376,10.223,.829),taper=.824)
            aisle.ring((x,17.737,.084),1.299,1.324,.212,n=16,sides=5)
            for k in (-1,1):
                sea_arch(aisle,(x+k*1.617,14.137,0),1.437,2.011,.303,.827,stones=4)
        aisle.block((0,22.341,0),(18,2.559,3.47))
        aisle.block((0,24.229,0),(18,1.263,4.282),taper=1.145)
        for i in range(10):
            a,b=sea_halfarc(32.791,27.176,i/10)
            c,d=sea_halfarc(32.791,27.176,(i+1)/10)
            wall=[(side*a,23.965+b,-9.01),(side*a,23.965+b,9.01),
                  (side*c,23.965+d,9.01),(side*c,23.965+d,-9.01)]
            if side<0:
                wall=wall[::-1]
            m.skin(wall,both=True)
        for orientation in (-1,1):
            path=[]
            for j in range(13):
                x,y=sea_halfarc(31.971,27.22,j/12)
                path.append((x*side,y+23.911,orientation*8.944*j/12))
            m.pipe(path,.517,sides=6)
    sea_arch(m,(0,23.62,0),31.76,27.161,1.356,2.67,stones=14)
    sea_arch(m,(0,23.47,0),31.37,27.116,.61,1.127,stones=14)
    m.drum((0,50.43,0),[(-1,.614),(-.577,1.82),(-.157,1.661),(.72,1.27)],10)


def sea_moving_block(m):
    """A fixed crossbeam supports two pulleys, a loose fall and a tide chain."""
    m.bar((-32.8,14.53,0),(32.8,14.53,0),.913,.834,'keel')
    m.bar((-32.8,17.33,0),(32.8,17.33,0),.734,.993,'spar')
    for i in range(14):
        x=(i-7)*4.581
        m.bar((x,14.53,0),(x+4.581,17.33,0),.321,.43,'rib')
        m.bar((x,17.33,0),(x+4.581,14.53,0),.296,.392,'strake')
        m.bar((x,14.1,0),(x,17.851,0),.448,1.055,'iron')
    for side in (-1,1):
        x=side*17.64
        m.bar((side*32,1,0),(side*18,14.57,0),.682,.727,'spar')
        m.bar((side*32,4,0),(side*21,14.57,0),.533,.676,'rib')
        for s in (-1,1):
            m.ring((x,14.05,s*.619),1.041,1.041,.146,'iron',n=16,sides=5)
            m.ring((x,14.05,s*.611),.74,.74,.116,'verdigris',n=14,sides=5)
        m.bar((x,14.05,-1.03),(x,14.05,1.03),.433,.433,'iron')
        sea_line(m,(x,16.9,0),(side*25.55,32.28,.27),.36,.74,'iron')
        sea_chain(m,(x,13.65,.054),(side*17.59,6.17,-.87),.321,26,sides=3)


def sea_whale(m):
    """Inverted keel with alternating bands of oak and missing starboard planks."""
    dice=Random(338)
    def section(t,v,side):
        taper=1-.81*abs(t)**3
        angle=pi*.5*v
        x=side*(.064+taper*7.9*cos(angle))+.79*sin(t*2.7)+1.751*v
        y=v*.627+8.94*sin(angle)+2.263*abs(t)**2+side*(1-v)*.904
        z=t*23.624+1.14*v*t
        return x,y,z
    for side in (-1,1):
        for j in range(24):
            t=(j-11.5)/11.5
            height=dice.uniform(.016,.229) if j%4 else -.064
            path=[section(t,height+(1-height)*k/9,side) for k in range(10)]
            for a,b in zip(path,path[1:]):
                m.bar(a,b,.367,.473,'rib')
            if j%2:
                m.pipe(path[:2],.326,'iron',sides=6)
        for i in range(11):
            lo=-1+2*i/11
            hi=-1+2*(i+1)/11
            for k in range(14):
                if k<9 and dice.random()<(1-k/12)*(.781 if side>0 else .449):
                    continue
                q=k/14
                rim=[section(t,v,side) for t,v in ((lo,q),(hi,q),(hi,q+.07),(lo,q+.07))]
                wood='hollow' if k>=12 else 'chalk' if k==9 else SEA_BOARDS[(k+i)%6]
                m.skin(rim,wood,[(0,1),(0,0),(1,0),(1,1)],both=True)
                m.bar(rim[0],rim[1],.131,.132,'iron' if k in (3,7,9,13) else wood)
        for q in (.251,.55):
            m.pipe([section((i-8)/8,q,side) for i in range(17)],.278,'keel',sides=6)
    m.pipe([section((i-8)/8,1,1) for i in range(17)],.653,'keel',sides=7)
    for i in (-1,0,1):
        z=i*11.867
        x=1.675+i*.368
        m.bar((x,6.183,z),(x+4.19,-3.228+.81*i,z-.433),.531,.686,'spar')
        m.bar((x-6,1.186,z),(x+5,.834,z),.352,.503,'rib')
        sea_torn(m,(x-5.644,1.061,z),(x-2.693,.984,z),4.624,325+i,breadths=12)


def sea_suspension(m):
    for side in (-1,1):
        for i in (-1,1):
            base=(side*5,7.56,i*12.76)
            top=(side*13.9,22.6,i*15.3)
            sea_chain(m,base,top,.891,34,sides=3)
            sea_line(m,top,(side*7.266,.96,i*13.31),.321,1.13,'hawser')
            sea_line(m,top,(-side*4.371,6.5,i*6.37),.243,2.03,'hawser')
            sea_line(m,(side*6.894,1.467,i*12.41),(side*10.83,2.446,i*39),.291,3.24,'iron')
        sea_chain(m,(side*4.773,6.84,0),(side*6.77,27,0),.336,38,sides=3)
        sea_line(m,(side*6.893,1.531,0),(side*31.447,14,-4.36),.309,4.98,'hawser')


def sea_dock(yard):
    for j in range(11):
        z=-3-18*j
        yard.set('nave','lime',(0,22,z),sea_nave)
        if j in (0,2,6,9):
            yard.set('pulley','wreck',(0,26.8 if j in (6,9) else 22,z),sea_moving_block)
    yard.set('upturned','wreck',(0,35,-73),sea_whale,yaw=-.094)
    yard.set('bridles','wreck',(0,35,-73),sea_suspension,yaw=-.094)
    for x,y,z in ((0,37.91,-28),(0,39.86,-119),(0,40.86,-164)):
        yard.set('shipwrights_crossing','lime',(x,y,z),sea_fly,10.146,12.784)
