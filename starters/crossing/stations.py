"""Station pair for the Sonnenpass night car. Each origin is on the cable's X station."""
from math import atan2, cos, hypot, pi, sin
from pathlib import Path

from cabin import Cabin, save


def beam(p,coat,a,b,z,height,depth):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    p.box(coat,(x+.5*dx,y+.5*dy,z),(hypot(dx,dy),height,depth),0,(0,0,atan2(dy,dx)))


def deck(p,side):
    accent="red" if side<0 else "teal"
    p.box("rail",(0,-2.323,0),(11,.438,2.44),.06)
    p.box("frost",(0,-2.114,0),(11.04,.128,2.51),.038)
    p.box(accent,(0,-2.325,1.219),(10.927,.198,.096),.033)
    p.box("brass",(0,-2.408,1.262),(10.90,.036,.034))
    for i in range(-5,6):
        p.box("black",(i,-2.322,1.252),(.166,.365,.071),.023)
        p.disc("brass",(i,-2.322,1.284),.051,.045,"z",8)
    for s in (-1,1):
        x=s*3.34
        p.box("black",(x,-4.41,.03),(.589,3.98,1.69),.082)
        p.box("rail",(x,-4.445,.824),(.384,4.01,.22),.05)
        p.box("brass",(x,-4.54,.922),(.047,3.99,.052))
        for y in (-2.62,-3.96,-5.24):
            p.box("rail",(x,y,0),(.794,.238,1.939),.048)
            p.box(accent,(x,y,.971),(.689,.089,.054))
        for end in (1.066,5.25):
            beam(p,"rail",(x,-3.993),(s*end,-2.436),.677,.185,.268)
            beam(p,"teal",(x,-3.993),(s*end,-2.466),.802,.086,.093)
        beam(p,"black",(x,-2.483),(-x,-5.352),-.693,.22,.21)
    # Back rail. Leave the boarding edge open on the passenger side.
    for i in range(-3,6):
        x=-side*i
        p.box("rail",(x,-1.508,-.35),(.088,1.201,.095))
        p.ball("brass",(x,-.921,-.35),(.08,.08,.08),8)
    for y,h,coat in [(-1.04,.08,"rail"),(-1,.048,"frost"),(-1.58,.055,"rail")]:
        p.box(coat,(-side,y,-.35),(8.143,h,.103))


def windows(p,x,y,width,height,z,panes=2):
    # Recessed gold sash, warm interior and a snow lip below.
    p.box("black",(x,y,z),(width+.189,height+.17,.171),.033)
    p.box("brass",(x,y,z+.087),(width+.068,height+.083,.059))
    p.box("lamp",(x,y,z+.119),(width,height,.049))
    for j in range(1,panes):
        p.box("oxblood",(x+width*(j/panes-.5),y,z+.147),(.051,height+.145,.054))
    for j in range(panes):
        px=x+width*((j+.5)/panes-.5)
        p.box("gold",(px,y+height*.421,z+.141),(width/panes-.037,.115,.019))
    p.box("oxblood",(x,y+height*.09,z+.151),(width+.101,.045,.045))
    p.box("frost",(x,y-height*.5-.088,z+.094),(width+.285,.131,.269),.037)


def chalet(p,x,wall,eaves,peak):
    p.prism(wall,[(x-1.189,-2.087),(x+1.189,-2.087),(x+1.189,eaves),
                  (x,peak),(x-1.189,eaves)],-.904,.565)
    for s in (-1,1):
        p.box("rail",(x+1.124*s,-.791,.565),(.156,2.651,.137),.026)
        p.box("ivory",(x+1.127*s,-.778,.632),(.047,2.644,.034))
    p.box("rail",(x,-1.887,.569),(2.369,.34,.19),.04)
    p.box("brass",(x,-1.758,.664),(2.347,.041,.045))
    for s in (-1,1):
        # Laminated fascia follows the gable pitch, including the overhang.
        slope=(peak-eaves)/1.189
        for coat,offset,h,d in (("rail",-.051,.188,2.09),("brass",-.011,.056,2.16),
                                 ("frost",.086,.16,2.156)):
            start=(x-.025*s,peak+offset+.025*slope)
            end=(x+1.308*s,peak+offset-1.308*slope)
            beam(p,coat,start,end,-.091,h,d)


def clockhouse(p):
    x=-4.129
    chalet(p,x,"teal",.719,1.998)
    p.box("rail",(x-.786,1.342,-.561),(.347,1.446,.405),.026)
    p.box("oxblood",(x-.786,2.072,-.561),(.454,.157,.494))
    p.box("frost",(x-.786,2.17,-.561),(.47,.088,.525),.03)
    for i in (-4,-3,3,4):
        p.box("rail",(x+.198*i,.579,.574),(.049,1.045,.066))
    p.box("ivory",(x,.123,.588),(2.275,.153,.211))
    p.box("rail",(x,.061,.679),(2.391,.079,.153))
    # A lit ticket window and red side door.
    windows(p,x-.39,-.751,1.018,1.014,.576,3)
    p.box("oxblood",(x-.39,-1.368,.695),(1.386,.145,.517),.04)
    p.box("red",(x+.66,-.981,.601),(.723,2.163,.095),.037)
    windows(p,x+.66,-.666,.437,.815,.651,1)
    p.disc("brass",(x+.454,-1.426,.681),.061,.132,"z",12)
    # The depot clock reads ten past ten. Both hands stand clear of the dial.
    y=.945
    for coat,r,z in (("rail",.632,.581),("brass",.575,.647),("ivory",.495,.691)):
        p.disc(coat,(x,y,z),r,.096,"z",32)
    for i in range(12):
        t=i*pi/6
        p.box("rail",(x+.421*sin(t),y+.421*cos(t),.745),
              (.04,.141 if i%3==0 else .085,.028),0,(0,0,-t))
    for dx,dy in [(-.226,.143),(.297,.182)]:
        beam(p,"oxblood",(x,y),(x+dx,y+dy),.751,.062,.047)
    p.disc("brass",(x,y,.772),.073,.099,"z",14)


