"""The second movement's crown. A circle of clock hands bound with brass."""
from atelier import *
from actors import star
def make():
    m=Mesh()
    for r,thick,c in [(.886,.012,'gold'),(.933,.018,'bronze'),(.949,.007,'fire')]:
        m.hoop((0,0,0),r,thick,c,72,5,rx(PI*.5))
    for j in range(48):
        with m.at(r=rz(ring(j,48))):
            m.rod((0,.909,0),(0,.998+(j%4==0)*.119,0),.012,'gold',5,.005)
    m.write('crown')
    m=Mesh()
    # Double-edged sword with the point outwards.
    m.profile((0,0,0),[(0,-.17),(.093,0),(.073,.131),(0,.588),(-.073,.131),(-.093,0)],.029,'bronze')
    for j in (-1,1):
        m.rod((j*.098,.029,0),(0,.631,0),.022,'gold',5,.0029)
        m.rod((0,-.121,0),(j*.098,.031,0),.017,'gold',5,.017)
        m.rod((0,-.057,j*.021),(0,.531,j*.021),.016,'fire',5,.0039)
    m.oval((0,0,0),.05,'fire',6,4)
    m.hoop((0,0,0),.086,.014,'gold',12,5,rx(PI*.5))
    m.write('feather')
    m=Mesh()
    for r in [.584,.672]:
        m.hoop((0,0,0),r,.019,'pearl',42,5,rx(pi*.5))
    for i in range(8):
        with m.at(r=rz(ring(i,8))):
            star(m,(0,.636,0),.193 if i%2==0 else .114,.032,.027,'fire')
    m.write('sunburst')

def place(s):
    s.body(680,(0,-50,0),'crown',emission='3 1 .3 mask')
    for i in range(12):
        s.body(681+i,(0,-50,0),'feather',emission='5 1 .21 mask')
    s.body(693,(0,-50,0),'sunburst',emission='4 3 1 mask',additive='on',fade='flare')
    s.body(694,(0,-50,0),shape='ball .008',light='1 .19 .042 22020 3.753')
