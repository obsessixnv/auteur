"""An embroidered pair of scarf ends held by a split sun brooch."""
from math import cos, sin, tau

from keep_mesh import Mason


def tail(m,side):
    """The forked cut is part of the hem. The folds run the length of the satin."""
    def sample(t,u):
        ripple=5.8*t-.76*side
        a=.49*sin(ripple)+.29*t*side
        width=.064+.023*sin(3.1*t)+.019*t
        pleat=.022*cos(4.43*u+side*.37)+.007*cos(11*u-2.2*t)
        x=side*(.028+.124*t+.042*sin(ripple))+.053*t*t
        y=.115-t*(.49+.048*side)+t**7*(.084*(1-abs(u))+.009*cos(16*u))
        z=.036*sin(2*ripple+.7)+.031*side-.023*t
        return x+width*u*cos(a)+pleat*sin(a),y,z+width*u*sin(a)-pleat*cos(a)

    hem=(-1.,-.91,-.86,-.72,-.67,-.5,-.33,-.16,0,.16,.33,.5,.67,.72,.86,.91,1.)
    for j in range(22):
        lo,hi=j/22,(j+1)/22
        for a,b in zip(hem,hem[1:]):
            edge=abs((a+b)*.5)
            finish='gold' if .86<edge<.91 or (.67<edge<.72 and j%4!=3) else 'red'
            if j in (18,20) and edge<.72:
                finish='gold' if j==18 else 'ivory'
            corners=[(lo,a),(hi,a),(hi,b),(lo,b)]
            points=[sample(t,u) for t,u in corners]
            uv=[((u+1)*.5,t) for t,u in corners]
            m.face(points,finish,uvs=uv)
            m.face(points[::-1],finish,uvs=uv[::-1])
    for j,u in enumerate(hem[::2]):
        x,y,z=sample(1,u)
        m.pipe((x,y+.003,z),(x+.008*sin(j*3),y-.043-.013*cos(j*2.7),z+.009),
               .0028,'gold',5,tip=.0014)


def scarf():
    m=Mason()
    for side in (-1,1):
        tail(m,side)
    # Pin both folds through an openwork sun, with a matching back visible
    # as it turns in the wind.
    m.lathe(0,0,[(.039,.042,'lead'),(.077,.086,'gold'),(.15,.077,'red'),
                 (.172,.064,'gold'),(.181,.032,'gold')],16)
    for side in (0,1):
        with m.at(0,.106,0,side*tau/2):
            m.ring(0,0,[(.081,.061,'iron'),(.081,.081,'gold'),(.096,.093,'gold'),
                        (.111,.084,'lead'),(.115,.065,'gold'),(.081,.061,'gold')],32)
            m.disk(0,0,.091,.052,'ember',20)
            for i in range(12):
                a=tau*i/12
                c,s=cos(a),sin(a)
                r=.177 if i%3==0 else .132
                m.pipe((.047*c,.047*s,.084),(.094*c,.094*s,.089),
                       .009,'gold',6,tip=.004)
                m.pipe((.1*c,.1*s,.08),(r*c,r*s,.078),.012,'gold',6,tip=.001)
            for j in (-1,1):
                m.pipe((0,.042,.093),(j*.038,0,.093),.009,'gold',6)
                m.pipe((j*.038,0,.093),(0,-.041,.093),.009,'gold',6)
    return m
