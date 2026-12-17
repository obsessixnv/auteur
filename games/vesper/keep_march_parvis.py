"""The broken sentry towers just outside the clear pavement before the gate."""
from math import atan2, cos, hypot, pi, sin, tau

from keep_mesh import fleche, radial
from keep_march_stone import Ashlar
from keep_march_patina import Patina
from keep_march_ranges import window


def pier(sign):
    m=Ashlar()
    with m.at(7.11*sign,0,0):
        m.lathe(0,0,[(-31,3.126,''),(-6.172,2.553,''),(-2.246,2.399,''),
             (5.373,2.399,''),(6.023,2.263,''),(12.218,2.263,'')])
        for i in range(8):
            with m.at(0,0,0,tau*(i+.5)/8):
                m.box((0,3.144,2.292),(.387,17.432,.338))
                m.box((0,10.718,2.346),(.564,.696,.491))
    return m


def lantern(sign):
    m=Patina()
    with m.at(7.11*sign,0,0):
        for y in (4.412,6.127,10.586,11.768):
            m.lathe(0,0,[(y,2.392,'moss'),(y+.153,2.547,'stone'),
                    (y+.246,2.57,'ivory'),(y+.308,2.331,'shadow')],caps=False)
        m.lathe(0,0,[(11.916,2.487,'stone'),(12.126,2.741,'shadow'),
                (12.267,2.741,'stone'),(12.349,2.627,'lead')])
        for i in range(8):
            with m.at(0,0,0,tau*i/8):
                window(m,0,6.948,2.093,.439,3.041,'black' if i%3 else 'amber',0)
                for x in (-.632,.632):
                    m.span((x,11.012,2.062),(x,12.129,2.487),.28,.306,'shadow')
            with m.at(0,0,0,tau*(i+.5)/8):
                if sign>0 and i in (0,1,7):
                    m.box((0,12.746,2.134),(.473,.841,.582),'moss')
                    m.span((.147,13.074,2.206),(-.342,13.697,2.294),.051,.045,'iron')
                    continue
                m.lathe(0,2.167,[(12.288,.362,'shadow'),(12.76,.356,'moss'),
                    (12.909,.386,'ivory'),(13.13,.221,'stone'),(16.184,.207,'stone'),
                    (16.267,.299,'lead'),(16.497,.354,'shadow')])
                if sign>0:
                    fleche(m,0,16.387,2.167,.478,3.32)
            if sign<0 or i in (3,4,5,6):
                with m.at(0,0,0,tau*i/8):
                    m.arch(0,16.283,.823,16.283,17.708,[(0,1.773,'shadow'),
                           (0,2.246,'stone'),(.141,2.286,'ivory'),(.242,1.729,'moss')],5)
        if sign<0:
            fleche(m,0,17.724,0,2.943,10.633)
            m.lathe(0,0,[(13.794,1.316,'gold'),(13.941,1.304,'copper'),
                   (14.129,1.009,'copper'),(15.731,.642,'copper'),
                   (16.054,.348,'gold'),(17.872,.111,'iron')],12)
        # A narrow high walk ties this outlying pier to the gate turret.
        x,z=-3.968*sign,-7.96
        with m.at(x*.5,0,z*.5,atan2(-z,x)):
            m.arch(0,11.294,2.809,11.964,14.949,[(0,-.339,'shadow'),
                    (0,.344,'moss'),(.253,.337,'ivory'),(.587,.246,'stone'),
                    (.587,-.376,'shadow')],7)
            m.box((0,15.621,0),(8.291,.367,1.423),'stone')
            m.box((0,15.846,0),(8.419,.121,1.578),'ivory')
            for j in range(13):
                if sign>0 and j in (3,4,5):continue
                for side in (-1,1):
                    m.box(((j-6)*.608,16.203,side*.564),(.37,.663,.269),'shadow')
                    m.box(((j-6)*.608,16.57,side*.564),(.463,.113,.322),'stone')
    return m


