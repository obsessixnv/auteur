"""The broken anchor forge on the western wall of the Inverted Dock."""
from math import cos, sin, tau
from random import Random

from seawall_quays import SEA_BOARDS
from seawall_ships import sea_chain, sea_line


def sea_fluke(m,x,y,h):
    """A wrought grapnel with loose palms, shackle and a split stock."""
    eye=(x,y+h,1.204)
    m.ring(eye,.307,.397,.088,'iron',n=16,sides=5,tilt=.241)
    m.pipe([(x,y,1.161),(x-.113,y+.26,1.19),
            (x+.076,y+h-.474,1.218),(x,y+h-.229,1.19)],
           [.208,.172,.129,.124],'iron',sides=6)
    m.bar((x-1.11,y+h-.661,1.214),(x+.972,y+h-.476,1.122),.167,.229,'rib')
    for s in (-1,1):
        m.pipe([(x,y,1.161),(x+s*.611,y+.248,1.149),
                (x+s*1.07,y+.891,1.192),(x+s*1.109,y+1.236,1.201)],
               [.202,.163,.136,.047],'iron',sides=6)
        m.block((x+s*.973,y+1.025,1.202),(.478,.594,.206),'verdigris',
                taper=.044,shift=(-s*.078,.034))
        for t in (0,.618):
            m.block((x+s*(.197+t),y+h-.553+.082*s*t,1.188),(.119,.251,.277),'iron')


def sea_forge(m):
    """A narrow smithy set between the ribs of the west wall."""
    dice=Random(74231)
    # The long roof has a collapsed end, and the old planking stops there.
    for side in (-1,1):
        m.bar((0,5.21,1.37),(side*11.486,4.729,1.311),.276,.413,'spar')
        m.bar((0,3.966,.899),(side*10.784,3.847,.833),.178,.312,'keel')
    for i in range(-19,20):
        x=.55*i
        h=5.28-abs(x)*.06+dice.uniform(-.041,.039)
        reach=dice.uniform(1.264,1.705)
        if i>=13 and i%3!=0:
            reach*=dice.uniform(.22,.931)
        m.bar((x,6.12-.06*abs(x),-.163),(x+.042,h,reach),
              .534,.125,dice.choice(SEA_BOARDS),lids=True)
    for i in range(-4,5):
        x=2.549*i
        h=5.969-.041*abs(x)+dice.uniform(-.241,.269)
        a=(x+dice.uniform(-.084,.078),-9.75,.841)
        b=(x,h,1.147)
        m.bar(a,b,.367,.343,'rib')
        m.bar((x,3.417,.941),(x,4.91,1.581),.211,.219,'stave')
        for q in (1.143,3.291,4.331):
            m.block((x,q,1.126),(.411,.133,.651),'iron')
        if i:
            end=(x-(1.822 if i>0 else -1.862),4.841,1.201)
            m.bar((x,3.127,1.013),end,.241,.287,'strake')
        if i in (-4,-3,3,4):
            for j in range(5):
                m.block((x-.966+j*.436,1.584,.416),(.397,4.271,.173),
                        SEA_BOARDS[(i+j)%6],taper=.864,shift=(.057,.042))
    for sign in (-1,1):
        x=4.775*sign
        m.bar((x-2.139,.847,1.081),(x+2.202,.847,.947),.227,.768,'spar')
        for u in (-1.771,.431,1.829):
            m.bar((x+u,-7.171,.773),(x+u,.854,1.251),.324,.211,'rib')
        for i in range(5):
            u=x+i*.343-1.348
            h=dice.uniform(2.16,4.18)
            m.bar((u,1,1.312),(u+.276,h,1.112),.094,.101,'hawser')
            m.block((u+.273,h-.212,1.101),(.278,.471,.173),'iron',taper=.21)
        sea_line(m,(x-1.915,4.714,1.349),(x+1.711,4.336,1.222),.079,.407)
    for i,x in enumerate((-8.672,-1.469,3.878)):
        h=(2.341,3.113,2.526)[i]
        sea_fluke(m,x,.438,h)
        sea_chain(m,(x,4.831,1.192),(x,h+.718,1.183),.101,8+i*2,sides=3)
    # A copper crown hoist still bears a fresh hawser above the broken stock.
    m.ring((7.73,2.662,1.097),1.457,1.491,.197,'rib',n=24,sides=5)
    m.ring((7.73,2.662,1.202),1.094,1.096,.091,'verdigris',n=18,sides=5)
    for i in range(9):
        a=tau*i/9
        m.bar((7.73,2.662,1.192),(7.73+1.581*sin(a),2.662+1.588*cos(a),1.097),
              .139,.156,'keel')
    m.bar((1.37,2.713,1.003),(1.37,4.941,1.091),.311,.313,'rib')
    m.bar((1.37,4.323,1.102),(1.37,4.34,1.631),.174,.116,'iron')
    for x in (-6.366,-3.824,1.372,6.319):
        for i in range(6):
            u=x-1.008+i*.396
            m.bar((u,1.422,.617),(u,3.953,.594),.077,.116,'iron')
        for v in (1.388,2.361,3.911):
            m.bar((x-1.076,v,.654),(x+1.083,v,.669),.061,.132,'iron')


def sea_embers(m):
    """Warm panes behind the iron grille, with two missing shutters."""
    for x in (-6.366,-3.824,1.372,6.319):
        for i in range(5):
            if (i==2 and x>0) or (i==0 and x<0):
                continue
            u=x-.813+i*.397
            m.block((u,2.641,.521),(.358,2.477,.045),'hawser')