def bellhouse(p):
    x=4.13
    chalet(p,x,"oxblood",.422,.708)
    p.box("red",(x,-.828,.568),(2.079,2.322,.077))
    p.box("ivory",(x,.221,.606),(2.384,.22,.215),.035)
    windows(p,x,-.679,1.732,1.109,.598,4)
    for s in (-1,1):
        p.box("red",(x+s*.802,.224,.71),(.337,.044,.035))
    p.disc("brass",(x,.235,.71),.211,.069,"z",16)
    p.disc("rail",(x,.235,.75),.18,.047,"z",16)
    p.prism("ivory",[(x-.13,.164),(x-.042,.328),(x+.014,.239),
                     (x+.061,.28),(x+.135,.164)],.753,.792)
    for i in range(-3,4):
        beam(p,"brass",(x+i*.256-.072,-1.578),(x+i*.256,-1.46),.619,.041,.063)
        beam(p,"brass",(x+i*.256,-1.46),(x+i*.256+.072,-1.578),.619,.041,.063)
    for s in (-1,1):
        p.box("teal",(x+s*.431,1.121,.158),(.136,1.079,.778),.021)
        p.box("ivory",(x+s*.43,1.131,.552),(.055,1.04,.051))
    p.box("rail",(x,1.46,.107),(1.27,.125,1.104),.04)
    p.box("brass",(x,1.519,.107),(1.247,.073,1.091),.031)
    p.lathe("teal",(x,1.525,.107),[(0,.795),(.17,.439),(.494,.098)],n=8)
    p.lathe("frost",(x,1.525,.107),[(.039,.769),(.191,.462),(.569,.094)],n=8)
    p.ball("brass",(x,2.131,.107),(.113,.143,.113),10)
    p.lathe("brass",(x,1.181,.419),[(-.186,.321),(-.114,.316),(-.051,.237),
                  (.133,.18),(.181,.12),(.25,.068)],n=16)
    p.ball("rail",(x,.978,.419),(.084,.093,.083),10)


def waiting(p):
    # Paired seats in the night car's colours.
    x=3.63
    for s in (-1,1):
        p.box("rail",(x+s*.651,-1.789,.456),(.125,.592,.405),.044)
        p.box("rail",(x+s*.651,-1.371,.225),(.105,.631,.114),.036)
    p.box("red",(x,-1.581,.49),(1.81,.142,.64),.034)
    for y in (-1.323,-1.134):
        p.box("red",(x,y,.261),(1.83,.146,.114),.035)
    p.box("frost",(x,-1.057,.267),(1.815,.068,.134),.025)
    # A strapped leather trunk by the bench.
    p.box("copper",(4.93,-1.753,.669),(.528,.657,.413),.069)
    for x in (4.791,5.069):
        p.box("brass",(x,-1.753,.669),(.049,.665,.427))
    p.box("rail",(4.93,-1.422,.669),(.24,.112,.128),.025)


def copse(p):
    for x,height,z in [(-4.609,3.09,-.797),(-3.597,2.13,-.682)]:
        p.box("black",(x,-1.715,z),(.161,.786,.17))
        for i in range(4):
            r=height*(.256-.038*i)
            y=-2.05+(.139+.189*i)*height
            p.lathe("rail",(x,y,z),[(0,r),(.34*height,.034)],n=9)
            p.lathe("frost",(x,y,z),[(.046*height,.93*r),(.35*height,.042)],n=9)
    for x,y,width,height,coat in [(-3.975,-1.771,.996,.637,"teal"),
                                  (-3.786,-1.296,.517,.382,"red")]:
        p.box(coat,(x,y,.626),(width,height,.56),.052)
        for s in (-1,1):
            p.box("brass",(x+width*.29*s,y,.626),(.057,height+.037,.58))
        p.box("ivory",(x,y,.899),(width*.254,height*.38,.052))


def build(dest:Path):
    for name,side,house,props in (("depot",-1,clockhouse,waiting),("stop",1,bellhouse,copse)):
        p=Cabin()
        deck(p,side)
        house(p)
        props(p)
        count=save(dest,p,name)
        (dest/(name+".recipe")).write_text(
            f"provider fixture\nprompt Sonnenpass {name} station under snow\n"
            f"seed 735\nscale 1\ntriangles {count}\ncost 0\n")
