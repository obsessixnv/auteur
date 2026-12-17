"""Signal lamps, freight sheds and crooked roofs along the drowned enceinte."""
from math import pi

from keep_march_patina import Patina
from keep_mesh import fleche


def stack(m,x,y,z,height):
    m.box((x,y+.5*height,z),(.727,height,.847),'shadow')
    m.box((x,y+height-.136,z),(.961,.271,.927),'stone')


def gable(m,w,d,y,h):
    """The upper ends of the slate courses kick out over the wall caps."""
    for side in (-1,1):
        m.face([(-w,y,d*side),(w,y,d*side),(0,y+h,d*side)][::side],'shadow')
        m.face([(w*side,y,-d),(0,y+h,-d),(0,y+h,d),(w*side,y,d)][::side],'slate')
        m.box((w*side,y,.023),(.261,.239,2*d+.473),'lead')
        for z in (-d,d):
            m.span((w*side,y-.049,z),(0,y+h+.157,z),.191,.191,'stone')
    m.box((0,y+h,.017),(.204,.261,2*d+.323),'lead')


def shed(m,w,d,y,h,roof,lit):
    m.box((0,y+.5*h,0),(2*w,h,2*d),'shadow')
    m.box((0,y+h-.23,0),(2*w+.42,.393,2*d+.34),'stone')
    m.box((0,y+h*.51,0),(2*w+.287,.187,2*d+.231),'moss')
    gable(m,w+.27,d+.23,y+h,roof)
    for sign in (-1,1):
        with m.at(0,0,0,pi if sign<0 else 0):
            for i in range(-1,2):
                m.pane(w*i*.591,d+.033,y+h-3.112,.419,y+h-1.742,
                       y+h-.921,'amber' if i==lit else 'black',3)
            m.disk(0,y+h+1.184,d+.248,.57,'black',10)
            m.box((0,y+h+1.216,d+.267),(.093,1.18,.09),'lead')


def archives():
    """A pair of rain-streaked mercantile houses above the old tariff court."""
    m=Patina()
    shed(m,4.411,4.743,-4.13,25.79,8.212,1)
    stack(m,-2.131,22.941,3.126,6.615)
    stack(m,-2.161,22.471,2.067,5.863)
    with m.at(5.641,0,2.513,pi*.5):
        shed(m,3.96,2.577,-4.34,20.73,5.917,0)
        stack(m,-1.47,19.146,1.634,4.126)
    with m.at(-3.421,0,-5.631,pi*.5):
        shed(m,4.241,2.311,-4.16,22.479,7.561,-2)
    m.lathe(-3.986,4.329,[(3.717,1.638,'shadow'),(19.674,1.369,'moss'),
            (22.441,1.463,'stone'),(22.837,1.72,'ivory')],7)
    fleche(m,-3.986,22.738,4.329,2.139,9.441,'slate',6)
    return m


def lamp():
    """A high signal lantern under a bony crown of pierced finials."""
    m=Patina()
    m.lathe(0,0,[(-6.017,4.513,'moss'),(11.172,4.317,'shadow'),
        (12.027,4.427,'stone'),(12.429,4.731,'lead'),(12.961,3.91,'moss'),
        (21.19,3.662,'shadow'),(22.161,4.731,'stone'),(22.423,4.913,'lead'),
        (23.714,3.439,'slate'),(24.216,3.404,'gold'),(28.211,3.211,'black'),
        (28.422,3.842,'stone')])
    for i in range(8):
        with m.at(0,0,0,i*pi/4):
            m.box((1.414,16.734,3.406),(.541,10.691,.866),'stone')
            m.box((0,17.274,3.375),(1.626,5.872,.471),'moss')
            m.pane(0,3.633,14.57,.607,18.632,19.986,'black',4)
            m.box((0,26.171,2.967),(2.134,4.027,.387),'lead')
            m.pane(0,3.186,24.439,.811,26.609,27.788,'amber' if i%3 else 'black',4)
            m.box((1.109,26.473,3.173),(.262,5.071,.45),'lead')
            if i%2:
                m.lathe(0,4.21,[(17.881,.549,'shadow'),(22.979,.7,'stone'),
                          (23.149,.932,'lead'),(29.31,.109,'slate')],5)
    fleche(m,0,28.433,0,4.423,14.637,'slate')
    return m


