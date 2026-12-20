"""The high lantern and the openwork of the winter gallery."""

from math import atan2, cos, degrees, hypot, radians, sin

from .mason import along, block, group, line, piece, radial, turn


def roof(at, radius, height, courses):
    """Slate kicks out at the eaves. Hoarfrost lies on the upturned seams."""
    from .towerwork import finial
    def hip(t):
        return radius*(.75*(1-t)+.205*(1-t)**6+.045)
    tiles = []
    for k in range(courses):
        a,b = k/courses, (k+1)/courses
        tiles.extend([(hip(a)+.017, a*height),
                      (hip(b)-.014, b*height-.009)])
    seam = [(hip(i/10)+.021, i*height/10, 0) for i in range(11)]
    ridge = [
        turn("lapis", (0,0,0), tiles, 8, smooth=False),
        turn("copper", (0,0,0), [(radius-.048,-.11),(radius+.06,-.043),
             (radius+.059,.005),(radius-.007,.045)], 8, smooth=False),
        turn("frost", (0,0,0), [(radius+.055,-.007),(radius+.061,.012),
             (radius-.055,.051)], 8, smooth=False),
        line("copper", (0,0,0), seam, .048, 6, end_radius=.021, repeat=radial(8)),
        line("frost", (.027,0,0), seam, .021, 5, end_radius=.011, repeat=radial(8)),
        turn("gilt", (0,0,0), [(hip(.773)+.029,height*.773),
             (hip(.806)+.023,height*.806)], 8, smooth=False),
        finial((0,height-.051,0), min(.79,radius*.782)),
    ]
    for t in (.12,.407,.621):
        ridge.append(turn("copper", (hip(t)+.031,height*t,0),
                     [(.048,-.067),(.067,-.022),(.056,.076),(.012,.148)],
                     6, repeat=radial(8)))
    return group(at,ridge,22.5)


def lancet(glass, front):
    # A fork of cast lead holds the two panes. The small light in its
    # head sits directly behind the brass ring at the fork.
    h, r = 1.459, .249
    shape = [(-r,0),(r,0),(r,h),(.203,h+.181),(.137,h+.292),
             (0,h+.47),(-.137,h+.292),(-.203,h+.181),(-r,h)]
    parts = [
        piece("panel",glass,(0,0,.019), points=shape,depth=.042),
        line("courses",(0,0,.058),[(x,y,0)for x,y in shape[1:]+shape[:1]],.062,6),
        block("nosing",(0,-.041,.051),(.747,.134,.319),.017),
        block("frost",(0,.026,.13),(.701,.029,.173),.007),
        block("iron",(0,.732,.069),(.039,1.494,.069)),
        block("iron",(0,.462,.072),(.524,.034,.047),repeat=along(2,y=.573)),
        line("gilt",(0,h+.233,.078),[(.084*cos(radians(k*45)),.098*sin(radians(k*45)),0)
             for k in range(9)],.016,5),
        turn("nosing",(0,-.183,.067),[(.039,-.126),(.095,-.074),(.116,.114)],7),
    ]
    for s in (-1,1):
        parts += [
            line("iron",(0,h,.067),[(0,-.064,0),(.063*s,.105,0),
                 (.134*s,.168,0),(.221*s,.043,0)],.024,6),
            line("iron",(0,.069,.069),[(0,0,0),(.228*s,.393,0),
                 (0,.669,0),(.228*s,.966,0),(0,1.365,0)],.013,5),
            line("iron",(0,h,.068),[(.029*s,.424,0),(.087*s,.284,0),
                 (.134*s,.168,0)],.019,5),
            line("frost",(0,h,.132),[(s*.318,-.09,0),(s*.302,.104,0),
                 (s*.241,.267,0),(s*.097,.474,0),(0,.569,0)],.036,6),
            turn("copper",(s*.312,-.024,.086),[(.041,0),(.028,.073),
                 (.027,h-.076),(.044,h-.045),(.043,h+.031)],6),
        ]
    return group((0,.367,front),parts)


