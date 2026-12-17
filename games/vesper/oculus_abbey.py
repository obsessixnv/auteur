"""Seven working towers round the prison of the Cantor.

A broad belfry bears the last bell. The other towers housed the astronomers,
the glaziers and the crew who raised the counterweights of the clock.
"""
from math import cos, pi, sin, tau

from keep_march_clock import chime, quatrefoil
from keep_march_patina import Patina
from keep_march_ranges import gable, window
from keep_march_stone import Ashlar
from keep_march_vigils import cloth, halo
from keep_mesh import fleche, pointed, radial
from oculus_frames import beacon, derrick, knot, rail


def hall():
    """The lower lantern and the cistern share a stone casing."""
    m=Ashlar()
    m.box((0,-2.083,0),(7.443,43.72,7.443))
    m.box((0,10.741,0),(8.163,12.407,8.163))
    m.box((0,17.963,0),(8.239,1.831,8.239))
    for h,w,d in ((10.721,8.789,.468),(11.419,8.477,.844),(16.985,8.477,.652),
                  (17.297,8.691,.306),(18.916,8.614,.363),(19.364,9.079,.921)):
        m.box((0,h,0),(w,d,w))
    for a in range(4):
        with m.at(0,0,0,pi*a/2):
            for x in (-3.384,3.384):
                m.box((x,.937,4.118),(.941,37.584,1.307))
                m.box((x,13.878,4.727),(1.142,6.21,.913))
                m.box((x,17.086,4.617),(1.409,.61,1.461))
                m.box((x,19.441,4.583),(1.253,.698,1.017))
            m.box((0,13.819,4.117),(4.931,5.721,.769))
    return m


def eaves(m,roof):
    """Undercut corbels show how the winding walk is carried above the walls."""
    for side in (-1,1):
        m.box((3.409*side,roof-2.064,4.598),(.889,3.066,.919),'shadow')
        m.box((3.409*side,roof-1.153,4.636),(1.438,.223,1.164),'stone')
        m.box((3.409*side,roof-2.317,4.644),(1.201,.181,1.027),'ivory')
    for j in range(-3,4):
        x=j*.822
        m.box((x,roof-.853,4.339),(.472,1.175,.697),'shadow')
        m.box((x,roof-.716,4.451),(.354,.513,.594),'stone')
        m.box((x,roof-.432,4.492),(.472,.194,.737),'ivory')
    m.box((0,roof-.173,4.483),(9.312,.219,.634),'stone')
    m.box((0,roof+.023,4.533),(9.691,.147,.745),'lead')


def basement(office):
    m=Patina()
    for j in (0,1,-1):
        with m.at(0,0,0,j*pi/2):
            eaves(m,19.8)
            for x in (-3.321,3.321):
                m.lathe(x,4.973,[(9.412,.482,'moss'),(11.723,.418,'stone'),
                    (11.934,.563,'ivory'),(12.183,.397,'stone'),
                    (12.366,.247,'shadow'),(16.262,.224,'stone'),
                    (16.386,.314,'ivory'),(16.538,.389,'stone'),
                    (16.817,.567,'ivory'),(17.083,.498,'lead')],6)
            if office:
                for i in (-1,0,1):
                    luminous=(i+3*j)%5==0
                    window(m,i*1.521,12.066,4.513,.487,3.14,'amber' if luminous else 'black')
                m.box((0,15.636,4.663),(5.118,.341,.889),'wood')
                m.box((0,15.951,4.772),(5.644,.269,1.129),'lead')
                m.box((0,12.038,4.801),(5.321,.447,1.266),'stone')
                for i in range(-2,3):
                    m.span((i*1.189,10.996,4.241),(i*1.189,12.086,5.352),.247,.289,'wood')
                rail(m,0,12.228,5.342,5.268,1.016)
            else:
                for i in (-1,1):
                    window(m,1.044*i,11.971,4.519,.689,4.141,'red' if j==0 else 'black',2)
                m.arch(0,11.936,2.117,13.963,16.612,[(0,4.493,'shadow'),
                    (0,4.752,'moss'),(.157,4.854,'stone'),(.279,4.721,'shadow'),
                    (.431,4.901,'ivory'),(.548,4.412,'stone')],6)
                quatrefoil(m,0,15.566,4.763,.671,'amber')
            for i in (-1,0,1):
                window(m,1.781*i,17.532,4.136,.336,1.052,
                       'amber' if office and i!=1 else 'black',0)
    return m


