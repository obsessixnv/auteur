"""Leadwork of the winter gallery and the short belvederes over the Long Walk."""

from math import atan2, cos, degrees, hypot, radians, sin
from random import Random

from . import pont
from .mason import along, block, cap, group, line, piece, radial, turn


def finial(at, scale=1):
    """The keeper's pin. A fork cradles a single brass seed."""
    return group(at, [
        turn("iron", (0,0,0), [(.143,-.203),(.134,.084),(.084,.141),(.04,.31),
                                (.046,.57),(.076,.638),(.038,.702),(.012,1.171)], 7),
        turn("gilt",(0,.363,0),[(.045,-.153),(.106,-.073),(.101,.008),
                                 (.051,.124),(.018,.169)],8),
        line("copper",(0,.017,0),[(.08,0,0),(.168,.146,0),(.145,.259,0),(.188,.311,0)],
             .034,sides=5,end_radius=.014,repeat=radial(4)),
    ], scale=scale)


def fleche(at, radius, height, courses):
    # The visible tail of each course kicks out over the one below.
    # A scalloped hip seam covers the joint between neighbouring slopes.
    def shoulder(u):
        return radius*(.788*(1-u)+.177*(1-u)**7+.035)

    profile=[]
    lip=.018*radius
    for i in range(courses):
        u=i/courses
        v=(i+1)/courses
        profile.extend([(shoulder(u)+lip,u*height),
                        (shoulder(v)-lip,v*height-.012)])
    hip=[(shoulder(i/8)+lip,height*i/8,0) for i in range(9)]
    parts=[
        turn("lapis",(0,0,0),profile,8,smooth=False),
        turn("copper",(0,0,0),[(radius*.986,-.116),(radius*1.019,-.044),
                                (radius*1.026,.016),(radius*.967,.052)],8,smooth=False),
        line("iron",(0,0,0),hip,.052,6,end_radius=.023,repeat=radial(8)),
        turn("gilt",(0,0,0),[(shoulder(.742)+.029,height*.742),
                              (shoulder(.76)+.017,height*.76)],8,smooth=False),
        finial((0,height,0),min(1,radius*.61)),
    ]
    for u in (.115,.392,.617):
        parts.append(turn("copper",(shoulder(u)+.027,height*u,0),
                          [(.074,-.068),(.084,-.027),(.052,.073),(.01,.119)],
                          6,repeat=radial(8)))
    return group(at,parts,22.5)


def pinnacle(at, scale):
    return group(at,[
        turn("nosing",(0,0,0),[(.16,-.127),(.196,.246),(.159,.321),(.155,.645),
                                (.217,.703),(.212,.787)],6,smooth=False),
        turn("basalt",(0,0,0),[(.22,.771),(.139,1.019),(.04,1.653)],6,smooth=False),
        finial((0,1.584,0),.427)
    ],scale=scale)


def lamp(width, height, front, glow):
    """A pair of narrow lancets under a single pointed drip mould."""
    r=width*.5
    h=height-width*.786
    contour=[(-r,0), (r,0), (r,h), (.812*r,h+.528*r),
             (0,height), (-.812*r,h+.528*r), (-r,h)]
    reveal=front+.058
    parts=[
        piece("panel",glow,(0,0,front+.012),points=contour,depth=.038),
        line("nosing",(0,0,reveal),[(x,y,0) for x,y in contour[1:]+contour[:1]],.062,6),
        block("calcite",(0,-.061,front+.025),(width+.219,.147,.311),.018),
        block("iron",(0,h*.5,reveal),(.049,h,.063)),
    ]
    for side in (-1,1):
        parts.append(line("iron",(0,h,reveal),
                          [(0,0,0),(.126*r*side,.433*r,0),(.483*r*side,.871*r,0),
                           (.841*r*side,.388*r,0),(.947*r*side,-.061*r,0)],.028,5))
    for f in (.35,.73):
        parts.append(block("iron",(0,h*f,reveal),(width-.07,.043,.066)))
    return parts