def aqueduct():
    """The truncated north buttress, once a bell cage."""
    m=Patina()
    m.lathe(0,0,[(-5.4,4.339,'shadow'),(11.832,4.112,'moss'),
        (12.137,4.977,'stone'),(12.543,4.796,'shadow'),
        (17.112,4.091,'moss'),(17.536,4.634,'lead')])
    for i,h in enumerate((6.974,5.141,4.111,2.716,6.615,8.742,4.646,2.707)):
        with m.at(0,0,0,i*pi/4):
            m.box((1.683,17.332+h*.5,4.017),(1.073,h,.936),'shadow')
            m.box((1.621,17.217+h,4.017),(1.331,.513,1.273),'moss')
            m.box((0,18.441,4.034),(3.451,2.411,.841),'stone')
            m.box((0,15.002,4.007),(1.232,4.738,.881),'moss')
            m.pane(0,4.467,14.184,.419,15.913,16.617,'black',3)
            if i in (0,1,5):
                m.arch(0,19.427,1.384,20.643,22.537,
                    [(0,3.714,'shadow'),(0,4.334,'iron'),
                     (.37,4.476,'stone'),(.439,3.665,'moss')],4)
    for x,y,z in ((-3.96,25.873,.419),(2.413,28.119,-1.072),(.163,23.762,3.544)):
        m.span((x*.417,17.32,z*.686),(x,y,z),.263,.283,'wood')
    m.span((-3.96,25.635,.419),(2.413,27.617,-1.072),.081,.169,'copper')
    return m


def watch():
    """A timber lookout on three slowly failing shades of rubblework."""
    m=Patina()
    m.box((0,8.763,0),(7.941,29.476,7.629),'moss')
    for h in (8.831,16.348,22.186):
        m.box((0,h,0),(8.291,.364,8.033),'stone')
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            for x in (-2.573,2.573):
                m.span((x,19.481,3.237),(x,23.37,5.284),.269,.247,'wood')
            for j in range(3):
                m.pane((j-1)*1.391,3.841 if i%2==0 else 3.998,17.005,.446,19.848,20.584,'black',4)
    m.box((0,23.431,0),(10.781,.491,10.62),'lead')
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            for x in (-4.741,-1.547,1.547):
                m.box((x,25.433,4.751),(.312,4.228,.321),'wood')
            m.box((0,24.332,4.844),(9.996,.226,.173),'wood')
    m.lathe(0,0,[(23.441,3.814,'iron'),(27.671,3.346,'shadow'),
            (27.792,7.759,'lead'),(28.19,7.413,'stone'),(33.741,1.837,'slate'),
            (34.17,1.918,'lead')],4)
    fleche(m,0,34.129,0,2.063,8.417,'slate',6)
    return m


def roofs():
    m=Patina()
    for x,z,h,r,tilt in ((-5.17,1.041,23.651,6.628,.31),(1.842,-1.73,27.423,10.,-.13),
                           (7.371,3.012,19.214,7.773,.121)):
        with m.at(x,0,z,tilt):
            shed(m,3.638,4.913,-3.7,h,r,0 if tilt<0 else -2)
            stack(m,2.086,h-1.547,3.4,5.316)
    return m


BUILDINGS=(lamp,archives,watch,aqueduct,roofs)


def sightline(s,place,side):
    plan=(1,3,2,4,0,1) if side<0 else (3,0,1,2,4,3)
    for i,(x,z,h) in enumerate(((35,-7.89,-4.218),(64,12,-2.04),(73,69,-6.811),
                                 (64,103,-3.31),(47,146,-7.73),(19,146,-4.33))):
        index=plan[i]
        place(s,'roof'+str(index),BUILDINGS[index],x*side,h,z,.174*i,.792)
    for i,index in enumerate((4,1,0,3,4,2) if side<0 else (1,3,4,2,0,1)):
        x=82.22*side
        z=14.52+28.613*i
        h=-8.131-.691*i
        place(s,'roof'+str(index),BUILDINGS[index],x,h,z,.634*i,.62)
