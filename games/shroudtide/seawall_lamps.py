"""Sheltered oil lights. The iron housing stays dark around each warm pane."""
from math import cos, sin, tau

from seawall_shapes import SeaJoin


class SeaLamp(SeaJoin):
    def __init__(self,m,scale):
        super().__init__(m.kind,m.cloth)
        self.mount=m
        self.scale=scale

    def point(self,x,y,z):
        return self.mount.point(x*self.scale,y*self.scale,z*self.scale*.555)


def sea_holder(m,scale,stand):
    m=SeaLamp(m,scale)
    if stand:
        m.pipe([(0,-2.082,-.376),(0,-.687,-.376),(0,.244,-.376),(0,.658,-.376)],
               [.142,.113,.067,.053],'iron',sides=7)
        for h in (-1.516,-.423,.397):
            m.drum((0,h,-.376),[(0,.131),(.045,.127),(.072,.093)],7,'verdigris')
        m.bar((0,-1.164,-.371),(0,-1.732,.484),.101,.129,'keel')
        m.bar((0,-1.832,-.467),(0,-1.832,.73),.179,.197,'keel')
        m.bar((0,-1.939,-.489),(0,-1.939,.69),.109,.112,'iron')
    else:
        m.block((0,.332,-.379),(.117,.44,.066),'iron',taper=.9)
    m.pipe([(0,.143,-.386),(0,.394,-.264),(0,.496,-.104),(0,.551,.034)],
           [.027,.023,.02,.018],'iron',sides=5)
    m.bar((0,.543,-.422),(0,.543,.133),.057,.046,'iron')
    m.ring((0,.411,.016),.058,.113,.016,'iron',n=12,sides=5)
    m.ring((0,.314,.016),.036,.051,.011,'brass',n=9,sides=4,tilt=.691)
    m.drum((0,0,0),[(-.232,.119),(-.214,.172),(-.183,.192),(-.141,.186),
           (-.115,.143)],8,'iron')
    m.drum((0,0,0),[(.144,.171),(.168,.226),(.198,.222),(.222,.189),
           (.259,.141),(.341,.048)],8,'iron')
    for i in range(8):
        a=tau*i/8
        x,z=sin(a),cos(a)
        m.bar((.151*x,-.174,.151*z),(.178*x,.177,.178*z),.018,.021,'iron')
        m.pipe([(.219*x,.195,.219*z),(.151*x,.252,.151*z),(.044*x,.347,.044*z)],
               .01,'verdigris',sides=4)
        if i%2==0:
            b=a+.7854
            m.bar((.15*x,-.129,.15*z),(.186*sin(b),.156,.186*cos(b)),.011,.013,'iron')
    for y,r in ((-.152,.181),(.088,.171),(.154,.189)):
        m.drum((0,y,0),[(0,r),(.015,r)],8,'verdigris',lids=False)


def sea_fire(m,scale):
    m=SeaLamp(m,scale)
    m.drum((0,0,0),[(-.171,.131),(-.122,.145),(.124,.164),(.161,.158)],8,'chalk')


def sea_oil(yard,p,*,scale=1,stand=False,yaw=0,power=0,range_m=5.8):
    # Every fixture has glowing panes. Reserve illumination of the surrounding
    # stone for the three occupied pools of light in each district.
    source=(1,.576,.286,power,range_m) if power else None
    n=str(int(scale*100))
    yard.set(('stave_lamp_' if stand else 'wall_lamp_')+n,'wreck',p,sea_holder,scale,stand,yaw=yaw)
    yard.set('lamp_panes_'+n,'wreck',p,sea_fire,scale,yaw=yaw,
             glow=(18.4,6.17,1.428),light=source)


def sea_portlights(yard,x=0,z=0,*,approach=False):
    sea_oil(yard,(x-3.01,6.048,z-8.494),power=7380)
    sea_oil(yard,(x+3.071,5.732,z-17.351),stand=True,yaw=-1.569,power=6280 if approach else 0)
    sea_oil(yard,(x-3.067,7.434,z-36.339),stand=True,yaw=1.569,power=6040 if approach else 0)


def sea_lamps(yard,layout):
    level=layout['level']
    if level=='wreck':
        sea_portlights(yard)
        sea_oil(yard,(-6.147,8.461,-55.176),scale=1.24,power=12840)
        sea_oil(yard,(11.257,7.458,-60.721),stand=True,yaw=-1.57)
        sea_oil(yard,(-4.812,9.54,-87.176),scale=1.24)
        sea_oil(yard,(5.011,9.54,-87.176),scale=1.24)
        sea_oil(yard,(-8.192,14.61,-121.972),scale=1.24,power=11920)
        sea_oil(yard,(8.192,14.61,-121.972),scale=1.24)
        sea_oil(yard,(38.136,12.827,-132.176))
        for x in (-5.431,5.431):
            sea_oil(yard,(x,15.955,-177.176),scale=1.24)
    if level=='close':
        for x,y,z in ((-12,16.913,-32.283),(12,16.913,-32.283),(-36,21.557,-64.176),
                      (-35,20.846,-89.747),(11,21.128,-77.029),(20,20.59,-93.176),
                      (2,25.101,-133.941),(22,25.101,-133.941)):
            sea_oil(yard,(x,y,z),scale=1.24,power=15600 if x in (-36,22) else 0,range_m=7.21)
        for p,a in (((-28.753,19.707,-78.53),-1.57),((-15.277,19.769,-94.711),1.57),
                    ((30.709,19.721,-72.671),1.571),((17.242,22.504,-118.311),-1.57)):
            sea_oil(yard,p,stand=True,yaw=a)
        # Paired lamps identify the crossbeam over the west stair.
        sea_oil(yard,(-21.142,17.521,-43.502),scale=1.24,power=28000,range_m=9.36)
        sea_oil(yard,(-32.846,17.38,-43.558),scale=1.24)
    if level=='dock':
        for p in ((-11,26.86,-26.769),(11,26.86,-26.769),
                  (-24.13,29.925,-74.178),(22.014,25.395,-80.179),
                  (-11,25.561,-117.764),(11,25.561,-117.764),
                  (-10,29.863,-162.771),(10,29.863,-162.771)):
            sea_oil(yard,p,scale=1.24,power=19100 if p[0]==10 else 0,range_m=8.135)
        for p,a in (((5.26,23.706,-50.11),-1.571),((-5.29,23.706,-78.311),1.571),
                    ((5.29,23.706,-97.743),-1.571),((14.734,23.705,-57.371),1.571)):
            sea_oil(yard,p,stand=True,yaw=a)

        sea_oil(yard,(0,27.761,-28.14),scale=1.46,power=61000,range_m=12.4)
        sea_oil(yard,(-30.461,25.914,-121.62),scale=1.24,yaw=1.571,power=43700,range_m=12.6)