def belfry(at, radius, height, spire, lit, needle, detailed=False):
    tangent=radius*cos(radians(22.5))
    corner=radius*sin(radians(22.5))
    drum=[
        turn("calcite" if detailed else "courses",(0,0,0),[(radius*.962,-.106),(radius*1.079,-.027),
                                (radius*1.052,.094),(radius,.158),(radius,height-.224),
                                (radius*1.063,height-.124)],8,rotate=(0,22.5,0),smooth=False),
        turn("calcite",(0,height,0),[(radius*1.005,-.221),(radius*1.093,-.126),
                                       (radius*1.102,-.043)],8,rotate=(0,22.5,0),smooth=False),
        fleche((0,height+.033,0),radius*1.157,spire,15),
    ]
    uprights=[
        turn("nosing",(corner,-.204,tangent),[(.036,-.236),(.151,-.049),(.155,.204),
                    (.102,.315),(.1,height-.126),(.166,height-.037),(.173,height+.062)],
             7,smooth=False),
        block("plinth",(corner,height-.373,tangent),(.23,.36,.33),.028),
        pinnacle((corner*1.134,height-.106,tangent*1.134),needle)
    ]
    drum.append(group((0,0,0),uprights,repeat=radial(8)))
    if detailed:
        drum.append(pont.sill(corner,tangent,height))
    for k in range(8):
        glass="sconce" if k in lit else "ember" if k==3 else "shade"
        panes=lamp(corner*1.056,height-.771,tangent,glass)
        if detailed:
            panes += pont.ironwork(corner*1.056,height-.771,tangent)
        drum.append(group((0,.348,0),panes,k*45))
    return group(at,drum)


def stair_head(x, deck, z, radius):
    # The stair ends at the square hall. A much narrower watch chamber
    # sits within an octagonal drip skirt above the flat roof.
    edge=radius*.958
    parts=[
        turn("courses",(0,0,0),[(radius,-.198),(radius,.206),(radius*1.021,.336),
                              (radius*1.024,.415)],8,smooth=False,rotate=(0,22.5,0)),
        turn("slate",(0,0,0),[(radius*1.059,.412),(radius*.489,1.019)],
             8,smooth=False,rotate=(0,22.5,0)),
        group((0,0,0),[
            line("copper",(0,0,0),[(radius*1.067,.48,0),(radius*.464,1.055,0)],.077,6)
        ],22.5,repeat=radial(8)),
        group((0,0,0),[pinnacle((edge,.34,0),.873)],22.5,repeat=radial(8)),
        belfry((0,.913,0),radius*.432,2.127,3.319,(0,3,6,7),.711),
    ]
    return group((x,deck,z),parts)


def bridge_lamp(x,deck,z,radius):
    # The octagonal shaft stays inside the established pair of box
    # colliders. Its oriel and dripstone begin above the walkway.
    tangent=radius*cos(radians(22.5))
    corner=radius*sin(radians(22.5))
    sill=4.34
    flanks=[
        block("shade",(0,2.197,tangent),(.133,1.013,.044)),
        block("nosing",(0,1.679,tangent),(.267,.069,.175)),
        block("shade",(0,-1.56,tangent),(.143,1.303,.061)),
        turn("nosing",(corner,0,tangent),
             [(.148,-12.),(.102,.161),(.083,3.626),(.166,3.839),(.196,3.901),
              (.199,4.117)],6,smooth=False),
        line("plinth",(corner,0,tangent),[(0,3.621,0),(.089,3.97,.196),(.097,4.27,.241)],
             .081,6)
    ]
    result=[
        turn("calcite",(0,0,0),[(1.26*radius,-32-deck),(1.091*radius,-8.356),
                                 (radius,-5.447),(radius,sill-.471),(1.096*radius,sill-.326),
                                 (1.104*radius,sill-.181),(1.16*radius,sill)],8,
             smooth=False,rotate=(0,22.5,0)),
        turn("plinth",(0,-.2,0),[(radius,-.388),(radius*1.111,-.077),
                                  (radius*1.104,.138),(radius*1.09,.191)],8,
             smooth=False,rotate=(0,22.5,0)),
        group((0,0,0),flanks,repeat=radial(8)),
        pont.lamp_base(tangent),
        pont.seal(tangent),
        belfry((0,sill+.869,0),1.022*radius,2.83,4.426,(0,2,6,7),.639,detailed=True),
    ]
    # Two little lights below the walk mark the stair descending to the quay.
    for facing in (0,-45):
        result.append(group((0,-3.293,0),lamp(.267,1.293,tangent+.044,"ember"),facing))
    # Narrow drain slots in the raised neck of the lantern chamber.
    result += [
        turn("calcite",(0,sill,0),[(1.161*radius,-.061),(1.162*radius,.071),
             (1.031*radius,.19),(1.031*radius,.704),(1.088*radius,.826)],
             8,smooth=False,rotate=(0,22.5,0)),
        group((0,sill,0),[
            turn("nosing",(corner,.083,tangent*1.042),[(.158,-.007),(.109,.192),(.115,.651),
                 (.171,.747)],7,smooth=False),
            block("shade",(0,.464,tangent*1.04),(.112,.376,.053)),
            block("frost",(0,.246,tangent*1.062),(.231,.078,.164)),
        ],repeat=radial(8)),
    ]
    return group((x,deck,z),result)



