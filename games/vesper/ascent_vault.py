"""Five towers sharing one vault pattern. Three carry open lanterns."""
from math import cos, pi, sin, tau

import ascent_sky
from keep_march_stone import Ashlar
from keep_march_patina import Patina
from keep_mesh import fleche, lancet, pointed


HALF=10.975
SPRING=6.151
APEX=17.921
AXIS=12.351


def housing(station,group,position,yaw):
    """The masonry continues behind the dial to the bottom of the ravine."""
    m=Ashlar()
    m.arch(0,-47,HALF,SPRING,APEX,
           [(0,-4.019,''),(0,.212,''),(.284,.49,''),(.691,.251,''),
            (1.052,.423,''),(1.834,.183,''),(1.834,-4.097,''),
            (1.334,-4.163,''),(.849,-4.417,''),(0,-4.019,'')],14)
    for sign in (-1,1):
        x=sign*AXIS
        m.lathe(x,-1.993,[(-49.21,3.586,''),(-22.731,3.091,''),
                (-8.482,2.707,''),(-8.307,2.906,''),(-7.913,2.812,''),
                (-7.682,2.414,''),(4.176,2.377,''),(4.77,2.553,''),
                (5.051,2.457,''),(5.217,2.084,''),(14.269,2.084,'')])
        m.box((x,-8.12,-1.696),(3.487,20.776,4.573))
        m.box((x,9.241,-1.771),(2.764,10.384,3.899))
        for y in (-16.217,-7.794,-1.691,2.137,5.183,13.119,14.379):
            m.box((x,y,-1.928),(3.961 if y<0 else 3.381,.419,4.883))
        for dz in (-3.287,-.757):
            x=sign*14.19
            m.box((x,-13.741,dz),(1.846,38.766,1.353))
            m.box((x,4.051,dz),(2.363,.624,1.832))
            m.box((x,-11.084,dz),(2.516,.78,1.893))
            m.box((x,-21.897,dz),(2.441,.807,1.852))
        if station in (1,3) and sign==1:
            # Roof timbers are gone. The jagged end of the wall remains.
            for j in range(4):
                m.box((AXIS+1.212-.791*j,14.91,-2.16),
                      (.789,1.792+sin(j*3.711),3.49))
    ascent_sky.build(m,group,position,yaw,True)
    return m


def shafts(m):
    """Fixed journals carry all three shafts. Keep the actual wheels in front."""
    for y in (0,-10.389):
        m.box((0,y,-1.278),(23.913,.436,.469),'iron')
        for side in (-1,1):
            m.box((0,y+side*.238,-1.28),(23.812,.118,.614),'copper')
    for s in (-1,1):
        x=s*6
        m.span((s*11.643,-.109,-1.627),(x,-10.391,-1.61),.453,.543,'iron')
        m.span((x,-10.39,-1.698),(s*11.96,-13.84,-1.691),.376,.411,'wood')
        m.span((.611*s,-.08,-1.647),(x,-10.391,-1.662),.266,.329,'lead')
        m.box((x,-10.388,-1.261),(1.934,1.427,.724),'iron')
        m.box((x,-10.388,-1.267),(.961,1.671,.869),'copper')
        m.box((s*10.854,0,-1.415),(1.281,1.136,1.466),'iron')
        m.span((s*10.57,3.307,-.989),(s*8.371,.139,-1.11),.219,.263,'wood')
        m.span((s*10.418,-3.266,-.989),(s*8.371,.071,-1.11),.208,.241,'wood')
    m.box((0,0,-1.322),(2.071,1.917,.718),'iron')
    m.box((0,0,-1.337),(1.313,2.217,.921),'copper')
    # A single working platform along the far side of the shaft.
    for j in range(5):
        m.box((0,-1.163,-1.721-j*.38),(23.213,.136,.353),'wood')
    for i in range(-5,6):
        x=2.173*i
        m.box((x,-1.231,-2.323),(.206,.269,2.386),'iron')
        m.box((x,-.648,-3.261),(.092,1.105,.097),'iron')
    m.box((0,-.099,-3.258),(22.371,.109,.114),'lead')


def ribs(m,station):
    """The rain moulding follows the real two-centred arch across the opening."""
    m.arch(0,-7.596,HALF,SPRING,APEX,
        [(.12,.238,'iron'),(.194,.604,'lead'),(.263,.624,'gold'),
         (.437,.654,'shadow'),(.529,.519,'ivory'),(.619,.511,'shadow'),
         (.698,.574,'lead'),(.749,.263,'stone')],14)
    for s in (-1,1):
        run=pointed(HALF,SPRING,APEX,.991,19)
        for k,((x,y),(u,v)) in enumerate(zip(run,run[1:])):
            m.span((s*x,y,.476),(s*u,v,.476),.225,.241,'lead')
            if k%2==0:
                x,y=s*x,y
                m.disk(x,y,.658,.218,'iron',8)
                m.disk(x,y,.672,.104,'gold' if k%6 else 'red',8)
        m.span((s*8.633,7.912,-.753),(s*6.171,14.429,-1.938),.227,.313,'iron')
        m.span((s*4.312,9.866,-.292),(s*.457,17.421,-1.444),.219,.276,'copper')
    x=0
    m.box((x,17.843,-1.816),(1.486,3.051,5.317),'shadow')
    m.box((x,19.224,-1.776),(1.896,.473,5.819),'lead')
    for i,r in enumerate((.665,.563,.439,.267,.098)):
        m.disk(0,17.969,.858+i*.034,r,('iron','gold','black','red','amber')[i],14)
    if station==0:
        m.lathe(0,-.757,[(19.424,.438,'iron'),(19.739,.855,'copper'),
                (20.012,.692,'gold'),(21.006,.399,'iron'),(24.216,.061,'gold')],6)
    elif station==2:
        for i in (-1,1):
            fleche(m,i*.841,19.166,-1.012,.773,5.742)
            fleche(m,i*4.713,17.431,-1.131,.898,6.127)
        fleche(m,0,19.44,-1.511,1.217,12.473,'copper')
    else:
        fleche(m,0,19.381,-1.231,1.276,5.813 if station==4 else 8.173)