def chamber(at):
    # The octagon is drawn in above the stair drum. The long corbels
    # touch their own caps and carry the alternating pairs of pinnacles.
    from .towerwork import pinnacle
    radius = 1.288
    face = radius*cos(radians(22.5))
    hip = radius*sin(radians(22.5))
    tower = [
        turn("courses",(0,0,0),[(1.614,-.157),(1.602,-.062),(1.397,.127),
              (1.318,.239),(radius,.291),(radius,2.284),(1.367,2.481),
              (1.408,2.592)],8,smooth=False,rotate=(0,22.5,0)),
        turn("calcite",(0,0,0),[(1.327,.158),(1.407,.204),(1.392,.261),
              (1.341,.298)],8,smooth=False,rotate=(0,22.5,0)),
        turn("nosing",(0,0,0),[(1.377,2.496),(1.464,2.583),
              (1.436,2.699)],8,smooth=False,rotate=(0,22.5,0)),
        roof((0,2.747,0),1.481,3.988,21),
    ]
    for k in range(8):
        glass = "sconce" if k in (0,2,6,7) else "ember" if k in (1,3) else "shade"
        size = 1.066 if k%2 else .558
        tower.append(group((0,0,0),[
            lancet(glass,face) if k!=1 else
            block("calcite",(.071,1.389,face+.032),(.593,2.426,.299),.061),
            turn("plinth",(hip,0,face),[(.174,.043),(.168,.321),(.13,.408),
                 (.122,2.094),(.171,2.327),(.186,2.521)],7,smooth=False),
            turn("calcite",(hip+.028,0,face+.081),[(.076,.206),(.062,.371),
                 (.049,2.107),(.097,2.262),(.093,2.412)],6),
            block("nosing",(hip+.045,2.483,face+.086),(.366,.244,.421),.027),
            pinnacle((hip+.093,2.556,face+.189),size),
        ],k*45))
    return group(at,tower)


def needle(radius, base):
    """A blind turret rises between the two arches."""
    return group((0,base,0),[
        turn("calcite",(0,0,0),[(radius,-.198),(radius+.054,.013),
              (radius,.157),(radius,.529),(radius+.064,.659),
              (radius+.069,.718)],8,smooth=False,rotate=(0,22.5,0)),
        turn("copper",(0,.164,0),[(radius,-.037),(radius+.03,-.014),
              (radius+.029,.01),(radius,.027)],8,rotate=(0,22.5,0)),
        roof((0,.779,0),radius+.087,1.917,12),
        group((0,0,0),[
            turn("nosing",(radius,0,0),[(.084,-.064),(.053,.169),(.046,.556),
                 (.071,.67),(.066,.859),(.014,1.212)],6,smooth=False),
        ],22.5,repeat=radial(8)),
    ])


def keeper(radius, base):
    """A small lantern on an existing bridge spur, with leaded wind screens."""
    height, spire = 1.827, 2.21
    shoulder = radius*.924
    tangent = shoulder*cos(radians(22.5))
    corner = shoulder*sin(radians(22.5))
    parts = [
        turn("courses",(0,0,0),[(radius,-.198),(shoulder,.072),
              (shoulder,height-.167),(shoulder+.056,height-.097)],8,
             smooth=False,rotate=(0,22.5,0)),
        turn("nosing",(0,0,0),[(shoulder+.018,height-.127),
              (shoulder+.084,height-.082),(shoulder+.069,height-.026)],
             8,smooth=False,rotate=(0,22.5,0)),
        roof((0,height+.029,0),shoulder+.116,spire,12),
    ]
    for i in range(8):
        hot = "sconce" if i in (0,4,7) else "shade"
        h = height-.766
        glass = [
            piece("panel",hot,(0,.216,tangent+.009),depth=.024,points=[
                (-.091,0),(.091,0),(.091,h),(.062,h+.17),(0,h+.271),
                (-.062,h+.17),(-.091,h)]),
            line("plinth",(0,.211,tangent+.035),[(-.107,0,0),(-.107,h,0),
                 (0,h+.327,0),(.107,h,0),(.107,0,0)],.033,5),
            block("iron",(0,h*.5+.214,tangent+.041),(.026,h+.027,.047)),
            block("iron",(0,h*.6+.214,tangent+.041),(.206,.028,.052)),
            block("nosing",(0,.174,tangent+.051),(.243,.071,.172),.012),
        ]
        # Leave the panel facing the gallery solid to take its thrust.
        if i==6:
            glass = [block("nosing",(0,.413,tangent+.03),
                          (.264,.891,.138),.027)]
        glass.append(turn("courses",(corner,0,tangent),[(.079,-.11),(.066,.291),
                     (.051,h+.34),(.088,height-.07),(.086,height+.105),
                     (.055,height+.361),(.01,height+.72)],6,smooth=False))
        parts.append(group((0,0,0),glass,45*i))
    return group((0,base,0),parts)


