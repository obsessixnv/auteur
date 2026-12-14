"""Rails, sleepers, cable sheaves and the riveted viaduct."""
from math import hypot, pi
from workshop import Bench, turn_x, turn_z
from car import PITCH, GRADE, GAUGE

SPAN = 4.888
COUNT = 9


def track(line):
    length=2*SPAN*COUNT
    for side in (-1,1):
        for depth,h,width,finish in [(.033,.066,.094,"rail"),
                                     (.107,.09,.047,"steel"),
                                     (.166,.032,.141,"steel")]:
            line.plank((0,-depth,GAUGE*side),(length,h,width),finish,bevel=.012)
        for y in (-.476,-1.69):
            line.plank((0,y,1.05*side),(length,.209,.242),"steel")
            line.plank((0,y+.031,1.169*side),(length,.040,.029),"rail","6E969C")
            line.plank((0,y-.103,1.05*side),(length,.047,.294),"steel","DE9955")

    line.wire((-length*.5,.014,0),(length*.5,.014,0),.029,"rail","907358")
    for j in range(-10*COUNT,10*COUNT):
        x=(j+.5)*SPAN/10
        tint=["EAD7D0","D7CDC6","E4CEB8","D6B7A5"][j%4]
        line.plank((x,-.282,0),(.245,.201,2.573),"spruce",tint)
        if j%5==1:
            line.pin((x,-.098,0),.086,.375,"steel")
    # Maintenance boards behind the car, with a continuous safety cable.
    for i in range(3):
        line.plank((0,-.191,-1.402-.214*i),(length,.134,.206),"spruce")
    for y in (.415,.897):
        line.wire((-length*.5,y,-1.861),(length*.5,y,-1.861),.021,"rail")
    for j in range(-COUNT*2,COUNT*2):
        x=SPAN*.5*j
        line.plank((x,-.467,-.235),(.142,.179,3.456),"steel")
        line.plank((x,.235,-1.86),(.052,1.362,.055),"steel")


def viaduct(line):
    for j in range(-COUNT,COUNT):
        x=SPAN*j
        c=line.child((x,-1.092,0))
        c.plank((0,-.619,0),(.313,.178,2.762),"rail","728281")
        for z in (-1.048,1.048):
            c.plank((0,0,z),(.188,1.153,.209),"steel","ECE8D6")
            for n in range(4):
                a=SPAN*n/4
                b=SPAN*(n+1)/4
                d=.569*(1 if n%2==0 else -1)
                c.post((a,-d,z),(b,d,z),.126,.113,"rail","5B8785",.009)
                # Front plates cover the meeting ends of the webs.
                if z>0:
                    c.plank((a,-d,1.178),(.315,.308,.038),"steel","B9D2CB",bevel=.022)
                    c.pin((a-.084,-d,1.204),.03,.024,"rail","E59C5F")
                    c.pin((a+.084,-d,1.204),.03,.024,"rail","E59C5F")
        if j%2==0:
            pier=c.child((0,-.781,0),turn_z(-PITCH))
            pier.plank((0,.053,0),(.328,.213,2.477),"steel",bevel=.019)
            pier.plank((0,-.229,0),(1.498,.435,3.006),"granite",bevel=.058)
            pier.plank((0,-7.411,0),(1.221,14.116,2.755),"granite","D4D3D0",bevel=.075)
            pier.plank((0,-.546,0),(1.395,.247,2.893),"granite","BCA48C",bevel=.031)
            pier.plank((0,-4.47,0),(1.398,.294,2.892),"granite","BCA48C",bevel=.034)
            pier.plank((0,-14.455,0),(1.649,19.744,3.132),"granite","BBB6AB",bevel=.07)


def posts(line):
    # A pair of telephone wires runs on ceramic stand-offs beside the track.
    for j in range(-3,4):
        tower=line.child((j*SPAN*3+6.78,-.185,-1.695),turn_z(-PITCH))
        tower.plank((0,2.635,0),(.141,5.675,.152),"spruce")
        tower.plank((0,4.846,0),(.249,.105,1.016),"spruce")
        tower.plank((0,1.637,0),(.193,.387,.179),"cherry")
        tower.plank((0,1.637,0),(.203,.151,.183),"ivory")
        for z in (-.39,.39):
            tower.pin((0,5.053,z),.088,.353,"ivory",q=turn_x(pi/2))
            tower.pin((0,5.120,z),.107,.063,"steel",q=turn_x(pi/2))
            tower.post((0,4.876,z),(0,4.448,0),.054,.067,"steel")
            if j<3:
                dx=SPAN*3/hypot(1,GRADE)
                knots=[(u*dx,5.120+GRADE*u*dx-.301*4*u*(1-u),z) for u in (0,.25,.5,.75,1)]
                for a,b in zip(knots,knots[1:]):
                    tower.wire(a,b,.015,"steel")


def bridge():
    line=Bench((0,0,0),turn_z(PITCH))
    track(line)
    viaduct(line)
    posts(line)
