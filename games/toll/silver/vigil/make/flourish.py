"""A streaming sash, a reliquary, and trails linked to the blade poses."""
from atelier import *
from actors import star,studs

def accessories():
    m=Mesh()
    # The tapering scarf is made from two strips with different hems.
    for i in [0,1]:
        rows=[]
        for j in range(13):
            t=1-j/12
            x=-.041-t*(.361+i*.24)+.05*sin(t*9.3+i)
            y=-t*(.711-i*.119)
            z=t*(.402+i*.124)+.059*sin(10*t)
            w=max(.011,(.083-.021*i)*(.72+.41*sin(4*t)))
            b=.009
            rows.append([(x+w,y,z),(x+w*.573,y,z+.016),(x-w,y,z+.019),
                         (x-w,y,z-b),(x+w*.483,y,z-b-.011),(x+w,y,z-b)])
        m.loft(rows,['gold','velvet','bronze']+['red']*9)
    m.oval((0,0,0),(.097,.058,.068),'velvet',10,5)
    m.hoop((-.032,-.027,.049),.048,.008,'gold',12,5,rx(PI*.5))
    m.write('sash')
    m=Mesh()
    m.lathe((0,0,0),[(-.24,.006),(-.203,.048),(-.191,.046),(-.171,.04),(-.111,.044),(-.096,.059),(-.064,.043),(-.03,.024)],
            ['gold','bronze','gold','fire','gold','bronze','gold'],8)
    for i in range(6):
        with m.at(r=ry(ring(i,6))):
            m.rod((0,-.183,.044),(0,-.086,.053),.005,'bronze',4)
    m.hoop((0,-.024,0),.039,.007,'gold',10,4,rx(PI*.5))
    m.write('case')
    # Arcs of light engraved over the bell keeper's cuirass.
    m=Mesh()
    m.hoop((0,0,0),.473,.012,'fire',44,5,rx(PI*.5))
    m.hoop((0,0,0),.526,.007,'pearl',42,4,rx(PI*.5))
    for j in range(9):
        with m.at(r=rz(ring(j,9))):
            m.rod((0,.41,0),(0,.57,0),.023,'fire',5,.003)
            m.rod((0,.373,0),(.126,.281,0),.006,'fire',5)
            m.rod((0,.373,0),(-.126,.281,0),.006,'fire',5)
    m.write('guard')
    m=Mesh()
    # The centre of a one metre span. Cross-sections are narrow and tapered.
    m.lathe((0,0,0),[(0,.068),(.56,.064),(1,.047)],'ice',4,rot=rx(-PI*.5))
    m.write('strip')
    m=Mesh()
    m.lathe((0,0,0),[(0,.017),(.75,.018),(1,.014)],'pearl',4,rot=rx(-PI*.5))
    m.write('filament')
    m=Mesh()
    # Small studs and a thread of cold fire down a newly charged blade.
    for j in range(9):
        with m.at(r=ry(ring(j,9))):
            m.rod((0,.12,.064),(0,.351,.026),.019,'ice',5,.003)
    m.rod((0,.169,0),(0,1.602,0),.043,'ice',5,.009)
    m.ps=[vprod(rx(-PI*.5),p) for p in m.ps]
    m.ns=[vprod(rx(-PI*.5),n) for n in m.ns]
    m.write('spark')
    m=Mesh()
    m.oval((0,0,-2.253),(.5,.501,.381),'fire',16,7)
    for i in range(7):
        a=ring(i,7)
        m.rod((.44*cos(a),.44*sin(a),-2.394),(.21*cos(a+.23),.21*sin(a+.23),-1.583),.043,'fire',6,.003)
    m.write('hothead')

def place(s):
    s.body(390,(0,-50,0),'sash')
    s.body(391,(0,-50,0),'case',emission='3 4 2 mask')
    s.body(392,(0,-50,0),'guard',emission='2 2 3 mask',additive='on',fade='guard')
    s.mount(393,113,'spark',emission='3 5 6 mask',additive='on',fade='cold')
    s.mount(394,213,'hothead',emission='4 1 .5 mask',additive='on',fade='heat')
    # A history of seven real poses, with the innermost and outermost blade
    # traces offset differently. Emit no trail for motion during a cut.
    for j in range(2):
        for i in range(7):
            id=500+j*10+i
            s.body(id,(0,-50,0),shape='ball .002')
            parent=(113+j*100) if i==0 else id-1
            color=('1.1 3.9 6.2' if j==0 else '6.5 2.3 .41')
            for k,t in enumerate([1.,.722]):
                offset=(0,0,-t*(1.576 if j==0 else 2.431))
                s.mount(2200+j*20+i*2+k,parent,'filament' if k else 'strip',offset,
                        span=(id,*offset),emission=color,additive='on',fade='tail'+str(j*7+i))
            s.val('tail'+str(j*7+i))