def bow(start, stop, drop, bays):
    """Two slender, descending arches between the buttresses."""
    from .towerwork import pinnacle
    x,y,z,a = start
    u,v,w,b = stop
    axis = hypot(u-x,z-w)
    span = axis-a-b
    rise = (v-y)/axis
    tilt = degrees(atan2(rise,1))
    angle = degrees(atan2(z-w,u-x))
    long = hypot(span,span*rise)
    mid = a+span*.5
    r = span*.5
    material = [
        block("courses",(mid,mid*rise,0),(long+.17,.195,.339),.018,rotate=(0,0,tilt)),
        block("calcite",(mid,mid*rise+.124,0),(long+.112,.071,.386),
              .013,rotate=(0,0,tilt)),
        block("calcite",(mid,mid*rise+.746,0),(long+.18,.096,.244),
              .017,rotate=(0,0,tilt)),
        block("frost",(mid,mid*rise+.798,0),(long+.147,.046,.258),
              .011,rotate=(0,0,tilt)),
        block("calcite",(mid,mid*rise-.191,0),(.239,.481,.437),.025),
        turn("copper",(mid,mid*rise-.196,.231),
              [(.087,-.103),(.119,.006),(.071,.061),(.035,.104)],
              7,rotate=(90,0,0)),
    ]
    for sign in (-1,1):
        foot = mid+sign*r
        h = foot*rise
        curve = [(mid+j*r*sign,(mid+j*r*sign)*rise-k*drop,0)
                 for j,k in ((1.02,1.1),(1,.351),(.297,.094),(0,.078))]
        material += [
            line("calcite",(0,-.116,0),curve,.149,8,cubic=9),
            line("nosing",(0,-.149,.123),curve,.049,6,cubic=9),
            line("plinth",(0,-.149,-.123),curve,.044,6,cubic=9),
            line("frost",(0,.017,.041),curve,.032,5,cubic=9),
            line("copper",(0,-.228,.075),curve,.031,5,cubic=9),
            turn("courses",(foot,h,0),[(.112,-drop-.451),(.153,-drop-.184),
                 (.246,-drop-.084),(.24,-drop+.047),(.202,-drop+.236),
                 (.182,.153),(.243,.268),(.174,.333),(.12,.794)],7,smooth=False),
            pinnacle((foot,h+.779,0),.532),
        ]
    pitch = span/bays
    for i in range(bays):
        x0 = a+pitch*i
        h0 = x0*rise
        material.append(turn("courses",(x0,h0,0),[(.098,.097),(.087,.201),
            (.046,.268),(.048,.518),(.079,.611),(.088,.731)],7,smooth=False))
        if i and i%4==0:
            material.append(pinnacle((x0,h0+.783,.069),.411))
        for s in (-1,1):
            material.append(line("plinth",(x0+(1-s)*pitch*.5,h0+(1-s)*rise*pitch*.5,.014),
                [(0,.332,0),(.065*s,.492,0),(.061*s,.598,0),
                 (pitch*.5*s,.711+rise*pitch*.5*s,0)],.031,5,cubic=4))
    return group((x,y,z),material,angle)


def flying():
    a = (24.068,13.466,-14.324,1.352)
    b = (27.142,12.648,-12.493,.342)
    c = (32.334,11.287,-12.493,.444)
    return [bow(a,b,1.393,5), bow(b,c,1.889,11)]