def grille(length, bays):
    """A low balustrade of alternating leaf tips, backed by the existing rail."""
    pitch=length/bays
    stem=[
        turn("nosing",(0,.217,0),[(.112,-.124),(.106,.021),(.063,.074),(.057,.447),
                                  (.119,.532),(.11,.618)],6,smooth=False)
    ]
    for s in (-1,1):
        stem.append(line("plinth",(0,.465,.067),
                         [(0,-.179,0),(.171*s,.026,0),(.119*s,.192,0),(0,.269,0)],
                         .028,5))
    return [
        block("plinth",(length*.5,.087,0),(length,.292,.302),.024),
        block("nosing",(length*.5,.872,0),(length,.142,.318),.021),
        block("copper",(length*.5,.967,0),(length,.068,.296),.011),
        group((pitch*.5,0,0),stem,repeat=along(bays,pitch)),
    ]


def valance():
    """The carved fascia hangs off three oak return brackets above the steps."""
    from . import catwalk
    pitch=4.797
    u=catwalk.LANDING+.579
    width=catwalk.EAST-catwalk.LANDING
    gap=3.962
    rise=2.002
    # Keep every arch and pendant above eye level from the lower walkway.
    spring=-2.654
    parts=[
        block("plinth",(width/2-.579,-.272,.013),(width,.534,.341),.018),
        block("calcite",(width/2-.579,-.038,.052),(width,.134,.39),.015),
        group((-.579,.078,0),grille(width,26)),
        block("basalt",(2*pitch+.61,-.559,.012),(1.737,.342,.254),.022),
    ]
    for k in range(2):
        mid=pitch*(k+.5)
        parts += [
            piece("arch","nosing",(mid,spring,0),span=gap,rise=rise,thickness=.299,
                  depth=.308,stones=8,bevel=.019,joint=.01,key=.045),
            piece("haunch","courses",(mid,spring,-.063),span=gap,rise=rise,width=pitch,
                  offset=.299,depth=.141,stones=8),
            piece("arch_rail","calcite",(mid,spring,.149),span=gap,rise=rise,
                  offset=.059,radius=.052,sides=6),
            piece("arch_rail","nosing",(mid,spring,.139),span=gap,rise=rise,
                  offset=.252,radius=.069,sides=6),
        ]
    for k in range(3):
        x=pitch*k
        parts += [
            turn("iron",(x,0,0),[(.036,-3.501),(.212,-3.173),(.136,-2.962),(.271,-2.855),
                                   (.384,-2.678),(.267,-2.416),(.241,-.213),(.306,-.023)],
                 8,smooth=False),
            turn("copper",(x,0,.257),[(.047,-2.786),(.113,-2.584),(.076,-2.428),
                                        (.079,-.47),(.121,-.329),(.116,-.192)],6),
            block("calcite",(x,spring,.01),(.701,.158,.647),.022),
            turn("plinth",(x,0,.067),[(.169,-.139),(.182,.231),(.137,.784),
                                       (.197,.876),(.185,1.168)],7,smooth=False),
            pinnacle((x,1.059,.087),.761 if k==1 else .882),
        ]
    for x in (pitch*.5,pitch*1.5):
        parts += [pinnacle((x,.916,.021),.676)]
    # A returned corner carries the last bay around the outer post.
    tip=width-.579
    parts += [
        block("courses",(tip,-.328,.017),(.471,.727,.331),.031),
        block("plinth",(tip,-.176,-.352),(.387,.33,.862),.015),
        turn("basalt",(tip,.017,.024),
             [(.043,-2.631),(.182,-2.417),(.159,-2.321),(.087,-2.197),
              (.103,-.669),(.216,-.561),(.212,1.179)],7,smooth=False),
        line("iron",(tip,0,0),[(0,-2.319,0),(-.073,-1.839,0),(-.617,-.796,0),
                            (-1.234,-.645,0)],.084,6,cubic=9),
        pinnacle((tip,1.18,.023),.707)
    ]
    # The outer corner is carried back to the last oak post. Its broad
    # shoulder takes the thrust from the flying brace under the gallery.
    parts += [
        piece("panel","courses",(tip,-.417,.031),depth=.438,
              points=[(-1.28,-.022),(-1.26,-.556),(-.37,-1.676),(.185,-1.676),(.185,-.022)]),
        block("nosing",(tip-.511,-.646,.091),(1.727,.224,.474),.016),
        turn("plinth",(tip-.131,0,.098),
             [(.113,-2.671),(.252,-2.419),(.34,-2.212),(.425,-2.187),
              (.43,-2.004),(.307,-1.895),(.247,-1.039),(.433,-.829)],8,smooth=False),
        line("nosing",(tip,-.499,.258),
             [(-1.21,-.466,0),(-.663,-.594,0),(-.571,-.98,0),(-.297,-1.531,0)],.084,7),
        turn("iron",(tip-.131,0,.098),[(.417,-2.191),(.449,-2.171),(.445,-2.081),
             (.419,-2.061)],8,smooth=False),
    ]
    return group((u,catwalk.Y,catwalk.FRONT+.253),parts)