def chamber():
    """An open vaulted chamber. The bell silhouettes against the two rear lights."""
    m=Ashlar()
    m.box((0,.198,0),(9.173,.501,9.173))
    m.box((0,.616,0),(8.941,.416,8.941))
    m.box((0,7.014,0),(8.622,.841,8.622))
    curve=pointed(2.899,3.562,6.599,n=8)
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            for s in (-1,1):
                m.box((s*3.514,3.629,3.911),(1.334,6.826,1.177))
                for (u,y),(v,h) in zip(curve,curve[1:]):
                    for z,t in ((4.302,1),(3.304,-1)):
                        m.face([(s*u,y,z),(s*3.762,y,z),(s*3.762,h,z),(s*v,h,z)][::s*t])
            m.arch(0,3.562,2.899,3.562,6.599,[(0,3.286,''),(0,4.302,'')],8)
            m.box((0,6.963,4.122),(8.942,.316,.842))
    return m


def archivolt(m):
    """Frame of the bell window. Layered curved hood and worn octagonal jambs."""
    m.arch(0,.728,2.907,3.562,6.599,[(0,3.853,'black'),(0,4.444,'shadow'),
          (.105,4.531,'ivory'),(.211,4.521,'stone'),(.298,4.347,'moss'),
          (.379,4.442,'stone'),(.448,4.543,'gold'),(.535,4.336,'lead')],8)
    rail(m,0,.821,4.337,6.074,.869)
    for s in (-1,1):
        m.lathe(s*3.476,4.324,[(.291,.613,'shadow'),(.487,.729,'stone'),
            (.818,.612,'ivory'),(1.015,.477,'moss'),(1.316,.371,'stone'),
            (3.039,.318,'stone'),(3.229,.446,'ivory'),(3.413,.612,'moss'),
            (3.661,.63,'stone'),(3.742,.543,'ivory'),(5.849,.499,'stone'),
            (6.216,.646,'ivory'),(6.649,.471,'shadow')],7)
        quatrefoil(m,s*2.613,5.843,4.361,.559,'black')
        m.box((s*3.471,6.269,4.371),(1.123,.207,1.164),'shadow')
    m.box((0,7.179,4.461),(9.185,.286,.577),'stone')
    m.box((0,7.431,4.497),(9.438,.163,.676),'lead')


def choir(bell):
    """The prisoner sees a dark bronze bell against a triptych of red glass."""
    m=Patina()
    with m.at(0,0,0,-pi/4 if bell else 0):
        for i in (0,1,-1):
            with m.at(0,0,0,i*pi/2):
                archivolt(m)
                if i or not bell:
                    hue='red' if i==0 else 'moon' if i>0 else 'amber'
                    m.pane(0,3.263,.746,2.974,3.523,6.637,'black',8)
                    for x in (-1.846,0,1.846):
                        window(m,x,1.032,3.312,.689,3.553 if x else 5.041,
                               hue if x or i==0 else 'black',2)
                        m.box((x,2.183,3.576),(1.476,.131,.158),'lead')
                    for s in (-1,1):
                        quatrefoil(m,s*1.398,4.926,3.498,.391,'red')
        if bell:
            chime(m)
            m.pane(0,-3.618,.735,2.951,3.638,6.79,'shadow',7)
            for x in (-1.857,0,1.857):
                window(m,x,1.116,-3.554,.726,3.71 if x else 5.211,'red',1)
                m.box((x,3.276,-3.411),(1.847,.112,.129),'lead')
            for side in (-1,1):
                x=side*2.307
                m.pipe((x,5.624,.519),(x,3.145,.527),.037,'iron',6)
                m.lathe(x,.536,[(2.266,.072,'iron'),(2.442,.263,'copper'),
                    (2.577,.357,'gold'),(3.037,.322,'amber'),
                    (3.128,.391,'gold'),(3.433,.047,'copper')],6)
            m.lathe(0,0,[(1.837,2.082,'gold'),(1.944,1.992,'ember'),
                (2.031,1.938,'lead')],20,caps=False)
    return m