def ward_wall(high):
    """The curtain rests on massive pilings sunk into the lower ward."""
    m=Ashlar()
    h=14.615 if high else 12.488
    with m.at(0,0,0 if high else 3.433):
        m.box((0,(h-33)/2,-2.631),(8.009,h+33,5.261))
        for x in (-3.546,3.546):
            m.box((x,(h-27)/2,.063),(.951,h+27,1.072))
            m.box((x,-8.697,.433),(1.428,20.981,.851))
        for y in (-10.318,-1.919,2.284,h-1.228):
            m.box((0,y,.051),(8.017,.362,.511))
        # Pilgrims see the doors that used to open on the old sunken street.
        for x in (-1.991,1.991):
            m.box((x,-5.668,.147),(3.568,6.525,.676))
    return m


def gallery(high):
    m=Patina()
    h=14.615 if high else 12.488
    with m.at(0,0,0 if high else 3.433):
        for x in (-1.991,1.991):
            window(m,x,-8.54,.487,1.114,4.981,'black')
        for side in (-1,1):
            with m.at(0,0,0 if side>0 else -5.261,0 if side>0 else pi):
                for i in range(-2,3):
                    x=i*1.292
                    pane=('moon','black','amber','black','amber')[(i+side)%5]
                    window(m,x,h-5.786,0,.395,3.691,pane,1)
                    if i%2==0:
                        window(m,x,3.947,0,.369,1.894,'black',0)
                for y,mat in ((.233,'moss'),(2.511,'ivory'),(h-6.344,'shadow'),
                              (h-6.118,'stone'),(h-1.372,'lead'),(h-.311,'stone')):
                    m.box((0,y,.148),(8.009,.187,.477),mat)
                for i in range(10):
                    x=(i-4.5)*.787
                    m.box((x,h-.649,.026),(.668,.907,.572),'shadow')
                    m.span((x,h-1.286,.18),(x,h-.27,.703),.259,.216,'stone')
                    m.box((x,h-.353,.476),(.407,.227,.69),'ivory')
                m.box((0,h-.136,.28),(8.009,.295,1.137),'stone')
                m.box((0,h+.033,.312),(8.012,.086,1.215),'lead')
                for i in range(6):
                    x=(i-2.5)*1.333
                    m.box((x,h+.628,.463),(.812,1.199,.656),'shadow')
                    m.box((x,h+1.236,.473),(.896,.193,.781),'stone')
                    m.box((x,h+1.386,.461),(.919,.133,.821),'moss')
                    m.box((x,h+.789,.794),(.091,.549,.049),'black')
        for x in (-3.561,3.561):
            m.box((x,h-6.261,.537),(1.17,.302,.802),'stone')
            m.box((x,h-6.467,.427),(1.023,.131,.641),'moss')
            m.pipe((x-.394,1.413,.694),(x-.394,h+.114,.694),.109,'copper',6)
            for y in (1.479,2.773,6.216,7.372,8.739,10.223,h-1.01):
                m.pipe((x-.394,y,.694),(x-.394,y+.104,.694),.131,'lead',6)
            m.pipe((x-.394,1.436,.691),(x-.394,1.021,1.011),.111,'copper',6)
            if high:
                fleche(m,x,h+.126,.011,.634,4.964,'stone',7)
        if not high:
            # One roofed watch-walk behind the crenellations.
            for x in (-3.146,-1.573,0,1.573,3.146):
                m.box((x,h+1.414,-1.474),(.171,2.862,.188),'wood')
                m.box((x,h+1.414,-3.891),(.171,2.862,.188),'wood')
                for sign in (-1,1):
                    m.span((x,h+1.83,-1.467),(x+sign*.737,h+2.831,-1.469),.137,.128,'wood')
            m.box((0,h+2.751,-1.466),(8,.277,.239),'wood')
            for i in range(3):
                x=(i-1)*2.667
                m.face([(x-1.334,h+2.662,-.995),(x+1.334,h+2.662,-.995),
                        (x+1.334,h+5.774,-2.735),(x-1.334,h+5.774,-2.735)],'slate')
                m.face([(x+1.334,h+2.662,-4.521),(x-1.334,h+2.662,-4.521),
                        (x-1.334,h+5.774,-2.735),(x+1.334,h+5.774,-2.735)],'slate')
            m.box((0,h+5.738,-2.735),(8,.218,.204),'lead')
    return m