def cap_tiles(width,half,high,*,frosted=False):
    """Slates in broken bond on the south slope. The tails overlap by 55 mm."""
    rng=Random(8924)
    crystals=Random(117)
    incline=atan2(high,half)
    rows=17
    cols=round(width/.291)
    pitch=width/cols
    run=hypot(half,high)/rows
    parts=[]
    for row in range(rows):
        shift=.5*(row%2)
        for col in range(cols+int(row%2)):
            lo=max(0,(col-shift)*pitch)
            hi=min(width,(col+1-shift)*pitch)
            x=(lo+hi-width)/2
            d=run*(row+.5)+rng.uniform(-.011,.011)
            a=rng.uniform(.123,.133)
            y=high-d*sin(incline)+a*cos(incline)
            z=d*cos(incline)+a*sin(incline)
            m="shade" if rng.random()<.029 else "lapis"
            tile=block(m,(x,y,z),(hi-lo-.008,.029,run+.055),
                       rotate=(degrees(incline)-rng.uniform(1.7,5.1),0,rng.uniform(14.5,19.5)))
            parts.append(pont.frost(tile,crystals) if frosted else tile)
    for i in range(5):
        x=(width-.29)*(i-2)/4
        parts.append(line("copper",(x,0,0),[(0,high+.232,0),(0,.18,half+.116),(0,.03,half+.16)],
                          .081,6))
    parts += [
        block("copper",(0,.036,half+.146),(width,.114,.152),.018),
        block("plinth",(0,high+.143,0),(width,.245,.391),.022),
        block("copper",(0,high+.296,0),(width,.103,.288),.013),
        group((-width/2+.189,high+.319,0),[
            turn("iron",(0,0,0),[(.042,0),(.051,.166),(.071,.274),(.021,.492)],6),
        ],repeat=along(32,(width-.378)/31)),
    ]
    return parts



