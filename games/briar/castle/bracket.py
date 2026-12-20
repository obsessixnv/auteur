"""A thorn of black iron with a lamp like a caged winter pear.

All the lights remain on their original marks in the gallery. The two
hangers share a pattern but the little spurs were drawn out by hand.
"""

from math import cos, sin, tau

from .carving import leaf
from .mason import block, group, line, piece, radial, turn


DROP = 1.363


def glass():
    body = [
        turn("iron",(0,0,0),[(.017,-.168),(.032,-.137),(.021,-.11),(.061,-.092),
             (.059,-.074),(.048,-.063),(.102,-.043),(.136,-.03),(.13,.01)],18),
        turn("gilt",(0,0,0),[(.037,-.107),(.05,-.098),(.048,-.082)],12),
        turn("sconce",(0,0,0),[(.099,-.007),(.146,.041),(.168,.098),(.171,.176),
             (.151,.25),(.119,.319),(.076,.365),(.027,.414)],16),
        turn("copper",(0,0,0),[(.11,-.017),(.142,-.013),(.148,.003),(.14,.016)],20),
        turn("iron",(0,0,0),[(.095,.585),(.109,.607),(.101,.624),(.063,.631),
             (.058,.681),(.048,.697),(.018,.724)],18),
        turn("gilt",(0,0,0),[(.079,.633),(.088,.638),(.065,.653)],16),
        line("iron",(0,0,0),[(.102,-.026,0),(.221,.022,0),(.259,.139,0),
             (.205,.25,0),(.123,.417,0),(.137,.579,0),(.065,.641,0)],
             .012,6,cubic=9,end_radius=.008,repeat=radial(12)),
        line("copper",(0,0,0),[(.17,.348,0),(.143,.436,.034),
             (.147,.481,.024),(.115,.533,.046)],.006,5,cubic=6,repeat=radial(12)),
    ]
    for y,r,t,m in ((.046,.187,.008,"copper"),(.127,.218,.012,"iron"),
                    (.229,.218,.008,"gilt"),(.383,.156,.009,"iron"),
                    (.532,.123,.009,"iron"),(.61,.104,.01,"copper")):
        body.append(piece("rim",m,(0,y,0),orbit=r,radius=t,segments=24,
                          sides=6,rotate=(90,0,0)))
    # Alternating links catch the last eye of the basket and the crook.
    for i in range(6):
        loop = [(0,.061*cos(j*tau/16),.037*sin(j*tau/16)) for j in range(16)]
        body.append(line("iron",(0,.749+.103*i,0),loop,.012,6,closed=True,
                         rotate=(0,90*(i%2),0)))
    return group((0,0,DROP),body)


def thorn(j):
    """The upper thorn is doubled back over itself and carries the chain."""
    a = [
        line("iron",(0,0,0),[(0,1.08,.089),(0,1.106,.394),(0,1.404,.863),
             (0,1.332,1.288),(0,1.305,1.443),(0,1.372,1.552),(0,1.485,1.503)],
             .034,8,cubic=10,end_radius=.014),
        line("iron",(0,0,0),[(0,.437,.056),(0,1.072,.236),(0,1.174,.684),
             (0,1.244,1.103),(0,1.269,1.244),(0,1.31,1.361),(0,1.384,1.403)],
             .029,8,cubic=12,end_radius=.017),
        line("iron",(0,0,0),[(0,1.317,1.349),(0,1.302,1.222),(0,1.537,1.266),
             (0,1.436,1.393),(0,1.359,1.491),(0,1.229,1.431),(0,1.315,1.351)],
             .017,7,cubic=8,end_radius=.012),
        line("iron",(0,0,0),[(0,.739,.205),(0,.632,.322),(0,.525,.16),(0,.604,.148),
             (0,.675,.137),(0,.67,.234),(0,.645,.223)],
             .019,7,cubic=8,end_radius=.008),
        line("iron",(0,0,0),[(0,1.221,.912),(0,1.19,.67),(0,1.078,.777),
             (0,1.133,.827),(0,1.186,.875),(0,1.179,.801),(0,1.167,.801)],
             .014,7,cubic=6,end_radius=.007),
        line("iron",(0,0,0),[(0,1.296,.781),(0,1.443,.917),(0,1.365,1.028),
             (0,1.444,1.171)],.016,6,cubic=8,end_radius=.009),
        line("copper",(0,0,0),[(0,.963,.062),(0,1.119,.126),(0,1.052,.233),
             (0,1.194,.361)],.011,7,cubic=7),
        piece("rim","iron",(0,1.033,.231),orbit=.14,radius=.016,sides=7,
              segments=20,rotate=(0,90,0)),
        piece("rim","iron",(0,1.135,.454),orbit=.088,radius=.017,sides=6,
              segments=18,rotate=(0,90,0)),
        piece("rim","gilt",(0,1.197,.636),orbit=.061,radius=.012,sides=6,
              segments=18,rotate=(0,90,0)),
    ]
    for i,(y,z,h,r) in enumerate((
            (.804,.218,.162,122),(.914,.326,.192,126),(1.024,.461,.156,76),
            (1.239,.577,.111,-61),(1.278,.719,.177,-29),(1.403,.996,.087,-57),
            (1.408,1.118,.099,-41),(1.363,1.47,.138,-74),(1.245,1.143,.127,117))):
        v = j*(1 if i%2 else -1)
        a.append(group((0,y,z),[leaf("iron",(0,0,0),h,r+v*5,.114)],-90+v*7))
    return a


def hanger(side):
    items = [
        block("courses",(0,.84,-.237),(.373,.995,.417),.044,.737),
        block("calcite",(0,1.318,-.207),(.432,.141,.477),.031),
        block("nosing",(0,.377,-.228),(.369,.174,.395),.039),
        block("iron",(0,.84,.008),(.179,.949,.116),.021),
        block("iron",(0,1.201,.018),(.25,.251,.119),.023,rotate=(0,0,45)),
        block("iron",(0,.447,.016),(.216,.216,.117),.021,rotate=(0,0,45)),
        *thorn(side),glass(),
    ]
    for s in (-1,1):
        for y in (.402,.702,1.196):
            items.append(piece("orb","copper",(s*.059,y,.068),
                               radius=.018,segments=8,latitudes=4))
    return items