def streamers(m,side,station):
    """Torn silk hanging from the copper shaft at one shoulder of a clock."""
    x=side*14.769
    z=.066
    y=4.493+1.264*station
    m.box((x,y,z),(3.322,.124,.144),'lead')
    tail=7.843+station*.497
    def p(i,j):
        q=j/9
        r=i/7
        a=i*1.711+q*3.157
        drop=q*(tail+.643*sin(i*1.21+station))
        if j==9:
            drop+=.492*sin(11.62*i)
        return x+side*(.086+1.563*r+q*q*1.641),y-drop,z+.136*(sin(a)+.371*cos(2*a))+.719*q
    for i in range(7):
        for j in range(9 if (i+station)%6 else 7):
            tone='gold' if i in (0,6) or j==2 else 'cloth'
            quad=[p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)]
            m.fold(quad,tone)
            m.fold(quad[::-1],tone)


def lantern(m,station,s):
    x=s*AXIS
    broken=station in (1,3) and s>0
    for side in (-1,1):
        with m.at(x,0,-1.772,pi if side<0 else 0):
            if side<0:
                z=2.301
            else:
                z=1.986
            colour='red' if station in (0,2,4) else 'amber'
            lancet(m,0,z,6.11,.837,6.411,colour,side==1)
            for i in range(4):
                m.box((0,7.015+1.164*i,z+.079),(1.73,.077,.113),'iron')
            for d in (-1,1):
                m.box((1.17*d,9.201,z+.081),(.164,8.739,.341),'shadow')
                m.box((1.17*d,11.632,z+.253),(.239,.358,.316),'lead')
    for y in (-13.814,-3.232,3.186,13.047):
        m.box((x,y,-1.746),(3.937,.237,4.994),'lead')
        m.box((x,y+.184,-1.746),(3.639,.218,4.769),'stone')
    # The long end of the lever passes through the lower gallery.
    for a in (-1,1):
        m.box((x+a*.871,-4.721,.694),(.247,14.589,.249),'iron')
        for h in (-8.711,-3.423,1.362):
            m.box((x+a*.871,h,.695),(.328,.221,.319),'gold')
    lancet(m,x,.628,-6.119,.576,4.065,'black',False)
    if broken:
        for d in (-1,1):
            m.span((x+.631*d,14.198,-.919),(x+1.207*d,16.493,-.457),.168,.238,'wood')
            m.span((x+.686*d,14.196,-2.116),(x+1.073*d,17.343,-2.76),.118,.173,'iron')
        return
    m.lathe(x,-1.831,[(14.234,2.266,'stone'),(14.638,2.486,'shadow'),
            (14.837,2.463,'lead'),(15.207,1.943,'copper'),
            (15.297,1.973,'gold')])
    if station in (0,2) or (station==3 and s<0):
        rise=4.71 if station!=3 else 7.961
        for i in range(8):
            with m.at(x,0,-1.831,i*pi/4):
                m.box((.709,15.2+rise*.5,1.713),(.38,rise,.471),'shadow')
                m.arch(0,15.231,.54,15.193+rise-1.383,15.193+rise-.394,
                       [(0,1.719,'lead'),(.121,1.922,'stone'),(.223,1.783,'shadow')],3)
        m.lathe(x,-1.831,[(15.094,1.242,'lead'),(15.239+rise,1.249,'shadow')])
        for a in (-pi*.25,0,pi*.25,pi):
            with m.at(x,0,-1.831,a):
                m.pane(0,1.36,15.429,.437,15.13+rise-1.527,15.13+rise-.731,
                       'amber' if station!=2 else 'red')
        foot=15.043+rise
    else:
        foot=15.122
    for d in (-1,1):
        fleche(m,x+d*1.541,foot-.438,-.761,.649,3.423,'copper',6)
    fleche(m,x,foot,-1.83,2.614,9.749+2.831*sin(station+s))


def crown(station,group,position,yaw):
    m=Patina()
    shafts(m)
    ribs(m,station)
    for s in (-1,1):
        lantern(m,station,s)
        if station in (0,2,4) or s<0:
            streamers(m,s,station)
    ascent_sky.build(m,group,position,yaw,False)
    return m