def bridge_tower(x,z,radius,top,lantern):
    """The return brackets rest on spurs beyond the south parapet."""
    angle=22.5
    parts=[
        turn("calcite",(0,0,0),[(1.238*radius,-.284),(1.262*radius,.429),
                       (radius,.83),(radius,top-.394),(1.117*radius,top-.163),
                       (1.186*radius,top)],8,rotate=(0,angle,0),smooth=False),
        turn("nosing",(0,0,0),[(1.242*radius,.482),(1.176*radius,.626),
              (1.271*radius,.731),(1.271*radius,.822)],8,rotate=(0,angle,0),smooth=False),
        block("plinth",(0,.38,-.367),(1.419*radius,.811,1.08),.043),
        turn("nosing",(0,0,-.139),[(.127,-1.286),(.174,-1.191),(.883*radius,-.723),
                                    (1.318*radius,-.369),(1.306*radius,-.238)],8,
             rotate=(0,angle,0),smooth=False),
        block("plinth",(0,-.461,-.442),(radius*1.786,.503,1.112),.031),
        group((0,0,0),[
            turn("nosing",(0,.831,radius),[(.11,-.023),(.081,.24),(.068,top-1.11),
                 (.128,top-.94),(.112,top-.701)],6,smooth=False)
        ],22.5,repeat=radial(8)),
    ]
    if lantern:
        parts.append(belfry((0,top-.067,0),radius*1.126,2.394,3.407,(0,1,7),.473,detailed=True))
    else:
        face=radius*cos(radians(angle))
        parts += [
            fleche((0,top+.035,0),1.236*radius,2.597,10),
            turn("nosing",(0,top,0),[(1.136*radius,-.188),(1.24*radius,-.135),
                 (1.219*radius,-.039)],8,rotate=(0,angle,0),smooth=False),
            group((0,top-1.773,0),[
                piece("panel","shade",(0,0,face+.007),depth=.029,
                      points=[(-.059,0),(.059,0),(.059,.884),(0,1.076),(-.059,.884)]),
                block("nosing",(0,-.053,face+.028),(.223,.092,.139)),
                block("frost",(0,.004,face+.043),(.172,.027,.107)),
            ],repeat=radial(8)),
        ]
    return group((x,5.138,z),parts)


def braces():
    from . import catwalk
    a=catwalk.LANDING+.579
    end=catwalk.FRONT+.253
    # The first ties bed into the long posts. The last lands higher up,
    # inside the ring around the outer corbel.
    spans=[(24.068,-14.324,a,8.961), (27.142,-12.493,a+4.797,8.961),
           (32.334,-12.493,catwalk.EAST-.131,9.593)]
    parts=[
        bridge_tower(*spans[1][:2],.456,2.908,True),
        bridge_tower(*spans[2][:2],.462,5.536,False),
    ]
    for x,z,b,pin in spans:
        length=hypot(b-x,end-z)
        angle=degrees(atan2(z-end,b-x))
        staff=[
            line("nosing",(0,0,0),
                 [(0,8.073,0),(.18*length,8.392,0),(.584*length,9.264,0),
                  (length,9.971,0)],.167,6),
            line("frost",(0,0,0),
                 [(0,8.229,0),(.18*length,8.564,0),(.584*length,9.441,0),
                  (length,10.155,0)],.056,6),
            line("iron",(0,0,0),
                 [(0,7.636,0),(.245*length,8.346,0),(.608*length,9.217,0),
                  (length,pin,0)],.046,6,cubic=9),
        ]
        parts.append(group((x,0,z),staff,angle))
    return parts