def lodgings():
    m=Ashlar()
    m.box((0,3.498,0),(8.378,7.447,7.979))
    for x in (-3.797,3.797):
        for z in (-3.776,3.776):
            m.box((x,3.694,z),(1.101,7.268,1.258))
            m.box((x,6.297,z),(1.497,.626,1.764))
    for h,w in ((.42,8.982),(3.877,8.89),(7.139,9.043)):
        m.box((0,h,0),(w,.531,w-.241))
    return m


def lodge_front(warm,spin):
    m=Patina()
    with m.at(0,0,0,-spin):
        for j in (0,-1,1):
            with m.at(0,0,0,j*pi/2):
                z=4.021 if not j else 4.214
                m.box((0,3.831,z+.096),(8.609,.146,1.156),'wood')
                m.box((0,3.944,z+.412),(8.97,.201,1.396),'lead')
                m.box((0,7.212,z+.117),(9.142,.268,.916),'stone')
                for i in range(4):
                    x=-2.271+i*1.523
                    hue='amber' if warm else 'moon'
                    window(m,x,.974,z,.449,2.447,hue if (i+j)%3!=0 else 'black')
                    window(m,x,4.346,z,.421,1.924,
                           'red' if (i+j)%3==0 else 'black',0)
                    m.span((x-.063,2.741,z),(x-.063,3.872,z+1.049),
                           .174,.157,'wood')
                rail(m,0,4.142,z+.939,7.983,.883)
                for x in (-3.722,3.722):
                    m.box((x,3.633,z+.367),(.497,7.214,.534),'shadow')
                    m.box((x,6.774,z+.392),(.651,.403,.717),'stone')
                for i in range(-3,4):
                    m.box((i*.951,6.783,z+.213),(.553,.436,.433),'shadow')
                m.box((0,6.574,z+.088),(7.681,.147,.637),'stone')
    return m


def foot(m):
    """Carries the square of the gallery over to a narrower roof or cupola."""
    m.box((0,.127,0),(9.493,.437,9.493),'shadow')
    m.box((0,.446,0),(9.64,.261,9.64),'stone')
    m.box((0,.651,0),(9.882,.161,9.882),'lead')
    for i in (0,1,-1):
        with m.at(0,0,0,i*pi/2):
            rail(m,0,.723,4.677,9.372,1.109)
            for x in (-4.414,4.414):
                m.box((x,1.284,4.451),(.548,1.47,.624),'stone')
                m.box((x,2.069,4.456),(.644,.179,.743),'ivory')


def observatory():
    """Sixteen standing seams and a rim of radial sun shades on a copper dome."""
    m=Patina()
    foot(m)
    m.lathe(0,0,[(.281,4.177,'shadow'),(1.212,4.271,'stone'),(1.461,4.141,'lead'),
        (3.683,3.994,'shadow'),(3.848,4.25,'stone'),(4.115,4.463,'lead'),
        (4.39,4.417,'gold')],12)
    for i in range(-4,5):
        with m.at(0,0,0,tau*i/12):
            window(m,0,1.622,4.034,.456,2.048,'amber' if i%4!=3 else 'black',0)
            m.box((.901,2.679,3.939),(.225,2.691,.467),'stone')
    rings=[(4.288,4.332,'iron'),(4.884,4.053,'copper'),(5.517,3.896,'copper'),
          (6.851,3.54,'copper'),(7.974,2.909,'copper'),(8.691,2.203,'copper'),
          (9.183,1.434,'copper'),(9.426,1.021,'gold'),(9.548,1.028,'lead'),
          (9.637,.735,'copper'),(10.223,.547,'copper'),(10.367,.742,'gold')]
    m.lathe(0,0,rings,16)
    for i in range(16):
        a=tau*(i-.5)/16
        points=[radial(0,0,h,r+.029,a) for h,r,_ in rings[:8]]
        for x,y in zip(points,points[1:]):
            m.span(x,y,.111,.142,'gold' if i%4==0 else 'lead')
        if i%2==0:
            with m.at(0,0,0,a):
                m.span((0,4.161,4.321),(0,4.673,5.876),.116,.143,'gold')
                m.span((0,3.647,3.972),(0,4.621,5.829),.116,.146,'iron')
    m.lathe(0,0,[(10.23,.312,'lead'),(15.328,.098,'copper'),
                 (15.748,.216,'gold'),(16.723,.031,'iron')],8)
    for a in (0,pi*.521):
        with m.at(0,0,0,a):
            m.ring(0,12.703,[(2.268,-.097,'iron'),(2.269,.135,'copper'),
                (2.486,.119,'gold'),(2.521,-.111,'lead'),(2.269,-.097,'copper')],24)
    m.lathe(0,0,[(12.018,.102,'gold'),(12.269,.527,'gold'),
            (12.711,.708,'copper'),(13.127,.534,'gold'),(13.377,.094,'gold')],12)
    for i in range(12):
        a=tau*i/12
        m.span((2.394*cos(a),12.703+2.394*sin(a),0),
               (2.772*cos(a),12.703+2.772*sin(a),0),.171,.189,'gold')
    for x in (-4.429,4.429):
        knot(m,x,2.072,4.351,1.151)
    return m


