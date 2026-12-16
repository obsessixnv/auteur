"""The pilgrim's choice at the Last Vesper.

Goldsmith's work for the last votive bell, the smaller voices and their
mirrored wing vanes. The returning nightingale is the one from the road.
"""
from math import cos, pi, sin, tau

import overture
from pilgrim_mesh import Piece


def bell_band():
    """A fitted ornament in millimetres. Origin at the existing bearing."""
    m=Piece()
    for y,r,tone,d in [(-1103,443,"gold",8),(-1088,475,"copper",6),(-1063,497,"silver",5),
                       (-927,412,"brass",7),(-900,388,"gold",5),(-760,326,"copper",6),
                       (-473,274,"brass",5),(-390,269,"silver",4)]:
        m.line([(r*sin(k*tau/64),y,r*cos(k*tau/64))for k in range(64)],d,tone,6,True)
    for k in range(24):
        theta=(k+.5)*tau/24
        def fillet(x,y,r):
            return r*sin(theta)+x*cos(theta),y,r*cos(theta)-x*sin(theta)
        m.line([fillet(x,y,r)for x,y,r in [(-56,-1042,487),(0,-968,414),(56,-1042,487)]],
               [4,7,4],"copper",6)
        m.bead(fillet(0,-1012,471),9,"opal" if k%2 else "iris",7,4)
        if k%2:
            continue
        m.line([fillet(x,y,r)for x,y,r in [
            (-46,-466,275),(-58,-597,284),(-49,-659,305),(0,-732,329),
            (49,-659,305),(58,-597,284),(46,-466,275)]],5,"gold",6)
        m.line([fillet(0,-653,306),fillet(0,-450,279)],[10,4],"bronze",7)
        m.bead(fillet(0,-689,315),14,"gem",8,5)
    m.save("coda_band","Fitted silver and copper fretwork on the last bell")


def echo_chest():
    """A smaller, brighter automaton to read against the distant spires."""
    m=Piece()
    m.loft([(-41,12,25,0,-13),(-21,37,56),(-6,41,71),(15,39,76),
            (31,26,48,0,-17),(39,12,24,0,-27)],"opal",12)
    m.bead((0,35,-51),(27,29,32),"gold",10,6)
    m.line([(0,33,-75),(0,31,-106)],[8,1],"glint",6)
    m.bead((0,-5,-59),(24,24,24),"glint",10,5)
    for s in (-1,1):
        m.bead((s*25,39,-58),5,"pitch",6,4)
        for i in range(4):
            overture.feather(m,(i*s*3,0,38),(i*s*15,-14,143+i*8),(s*5,9,0),11,
                             "iris" if i%2 else "silver")
    m.save("coda_voice","One of the many voices in the bell")


def echo_wing(s):
    m=Piece()
    m.line([(0,0,0),(81*s,9,7),(152*s,16,-14),(213*s,6,-13)],
           [14,12,7,2],"brass",6)
    for i in range(11):
        a=(s*(5+14*i),3-1.6*i,-1.5*i)
        b=(s*(30+24*i),-7-2*i,103-i*i*1.07)
        overture.feather(m,a,b,(s*14,22,-11),13,"opal" if i%3 else "silver","iris")
    m.save("coda_wing_"+("l" if s<0 else "r"),"Articulated wing of a gold voice")


def mote_column():
    m=Piece()
    for i in range(72):
        t=i/72
        r=226+203*t+71*cos(i*27.737)
        theta=2.7*pi*t+.138*cos(i*3.721)
        p=(r*cos(theta),93+1567*t+27*sin(i*8.46),r*sin(theta))
        m.bead(p,(1.6+1.3*sin(i),4,2.1),"glint" if i%4 else "gold",5,3)
    m.save("coda_motes","Ascending filigree of sparks above the bronze")


def build(site):
    if site.index!=5:
        return
    overture.nightingale(site)
    bell_band()
    echo_chest()
    for sign in (-1,1):
        echo_wing(sign)
    mote_column()
    site.lines.extend(["14086.mount 6000","14086.model models/pil_coda_band.gltf",
                       "14086.emission 4.6 2.63 1.33 mask","value.coda_glow 0"])
    dark=(0,-96,0)
    for j,light in enumerate([(1,.519,.219,29100,6.5),(.27,.655,1,13250,6.1),
                              (1,.183,.09,16840,4.87),(1,.663,.247,146800,21.5)]):
        site.emit(None,dark,key=14082+j,size=(.002,)*3,light=light)
    for j in range(5):
        site.emit("pil_coda_motes",dark,key=14087+j,glow=(8.26,5.23,1.99))
    # Three links per bird. There is only one foreground nightingale.
    for j in range(16):
        colour=[(6.6,3.8,1.83),(7.2,4.03,1.36),(4.1,5.23,6.1)][j%3]
        for k,name in enumerate(("voice","wing_l","wing_r")):
            site.emit("pil_coda_"+name,dark,key=14100+3*j+k,glow=colour)