def vestry():
    """Shorter eastern return, under the winter gallery across the chasm."""
    from . import crown
    start=15.033
    end=23.157
    width=end-start
    pitch=width/4
    mid=(start+end)*.5
    eave=7.141
    slope=2.074
    shell=[
        block("calcite",(0,2.601,0),(width,8.934,1.027),.056),
        block("basalt",(0,-5.854,-.063),(width,9.417,.97),.033),
        block("nosing",(0,eave-.124,0),(width+.079,.229,1.422),.036),
        block("plinth",(0,3.392,0),(width,.253,1.46),.034),
        group((0,eave,-1.34),cap("slate",(0,0,0),4.199,slope,width+.196,.173),90),
        group((0,eave,-1.34),cap_tiles(width+.196,2.0995,slope,frosted=True)),
        group((0,eave,-1.34),pont.return_slates(width+.196,2.0995,slope)),
        group((0,eave,-1.34),pont.ridge_comb(width+.196,slope)),
        *pont.drip_edge(width,eave),
        *pont.clerestory(width,eave),
    ]
    for side in (-1,1):
        shell.append(piece("panel","courses",(side*(width/2-.123),eave-.084,-1.34),
                           points=[(-2.01,-.014),(2.01,-.014),(0,2.016)],
                           depth=.236,rotate=(0,90,0)))
    for i in range(4):
        x=(i-1.5)*pitch
        shell += [
            crown.lancet((x,3.866,.547),i,.681,True),
            block("shade",(x,1.276,.503),(.24,1.038,.064)),
        ]
    for i in range(5):
        x=(i-2)*pitch
        shell += [
            block("plinth",(x,.077,.627),(.463,13.269,.732),.036),
            block("nosing",(x,3.283,.683),(.532,.172,.828),.019),
            turn("courses",(x,3.352,.932),
                 [(.164,-.119),(.142,.147),(.1,.294),(.087,3.03),(.194,3.172),
                  (.167,3.347)],7,smooth=False),
            pinnacle((x,6.628,.932),.649),
        ]
    return group((mid,0,-12.812),shell)



def river_piers():
    """A single high crossing. The landing stands on two spreading piers."""
    from . import tailrace, winter
    deck=winter.DECK
    width=winter.PITCH
    front=width/2
    west,east=winter.FIRST,winter.LAST
    pier=east-2.31
    pitch=pier-west
    mid=(west+pier)*.5
    span=pitch-2.067
    rise=10.051
    spring=deck-rise-1.088
    # On the west bank the lift descends below deck height.
    # Set the back of the spandrel within the outer wall.
    setback=.841
    parts=[
        group((mid,spring,0),[
            piece("arch","basalt",(0,0,-.122),span=span,rise=rise,thickness=.52,
                  depth=width-.244,stones=24,bevel=0,joint=.021,key=.093),
            piece("arch","calcite",(0,0,front-.109),span=span,rise=rise,thickness=.558,
                  depth=.279,stones=24,bevel=.032,joint=.032,key=.101),
        ]),
        piece("haunch","courses",(mid,spring,setback),span=span,rise=rise,width=pitch,
              offset=.52,depth=width-.137-2*setback,stones=24),
        block("plinth",((pier+east)*.5,deck-15.532,0),
              (east-pier+.117,29.872,width-.196),.046),
    ]
    for sign in (-1,1):
        for m,r,offset in (("basalt",.091,.477),("frost",.067,.112)):
            parts.append(piece("arch_rail",m,(mid,spring,sign*front),span=span,
                               rise=rise,offset=offset,radius=r,sides=7))
        z=sign*(front-.067)+(1-sign)*setback
        for side in (-1,1):
            x=west if side<0 else pier
            cuts=(4.056,2.233,1.306,.784,.396)
            for i,h in enumerate(cuts if sign>0 else cuts[:-1]):
                u=x-side*(1.556+1.023*i)
                parts += [
                    piece("panel","shade",(u,spring+rise-h-.306,z),
                          points=[(-.128,0),(.128,0),(.128,h),(0,h+.269),(-.128,h)],
                          depth=.035),
                    block("nosing",(u,spring+rise-h-.364,z),(.43,.121,.189),.017),
                ]
    for x in (west,pier,east):
        setback=.841 if x==west else 0
        parts.append(group((x,0,0),[
            block("plinth",(0,deck-15.532,setback),(2.067,29.872,width-.153-2*setback),.064),
            turn("basalt",(0,0,front),[(.937,-25.2),(.79,-4.711),
                                        (.692,.152),(.512,deck-.841)],8,smooth=False),
            turn("courses",(0,0,front),[(.693,deck-1.32),(.764,deck-1.173),
                                        (.772,deck-.914),(.709,deck-.651)],8),
            block("nosing",(0,deck-.584,front),(.979,.173,1.235),.029),
        ]))
    # Keep fifty entries below the walk. The two coping runs follow this
    # group and their exact wear pattern is seeded by their item numbers.
    length=east-winter.E
    parts += [
        block("nosing",((east+winter.E)/2,deck-.532,0),(length,.673,width+.081),.029),
        block("courses",((east+west)*.5,deck-.614,front), (east-west,.447,.443),.037),
        tailrace.lower_gate(),
        tailrace.cordons(),
    ]
    return parts