def shattered():
    """A lightning split has peeled the southern slope off the clock warden's roof."""
    m=Patina()
    foot(m)
    # The front of the upper room is lost in stepped courses.
    for i,height in enumerate((5.21,4.393,2.364,1.637,1.104,.811,1.325,2.016)):
        x=i*1.037-3.622
        m.box((x,.574+height/2,3.943),(1.039,height,.864),'shadow')
        m.box((x,height+.673,3.883),(1.007,.311,.912),'stone')
    m.box((0,3.841,-3.926),(8.531,6.668,.863),'shadow')
    for s in (-1,1):
        h=6.273 if s<0 else 4.012
        m.box((s*3.938,h*.5+.67,-.443),(.871,h,7.703),'stone')
        for z in (-2.421,-.237,1.869):
            with m.at(s*4.396,1.334,z,s*pi/2):
                window(m,0,0,0,.547,h*.718,'black')
        x=s*3.883
        m.span((x,6.673,-3.931),(x,13.281,-.687),.371,.465,'wood')
        m.span((x,6.332,-3.942),(x,8.321,.977),.311,.312,'wood')
        if s<0:
            m.span((x,6.625,4.16),(x,13.238,-.687),.422,.402,'wood')
            m.span((x,6.417,-4.063),(x,6.612,4.146),.536,.392,'wood')
    m.span((-4.538,13.312,-.689),(4.283,13.314,-.659),.461,.393,'lead')
    m.span((-4.124,7.199,-3.862),(4.427,10.192,-2.472),.287,.193,'wood')
    for i in range(12):
        x=i*.729-4.005
        end=4.231 if i<3 else 1.151+(i%4)*.639
        y=13.242-(end+.725)*1.292
        m.span((x,13.269,-.725),(x+.145*cos(i),y,end),.179,.241,'wood')
        m.face([(x-.367,6.577,-4.318),(x-.367,13.356,-.707),
                (x+.367,13.356,-.707),(x+.367,6.577,-4.318)],'slate')
        if i<3 or i in (4,8):
            m.face([(x-.362,y,end+.066),(x+.357,y,end+.066),
                    (x+.357,13.347,-.724),(x-.362,13.347,-.724)],'slate')
    m.box((-2.126,6.741,-1.741),(1.791,12.37,1.513),'shadow')
    m.box((-2.121,12.798,-1.733),(2.087,.334,1.884),'stone')
    m.box((0,3.712,-3.395),(6.843,.322,.292),'wood')
    for x in (-2.147,0,2.147):
        window(m,x,1.027,-3.464,.627,4.562,'black',2)
    for i in range(5):
        t=i/4
        m.span((-3.883+7.884*t,6.639-3.917*t,-.128+t),
               (-2.942+6.639*t,2.986+.519*t,4.173-.436*t),.243,.371,'wood')
    fleche(m,-4.253,1.133,4.367,.822,5.817,'copper')
    for j in range(8):
        x=-1.944+j*.648
        m.box((x,2.344-.177*j,4.347),(.638,.249,.46),'moss')
    return m


