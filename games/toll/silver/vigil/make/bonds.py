"""Two resonators of the choir, each anchored to the keeper's voice."""
from atelier import *
from actors import star
def make():
    m=Mesh()
    m.lathe((0,0,0),[(-.21,.612),(.087,.627),(.126,.551),(.173,.477),(.237,.514),(.267,.492),(.353,.224),(.607,.16),(.699,.226)],
            ['iron','gold','bronze','bronze','gold','iron','bronze','gold'],12)
    m.hoop((0,.244,0),.517,.019,'fire',24,5)
    for i in range(8):
        with m.at(r=ry(ring(i,8))):
            m.rod((0,.273,.383),(0,.48,.246),.046,'gold',6,.023)
    m.rod((0,.522,0),(0,1.3,0),.073,'bronze',7)
    m.write('resonator')
    m=Mesh()
    m.rod((0,0,0),(0,0,-1),.012,'fire',6)
    for i in range(26):
        a,b=i/26,(i+1)/26
        for sign in (-1,1):
            m.rod((sign*.054*cos(a*TAU*4),sign*.054*sin(a*TAU*4),-a),
                  (sign*.054*cos(b*TAU*4),sign*.054*sin(b*TAU*4),-b),.009,'fire',4)
    m.write('hymn')
def place(s):
    for i in range(2):
        s.val("chain"+str(i))
        s.body(410+i,(0,-50,0),'resonator',emission='6 4 2 mask')
        s.body(412+i,(0,-50,0),'seal',emission='7 5 2 mask',light='1 .59 .13 8930 3.66')
        s.mount(414+i,412+i,'hymn',span='200 0 .633 -.13',emission='5 4 2 mask',additive='on',show='chain'+str(i))