def stair_arcade(width, depth):
    """Two diagonal river piers fan into the square landing above the stairs."""
    # Keep the entire footing outside the vault beneath the Long Walk.
    ux=width/2-1.23
    vz=depth/2-1.285
    arm=hypot(ux,vz)
    axis=-degrees(atan2(vz,ux))
    span=2*arm-1.626
    rise=5.313
    spring=-7.045
    arc=[
        piece("arch","courses",(0,spring,0),span=span,rise=rise,thickness=.584,
              stones=13,depth=1.708,key=.073,joint=.021,bevel=.034),
        piece("haunch","plinth",(0,spring,0),span=span,rise=rise,width=2*arm,
              offset=.584,depth=1.471,stones=13),
    ]
    for sign in (-1,1):
        arc += [
            piece("arch_rail","nosing",(0,spring,.859*sign),span=span,rise=rise,
                  offset=.237,radius=.109,sides=7),
            # The pier spreads toward bedrock. Its shorter vertical flutes
            # reach the impost, catching the last reflected light on the river.
            line("plinth",(sign*arm,0,0),
                 [(sign*1.18,-39.16,0),(sign*1.175,-18.547,0),(sign*.647,-13.251,0),
                  (sign*.037,-9.984,0),(0,-8.254,0)],1.158,8,end_radius=.672),
            turn("plinth",(sign*arm,0,0),
                 [(.706,-8.482),(.831,-7.497),(1.093,-7.211),(1.037,-6.978),
                  (.671,-6.547),(.774,-2.496),(1.174,-1.593)],
                 8,smooth=False),
            turn("courses",(sign*arm,-7.324,0),
                 [(1.089,-.134),(1.157,.054),(1.169,.242),(1.021,.39)],8,smooth=False),
        ]
        for flank in (-1,1):
            arc.append(line("courses",(sign*arm,0,0),
                            [(sign*1.117,-18.066,flank*.782),
                             (sign*.645,-13.233,flank*.742),
                             (sign*.037,-9.982,flank*.712),
                             (0,-7.36,flank*.823)],.164,7,end_radius=.107))
    deck=[
        block("plinth",(0,-1.237,0),(width,1.008,depth),.041),
        block("nosing",(0,-.897,0),(width+.329,.321,depth+.34),.043),
        group((0,0,0),arc,axis),
    ]
    # A shorter spring on the west carries the last arch of the high viaduct.
    # This leaves the deep valley open below the two sets of archivolts.
    d=.232
    x=-width/2
    deck += [
        block("courses",(x,-7.19,d),(2.34,.426,5.123),.047),
        block("plinth",(x+.47,-4.071,d),(1.347,5.841,4.608),.039),
        turn("basalt",(x,-7.082,d+2.282),[(.045,-1.138),(.34,-.617),(.401,.028),
                                           (.299,5.811),(.39,6.42),(.468,6.921)],
             8,smooth=False),
    ]
    for k in (-1,1):
        # The back and front offsets differ. Both land exactly on the same drum.
        z=d+1.849*k
        deck += [
            line("plinth",(0,0,0),[(-ux,-10.841,-vz),(x+.446,-8.644,.522*z-.478*vz),
                 (x,-7.491,z)],.461,8),
            line("courses",(0,0,0),[(-ux,-12.137,-vz),(x+.764,-10.03,.236*z-.764*vz),
                 (x-.119,-8.781,.743*z-.257*vz),(x-.137,-7.369,z)],
                 .223,6,cubic=9),
        ]
        for sign in (-1,1):
            # Two sets of fan ribs support the opposite corners.
            seat=(ux*sign,-6.729,vz*sign)
            end=(sign*(ux-.619) if k>0 else -sign*ux,-1.635,
                 -sign*vz if k>0 else sign*(vz-.377))
            deck += [line("courses",(0,0,0),[seat,(seat[0],-3.601,seat[2]),
                     (end[0],-2.283,end[2]),end],.387,7,cubic=9)]
    return deck