def sentinel():
    """The return below the outer flying rib, carried down to the undercroft."""
    m=Ashlar()
    m.lathe(0,0,[(-31.422,2.733,''),(.879,2.533,''),
           (2.281,2.259,''),(7.111,2.259,''),(7.582,2.184,''),
           (13.644,2.184,''),(14.218,2.353,''),(16.241,2.419,'')])
    for i in range(8):
        with m.at(0,0,0,tau*(i+.5)/8):
            m.box((0,5.871,2.379),(.527,16.554,.627))
            m.box((0,13.987,2.371),(.694,.728,.691))
    return m


def beacon(side):
    m=Patina()
    for y,r in ((.571,2.637),(2.136,2.422),(7.048,2.537),(12.817,2.399),(15.759,2.583)):
        m.lathe(0,0,[(y,r,'moss'),(y+.128,r+.168,'stone'),
            (y+.234,r+.211,'ivory'),(y+.316,r+.013,'shadow')],caps=False)
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            if i in (0,1,2,6,7):
                window(m,0,3.019,2.099,.418,3.023,'black',1)
                window(m,0,8.207,2.021,.566,3.717,'moon' if i%2 else 'red',2)
                for x in (-.533,.533):
                    m.span((x,13.802,2.091),(x,15.731,2.477),.276,.327,'stone')
            m.box((0,15.132,2.291),(1.422,.394,.337),'moss')
        with m.at(0,0,0,tau*(i+.5)/8):
            m.lathe(0,2.711,[(2.191,.221,'shadow'),(2.598,.229,'stone'),
                   (2.742,.194,'ivory'),(6.822,.151,'stone'),(7.127,.211,'ivory'),
                   (7.371,.188,'shadow'),(13.517,.117,'stone'),(13.681,.214,'ivory')],7)
            fleche(m,0,14.116,2.669,.449,4.117,'stone',7)
    m.lathe(0,0,[(15.916,2.494,'shadow'),(16.214,2.773,'stone'),
        (16.337,2.937,'ivory'),(16.583,2.763,'copper')])
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            m.arch(0,16.476,.647,18.644,19.877,[(0,1.596,'shadow'),(0,2.022,'stone'),
                   (.153,2.086,'ivory'),(.277,2.046,'stone'),(.281,1.567,'moss')],5)
            m.box((0,19.968,1.807),(1.767,.576,.716),'stone')
            m.box((0,17.114,2.216),(1.935,.134,.159),'copper')
            for j in range(4):
                m.box(((j-1.5)*.436,16.812,2.213),(.063,.756,.086),'iron')
        with m.at(0,0,0,tau*(i+.5)/8):
            m.lathe(0,1.982,[(16.499,.328,'stone'),(16.781,.387,'ivory'),
                   (16.961,.236,'shadow'),(18.427,.184,'stone'),(18.629,.302,'ivory'),
                   (19.837,.274,'stone')],6)
    if side>0:
        m.lathe(0,0,[(16.593,.701,'iron'),(17.363,.588,'copper'),
            (17.712,1.19,'lead'),(18.116,.943,'ember'),
            (18.473,.446,'amber'),(18.974,.137,'red'),(19.316,.012,'ember')],8)
        m.lathe(0,0,[(20.018,2.296,'moss'),(20.335,2.481,'stone'),
                  (20.507,2.358,'lead'),(21.118,1.978,'copper'),
                  (22.141,1.416,'copper'),(22.511,.709,'gold')])
        fleche(m,0,22.367,0,.953,4.721,'lead',6)
        for i in range(6):
            with m.at(0,0,0,tau*i/6):
                fleche(m,0,20.238,2.063,.341,3.761,'stone',6)
    else:
        m.lathe(0,0,[(19.816,1.927,'stone'),(20.238,2.551,'ivory'),
                (20.393,2.774,'lead')])
        fleche(m,0,20.323,0,2.943,13.541)
        for i in range(4):
            with m.at(0,0,0,tau*i/4):
                fleche(m,0,19.417,2.368,.761,5.736,'lead',6)
    return m