def stack(m,x,y,z,height,pots=2):
    m.box((x,y+.5*height,z),(1.469,height,1.386),'shadow')
    for h in (height*.648,height-.346):
        m.box((x,y+h,z),(1.724,.316,1.639),'stone')
    for i in range(pots):
        u=x+(i-.5*(pots-1))*.639
        m.lathe(u,z,[(y+height-.181,.341,'iron'),(y+height+.116,.289,'copper'),
            (y+height+.638+i*.19,.269,'iron'),(y+height+.721+i*.19,.345,'lead'),
            (y+height+.936+i*.19,.347,'copper')],7)


def dormer(m,x,y,z,glass):
    m.box((x,y+.213,z),(1.866,2.062,1.617),'wood')
    with m.at(x,y,z,pi/2):
        gable(m,1.037,1.084,1.537,1.178)
    window(m,x,y-.521,z+.818,.473,1.498,glass)
    for s in (-1,1):
        m.box((x+s*.746,y+.208,z+.804),(.187,1.971,.248),'lead')


def furnace():
    m=Patina()
    foot(m)
    m.box((0,1.986,0),(8.641,3.157,7.842),'shadow')
    gable(m,4.839,4.582,5.047,3.398)
    for x in (-2.917,-.964,.971,2.924):
        window(m,x,1.213,3.944,.436,1.822,'amber' if x<0 else 'black')
    for j,x in enumerate((-2.496,.139,2.921)):
        dormer(m,x,5.224,3.013,'amber' if j!=1 else 'black')
    for i,x in enumerate((-3.261,-1.74,2.318)):
        stack(m,x,4.719,-.784 if i!=1 else .466,7.521-i*1.286)
    derrick(m,3.821,1.268,4.381,-4.371,4.878)
    return m


def steep():
    """Slate saddleback with a small bell and a timber hoarding."""
    m=Patina()
    foot(m)
    m.box((0,1.639,0),(7.786,2.463,7.949),'stone')
    with m.at(0,0,0,pi/2):
        gable(m,4.736,4.934,9.442,2.796)
    for s in (-1,1):
        m.span((s*4.389,3.146,4.767),(0,11.735,4.768),.371,.354,'stone')
        m.span((s*4.168,3.199,4.993),(0,11.434,4.998),.181,.153,'copper')
        window(m,s*1.181,3.882,4.748,.632,3.213,'moon' if s>0 else 'amber',2)
        fleche(m,s*4.112,1.109,4.437,.734,8.114,'lead',6)
        with m.at(s*3.912,5.621,-1.841,s*pi/2):
            dormer(m,0,0,0,'black')
        with m.at(s*3.686,5.429,1.071,s*pi/2):
            dormer(m,0,0,0,'amber')
    quatrefoil(m,0,8.478,4.831,.861,'red')
    knot(m,0,12.074,4.621,1.261)
    beacon(m,.005,9.642,-1.69,1.738,8.906,'amber',True)
    return m


def windlass():
    """A lofty timber winch raises the brass weights above the open eastern deck."""
    m=Patina()
    foot(m)
    m.box((0,2.411,-.642),(7.618,3.769,6.866),'shadow')
    m.box((0,4.272,-.511),(8.489,.487,7.629),'lead')
    for x in (-2.844,-.941,1.061,2.851):
        window(m,x,1.614,2.812,.446,2.326,'amber' if x<-.5 else 'black')
    for s in (-1,1):
        for z in (-2.827,1.789):
            m.box((s*2.793,8.301,z),(.537,8.312,.579),'wood')
            m.span((s*2.761,5.967,z),(s*.547,9.073,z),.471,.431,'wood')
            m.span((s*2.823,10.127,z),(s*.761,12.064,z),.279,.316,'wood')
            for y in (5.217,8.904,11.163):
                m.box((s*2.824,y,z),(.633,.176,.682),'iron')
        m.pipe((s*1.619,7.839,.623),(s*1.804,-3.451,4.662),.073,'iron',6)
        m.ring(s*1.722,7.124,[(.711,.882,'iron'),(.721,1.721,'wood'),
               (.894,1.736,'gold'),(1.156,1.669,'copper'),(1.178,.817,'iron')],12)
        for i in range(6):
            a=tau*i/6
            m.span((s*1.722,7.124,1.377),(s*1.722+cos(a),7.124+sin(a),1.378),
                   .197,.187,'wood')
        m.pipe((s*1.72,7.124,-2.151),(s*1.72,7.124,1.937),.291,'iron',8)
    with m.at(0,0,-.469):
        gable(m,3.682,3.539,4.036,12.122)
    m.box((0,8.827,-.631),(6.374,.429,5.544),'wood')
    m.box((0,12.143,-.662),(7.049,.366,5.632),'wood')
    rail(m,0,9.056,2.084,6.273,.956)
    for x in (-2.429,-1.046,.317,2.141):
        m.box((x,10.381,-1.688),(.819,2.721,.398),'amber' if x<0 else 'black')
    knot(m,0,16.186,-.429,1.146)
    return m


def watch():
    m=Patina()
    foot(m)
    m.lathe(0,0,[(.54,4.379,'moss'),(3.371,4.117,'stone'),
        (3.664,4.412,'ivory'),(3.81,4.632,'lead'),(5.422,2.39,'slate'),
        (5.747,2.274,'copper')],8)
    for i in range(-2,3):
        with m.at(0,0,0,i*pi/4):
            window(m,0,1.281,3.946,.667,1.854,'red' if i%2 else 'black')
    beacon(m,0,5.126,0,2.088,11.378,'red',True)
    for side in (-1,1):
        fleche(m,side*4.182,.763,4.217,.891,6.095,'stone',6)
    return m


def coronation():
    """A crown of flying stone ribs carries the weather station above the last bell."""
    m=Patina()
    foot(m)
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            m.arch(0,.713,3.348,2.703,7.487,[(0,3.572,'shadow'),(0,4.141,'stone'),
                (.194,4.341,'ivory'),(.429,4.191,'moss'),(.651,4.304,'stone'),
                (.756,4.433,'gold'),(.837,4.164,'lead'),(.857,3.594,'shadow')],8)
            m.box((3.823,1.811,3.762),(1.431,2.986,1.336),'stone')
            m.box((3.826,3.482,3.772),(1.622,.521,1.661),'ivory')
            fleche(m,3.817,3.547,3.774,.974,9.762,'lead',6)
            m.span((.04,7.593,4.072),(0,9.046,.172),.477,.741,'stone')
            m.span((.02,8.352,4.196),(0,9.711,.329),.167,.661,'copper')
            m.span((3.773,3.811,3.719),(.442,9.641,.311),.286,.321,'iron')
            knot(m,0,8.026,4.018,1.173)
    beacon(m,0,8.713,0,1.679,7.618,'red',True)
    m.pipe((0,15.267,0),(0,20.217,0),.085,'iron',7)
    def flag(u,t):
        mark=.764*abs(sin(pi*t))**1.93
        return (-.057-u*(4.669-mark)-.186*t,
                20.106-t*1.842-.422*u+.186*sin(6.284*u),.359*sin(5.089*u+t))
    cloth(m,flag,12,5)
    return m


ROOFS=(observatory,shattered,furnace,steep,windlass,watch,coronation)


def belfry(s,group,tower,floors):
    def part(y,name,make,spin=0,glow=0):
        s.keep._emit(group,(0,y,0),'abbey_'+name,make,spin,glow)
    office=tower in (1,2,4,5)
    part(0,'hall',hall)
    part(0,'shop' if office else 'chapel',lambda:basement(office),glow=.67)
    h=19.8
    for i in range(floors):
        spin=i*pi/4
        if tower in (0,5,6):
            bell=tower==6 and i==1
            part(h,'chamber',chamber)
            # The west choir lies in full sun behind the final bell. Leave its
            # lamps low so the last candle and its bird read against the glass.
            power=.209 if tower==5 else .827
            part(h,'great_bell' if bell else 'choir',lambda:choir(bell),spin,power)
        else:
            warm=tower==1 or i==1
            part(h,'lodge',lodgings)
            part(h,'room_'+str(int(warm))+'_'+str(i),lambda:lodge_front(warm,spin),spin,.713)
        h+=7.4
    roof=ROOFS[tower]
    part(h,roof.__name__,roof,glow=.691)
