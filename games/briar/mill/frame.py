"""The fixed press bed, loaded basket, crown block and stanchions."""

from random import Random

from castle import carving, objects
from castle.mason import block, group, line, piece, radial, turn

from .stock import POST_X, POST_Z, SPACING, annulus, bolt, brace, plate


def bed():
    """The low stone drum is worn at the arris. A pair of iron races carries
    the rotating annulus. Each little roller points at the axle of the press.
    """
    base = [
        turn('basalt',(0,0,0),[(1.484,-.138),(1.605,.021),(1.645,.087),
             (1.645,.184),(1.536,.255),(1.476,.311)],24,smooth=False),
        piece('ring','plinth',(0,.203,0),inner=1.392,width=.249,depth=.121,
              stones=16,joint=.013,wear=.64,bevel=.012,rotate=(90,0,0)),
        turn('iron',(0,0,0),[(1.443,.268),(1.477,.293),(1.486,.321),
             (1.377,.342),(1.355,.412),(1.307,.433)],36),
        turn('oak',(0,.423,0),[(1.301,-.021),(1.352,.027),
             (1.352,.164),(1.166,.218)],24,smooth=False),
        annulus('copper',.378,1.321,1.464,.038),
        annulus('iron',.591,1.197,1.586,.103),
        annulus('copper',.65,1.389,1.601,.037),
        annulus('iron',.816,1.397,1.585,.042),
    ]
    ride = [
        turn('iron',(0,.739,1.486),[(.044,-.15),(.067,-.11),(.071,.064),(.055,.107)],
             12,rotate=(90,0,0)),
        turn('copper',(0,.739,1.585),[(.043,-.063),(.054,.021),(.046,.044)],
             9,smooth=False,rotate=(90,0,0)),
        bolt((0,.738,1.624),.021,material='iron'),
        block('iron',(0,.424,1.405),(.131,.268,.122),.013,.16),
        bolt((0,.433,1.466),.034,material='copper')]
    base.append(group((0,0,0),ride,repeat=radial(20)))
    base+= [
        turn('plinth',(0,.621,0),[(.498,-.103),(.574,.018),(.551,.182),
             (.463,.321),(.466,.73),(.584,.773),(.614,.851)],16,smooth=False),
        turn('copper',(SPACING,.612,0),[(.123,-.034),(.182,.021),(.173,.113),
             (.151,.145),(.153,.202)],12),
        turn('iron',(0,1.416,0),[(.611,-.053),(.749,.031),(.768,.128),
             (.811,.143)],24,smooth=False)]
    return base


def scarf(x,z,sign,level,width=.134):
    """Iron dogs close a split across each stile. Their peened ends project
    slightly past the face of the plate."""
    return [
        block('iron',(x,level,z),(.346,width,.336),.012,.21),
        bolt((x,level,z+sign*.168),.034,(90*sign,0,0),'copper'),
        bolt((x+(.174 if x>0 else -.174),level,z),.032,
             (0,0,-90 if x>0 else 90),'iron')]


def posts():
    parts = []
    rng = Random(3567)
    for sx in (-1,1):
        for sz in (-1,1):
            x,z = POST_X*sx,POST_Z*sz
            parts.extend([
                block('oak',(x,3.501,z),(.306,5.91,.307),.022,.317),
                block('iron',(x,.791,z),(.352,.643,.353),.012,.127),
                block('iron',(x,1.413,z),(.349,.597,.331),.014,.146),
                block('oak',(x,6.434,z),(.316,.453,.337),.029,.54),
                block('iron',(x,6.474,z),(.339,.108,.334),.013,.217),
                block('copper',(x,6.671,z),(.303,.086,.326),.022,.13),
                turn('iron',(x,6.71,z),[(.141,-.024),(.146,.016),(.111,.077),
                     (.097,.142),(.119,.176),(.063,.194)],9,smooth=False),
                carving.pear((x,6.881,z),'copper',.236,sides=8),
            ])
            for level,width in ((1.674,.117),(1.862,.069),(2.719,.136),
                                (3.364,.177),(4.632,.119),(5.456,.254),(6.178,.179)):
                parts.extend(scarf(x,z,sz,level,width))
            # Several splinters follow the grain, arrested at the dogs.
            for j in range(7):
                start = rng.uniform(1.71,4.64)
                dy = rng.uniform(.26,.819)
                dx = rng.uniform(-.109,.109)
                crack = [(0,0,0),(.004,.27*dy,.002),(-.003,.51*dy,.001),
                         (.011,.73*dy,.001),(.013,dy,0)]
                parts.append(line('shade',(x+dx,start,z+sz*.153),crack,
                                  rng.uniform(.003,.007),5,end_radius=.001))
            # A copper inset splint is tied through both faces by four nails.
            parts += [
                block('copper',(x,3.991,z+sz*.156),(.143,.952,.023),.012,.28),
                block('iron',(x,4.046,z+sz*.17),(.093,.653,.019),.008,.18),
                group((x,3.761,z+sz*.182),
                      [carving.relief('gilt',(0,0,0),.362,False)],180 if sz<0 else 0),
                block('iron',(x+sx*.156,2.832,z),(.024,1.731,.101),.011,.16),
            ]
            for level in (3.586,3.774,4.324,4.416):
                parts.append(bolt((x,level,z+sz*.182),.021,(sz*90,0,0),'iron'))
            for level in (2.126,2.542,3.151,3.592):
                parts.append(bolt((x+sx*.165,level,z),.024,(0,0,-90*sx),'gilt'))
    return parts


def shears():
    """The keepers' open shears, with a bright pressure mark at the pin."""
    parts = [
        plate('iron',[(-.725,.004),(-.484,.181),(.44,.181),(.722,.004),
                      (.446,-.193),(-.52,-.193)],0,.064,.017),
        bolt((0,0,.104),.066,material='gilt'),
        objects.torc('copper',(0,0,.103),.089,.013,count=18,rotate=(90,0,0)),
    ]
    for s in (-1,1):
        d=.069+s*.017
        parts += [
            objects.torc('copper',(-.426,.125*s,d),.108,.023,count=18,rotate=(90,0,0)),
            objects.torc('gilt',(-.426,.125*s,d+.016),.109,.006,count=18,rotate=(90,0,0)),
            line('copper',(-.346,.071*s,d),[(0,0,0),(.106,-.024*s,0),
                 (.154,.041*s,0),(.349,-.071*s,0)],.034,7,cubic=9),
            plate('iron',[(.004,-s*.034),(.181,-s*.025),(.508,-s*.068),
                            (.647,-s*.204),(.233,-s*.128)],d,.046),
            line('gilt',(0,0,d+.027),[(.05,-s*.059,0),(.312,-s*.071,0),
                 (.472,-s*.086,0),(.623,-s*.19,0)],.009,6,cubic=9,end_radius=.004)]
    return parts


def timber():
    parts=posts()
    # Two mortised tie beams and the bed for the great screw.
    for sign in (-1,1):
        z=POST_Z*sign
        x=POST_X*sign
        parts.extend([
            brace('oak',(-1.146,5.947,z),(1.146,5.947,z),.584,.418,.041,.44),
            brace('oak',(x,5.741,-1.046),(x,5.741,1.046),.319,.311,.024,.314),
            block('iron',(x,5.973,z),(.424,.646,.465),.038,.14),
            block('iron',(-x,5.973,z),(.424,.646,.465),.038,.14),
            block('copper',(0,5.931,z),(.531,.612,.437),.016,.12),
            group((0,5.959,z+sign*.227),shears(),180 if sign<0 else 0),
            block('iron',(x,6.266,0),(.432,.122,1.887),.017,.19),
        ])
        for sx in (-1,1):
            x=sx*POST_X
            parts += [
                brace('oak',(sx*.774,4.591,z),(sx*.147,5.737,z),.216,.196,.021,.369),
                brace('iron',(sx*.696,4.691,z+sign*.122),(sx*.128,5.724,z+sign*.122),
                      .093,.037,.006,.02),
                block('copper',(x,5.928,z+sign*.23),(.231,.651,.036),.012,.21),
                bolt((x,6.063,z+sign*.249),.054,(90*sign,0,0),'iron'),
                bolt((x,5.793,z+sign*.249),.044,(90*sign,0,0),'iron'),
                line('copper',(0,0,z+sign*.153),
                     [(sx*.761,4.073,0),(sx*.694,4.884,0),
                      (sx*.167,5.226,0),(sx*.176,5.748,0)],
                     .038,8,cubic=11,end_radius=.021),
                line('iron',(0,0,z+.125*sign),
                     [(sx*.701,4.532,0),(sx*.512,4.348,0),
                      (sx*.431,4.762,0),(sx*.585,4.729,0)],
                     .023,6,cubic=9,end_radius=.014)]
            for j in range(3):
                parts.append(bolt((sx*(.644-.174*j),4.779+.322*j,z+.141*sign),.022,
                                  (90*sign,0,0),'gilt'))

    parts.extend([
        brace('oak',(0,5.978,-.809),(0,5.978,.809),.914,.513,.029,.264),
        turn('iron',(0,5.683,0),[(.294,-.186),(.361,-.143),(.363,-.074),
              (.414,-.028),(.418,.061),(.363,.141),(.364,.55),(.39,.623),
              (.384,.688),(.298,.716)],24),
        annulus('copper',5.553,.302,.366,.044),
        block('iron',(SPACING-.137,6.103,0),(.487,.191,.436),.028,.24),
        turn('iron',(SPACING,6.221,0),[(.196,-.079),(.208,.004),(.171,.06),
            (.154,.104)],13,smooth=False),
    ])
    for level in (1.564,3.029,4.96):
        parts += [
            block('iron',(SPACING,level,0),(.222,.167,1.403),.019,.2),
            turn('copper',(SPACING,level,0),[(.126,-.142),(.174,-.108),(.192,-.041),
                 (.176,.054),(.163,.088),(.137,.121)],12,smooth=False),
            bolt((SPACING+.193,level,0),.033,(0,0,-90),'iron')]
        for sign in (-1,1):
            parts.append(block('iron',(POST_X+.094,level,sign*POST_Z),(.479,.212,.211),.012))
    # Iron tie rods on the unpowered end carry a graduated dial.
    for s in (-1,1):
        parts.append(brace('iron',(-.885,1.973,.603*s),(-.885,5.513,-.603*s),
                           .078,.091,.008,.17))
    parts.append(group((0,3.745,0),gauge(),-90))
    return parts


def gauge():
    """The keepers' depth dial. A lever rides on the side of the platen.
    The pear on the long chain counterbalances the weight of the lever.
    """
    parts = [
        block('iron',(0,-.243,.873),(.083,.068,.376),.008,.132),
        block('iron',(0,-.164,1.027),(.072,.165,.053),.008,.19),
        turn('iron',(0,0,.91),[(.095,-.039),(.181,.059),(.329,.091),
             (.356,.137),(.367,.172),(.346,.203),(.282,.217)],26,
             rotate=(90,0,0)),
        turn('copper',(0,0,1.115),[(.317,-.015),(.332,.012),(.322,.029),
             (.303,.032)],36,rotate=(90,0,0)),
        turn('shade',(0,0,1.148),[(.289,-.019),(.287,.008)],32,rotate=(90,0,0)),
        objects.torc('gilt',(0,0,1.153),.29,.009,count=40,rotate=(90,0,0)),
        objects.torc('copper',(0,0,1.157),.18,.007,count=26,rotate=(90,0,0)),
        carving.relief('copper',(0,-.263,1.156),.149,False),
        bolt((0,0,1.197),.038,material='gilt'),
        plate('copper',[(.189,.137),(-.081,-.024),(-.069,-.084)],1.178,.026,.004),
        line('gilt',(0,0,1.193),[(0,0,0),(.103,.07,0),(.202,.142,0)],
             .009,6,end_radius=.003),
    ]
    for j in range(29):
        long_mark=j%4==0
        h,w=(.081,.017) if long_mark else (.033,.009)
        ticks = [block('wax' if long_mark else 'gilt',(0,.269-h/2,1.158),
                       (w,h,.011))]
        if long_mark:
            ticks.append(bolt((0,.318,1.147),.014,material='iron'))
        parts.append(dict(at=(0,0,0),rotate=(0,0,-133+9.5*j),items=ticks))
    # A bronze yoke carries a notched wheel and its hook.
    parts += [
        block('iron',(-.576,.659,.929),(.217,.116,.437),.016,.138),
        block('copper',(-.486,.672,1.14),(.327,.108,.072),.015,.147),
        turn('iron',(-.426,.641,1.099),[(.079,-.034),(.097,.024),
            (.082,.061)],16,rotate=(90,0,0)),
        bolt((-.427,.66,1.184),.041,material='gilt'),
        line('copper',(0,0,1.118),[(-.209,.208,0),(-.337,.322,0),
            (-.303,.664,0),(-.349,.682,0)],.014,6,cubic=9),
        objects.link((-.505,.591,1.116),True,.063)]
    for j in range(15):
        parts.append(objects.link((-.505,.501-.091*j,1.116),j%2==1,.063))
    parts += [
        objects.torc('iron',(-.505,-.854,1.116),.046,.012,count=16,rotate=(0,0,90)),
        turn('copper',(-.505,-.94,1.116),[(.053,-.061),(.047,.021),
             (.032,.054)],12),
        carving.pear((-.505,-1.249,1.116),'iron',.363,sides=12),
        objects.torc('gilt',(-.505,-1.144,1.116),.124,.011,count=18),
        objects.torc('copper',(-.505,-1.11,1.116),.121,.009,count=18)]
    return parts


def trough():
    """Two chutes collect the expressed oil before it reaches the gears.
    The drains pass through the hollow of the ring into the stone plinth.
    """
    parts = [
        turn('copper',(0,1.55,0),[(.691,-.063),(.774,-.039),(.902,-.016),
             (.921,.041),(.918,.073),(.863,.093),(.849,.14),(.833,.161)],44),
        annulus('iron',1.551,.864,.944,.061,count=40),
        annulus('shade',1.681,.784,.889,.044,count=40),
        annulus('iron',1.713,.514,.822,.094,count=36),
    ]
    for angle in (-82.2,97.8):
        parts += [
            annulus('copper',1.676,.88,.915,.141,count=20,start=angle,sweep=164.4),
            annulus('iron',1.731,.892,.932,.033,count=20,start=angle,sweep=164.4)]
    chute = [
        block('copper',(0,1.634,1.006),(.286,.067,.516),.012,.076),
        block('shade',(0,1.683,.956),(.188,.031,.204),.007,.143,rotate=(4,0,0)),
        turn('copper',(0,0,1.132),[(.081,.524),(.119,.611),(.097,.661),
              (.082,.723),(.082,1.49),(.128,1.559),(.129,1.621)],14),
        turn('iron',(0,1.477,1.132),[(.086,-.053),(.114,-.042),(.116,-.013),
              (.094,.029)],10,smooth=False),
        annulus('iron',1.628,.081,.132,.083,count=18,at=(0,1.14)),
        annulus('copper',1.674,.081,.128,.024,count=18,at=(0,1.14)),
        turn('shade',(0,1.667,1.14),[(.084,-.014),(.085,.001)],12),
        block('copper',(0,1.696,1.244),(.289,.103,.038),.006,.12),
        bolt((0,1.477,1.243),.024,material='gilt')]
    for j in range(3):
        chute.append(block('iron',((j-1)*.053,1.686,1.14),(.012,.017,.19),.004,.05))
    for sign in (-1,1):
        x = sign*.123
        chute.extend([
            block('copper',(x,1.687,1.019),(.048,.145,.468),.007,.22),
            block('iron',(x,1.675,1.216),(.063,.174,.071),.011,.14),
            bolt((x,1.694,1.256),.022,material='copper'),
            brace('iron',(x*.67,1.548,1.017),(x*3.1,1.466,.591),.081,.066,.007,.13)])
    parts.append(group((0,0,0),chute,repeat=radial(2)))
    return parts


def basket():
    rng = Random(7917)
    parts = [turn('shade',(0,2.41,0),[(.699,-.723),(.733,-.668),(.736,.603),
                                        (.698,.681)],34,smooth=False)]
    for j in range(32):
        z = rng.uniform(.753,.759)
        height = rng.uniform(1.285,1.352)
        stalk = [block('oak',(0,1.707+height*.5,z),
                       (.139,height,.094),.009,rng.uniform(.134,.426))]
        for k in range(rng.randrange(1,4)):
            length = rng.uniform(.121,.511)
            stalk.append(line('shade',(rng.uniform(-.041,.041),rng.uniform(1.771,2.43),z+.047),
                              [(0,0,0),(.002,.38*length,.001),(-.003,length,.001)],
                              .004,5,end_radius=.001))
        parts.append(group((0,0,0),stalk,360*j/32))
    for level,width in ((1.863,.133),(2.024,.053),(2.703,.056),(2.867,.121)):
        parts.append(annulus('iron',level,.784,.827,width,count=40))
        if width>.1:
            parts.extend([
                annulus('copper',level+.033,.819,.833,.017,count=40),
                bolt((0,level-.012,.835),.026,material='copper',repeat=radial(16)),
                block('iron',(0,level,.831),(.212,width+.041,.037),.013,.168,
                      repeat=radial(4))])
    seam=[]
    for sign in (-1,1):
        x = sign*.166
        seam += [
            block('iron',(x,2.374,.794),(.062,1.155,.066),.012,.196),
            plate('copper',[(.133*sign,2.152),(.185*sign,2.184),
                  (.214*sign,2.479),(.139*sign,2.618)],.831,.027),
            turn('iron',(sign*.235,2.727,.808),[(.032,-.112),(.046,-.093),
                  (.046,.079),(.036,.131)],10,rotate=(0,0,90)),
            block('iron',(sign*.286,2.259,.764),(.072,.286,.041),
                  .008,.211,rotate=(0,sign*19,0))]
        for y in (1.951,2.157,2.556,2.821):
            seam.append(bolt((x,y,.841),.021,material='gilt'))
    seam += [
        block('iron',(0,2.353,.821),(.569,.173,.069),.032,.176),
        block('copper',(0,2.353,.856),(.127,.146,.039),.015,.15),
        carving.pear((0,2.208,.869),'gilt',.263,(6,0,-13),11),
        carving.leaf('copper',(.031,2.389,.893),.171,47,.09),
        block('iron',(0,2.734,.825),(.382,.053,.079),.008,.12)]
    for z in (-1,1):
        parts.append(group((0,0,0),seam,180 if z<0 else 0))
    return parts


def fruit():
    """Pears turned on their sides at the mouth of the press. The wax
    of the old seals has squeezed out between a few boards."""
    rng = Random(128181)
    parts=[turn('oak',(0,3.102,0),[(.632,-.106),(.712,-.063),(.718,.019),(.676,.092)],28)]
    for j in range(29):
        angle = (j+rng.uniform(-.24,.22))*360/29
        parts.append(group((0,0,0),[
            carving.pear((0,3.025,.704),rng.choice(('copper','oak','oak')),
                         rng.uniform(.151,.195),(19,0,rng.uniform(-47,51)),7)],angle))
    for j in range(26):
        size = rng.uniform(.206,.274)
        y = rng.uniform(3.086,3.127)
        z = rng.uniform(.689,.735)
        pulp = rng.choice(('oak','copper','wax','copper','gilt','oak'))
        inclination = rng.uniform(48,96)*rng.choice((-1,1))
        parts.append(group((0,0,0),[
            carving.pear((0,y,z),pulp,size,(rng.uniform(-11,18),0,inclination),9),
            carving.leaf('copper',(0,y-.031,z+.032),size*.69,
                         inclination*.73,.18)],(j+rng.uniform(-.14,.11))*360/26))
    for j in (0,1,2,12,13,16,19,23,26,29):
        y = rng.uniform(2.084,2.414)
        run = rng.uniform(.099,.313)
        m = 'wax' if j in (1,12,13,19) else 'copper'
        parts.append(group((0,0,0),[
            line(m,(0,y,.775),[(0,.033,0),(.005,.017,.041),(.003,-.046,.044),
                      (-.004,-run,.043)],.014,6,cubic=9,end_radius=.005),
            carving.pear((-.004,y-run-.011,.815),m,.044,sides=7)],(j+.5)*360/32))
    return parts


def platen():
    """Stacked timbers in a metal shoe. The spindle rests in a thrust cup
    above two radial straps, bolted through the oak."""
    parts = [
        turn('iron',(0,3.233,0),[(.648,-.068),(.728,-.042),(.761,.021),
             (.741,.064),(.708,.084)],28,smooth=False),
        turn('oak',(0,3.299,0),[(.719,-.022),(.733,.028),(.731,.113),
             (.699,.138)],18,smooth=False),
        turn('iron',(0,3.384,0),[(.641,-.043),(.758,.027),(.759,.059),(.732,.081),
             (.414,.098),(.36,.129),(.364,.213),(.316,.251),(.239,.263)],32),
        annulus('copper',3.229,.688,.776,.049,count=36),
        annulus('copper',3.447,.722,.766,.023,count=36),
        annulus('copper',3.565,.344,.379,.069,count=28),
        annulus('iron',3.658,.232,.321,.071,count=24),
        annulus('gilt',3.629,.306,.337,.021,count=24),
        block('iron',(0,3.345,.727),(.093,.229,.074),.012,.17,repeat=radial(12)),
        bolt((0,3.337,.766),.027,material='copper',repeat=radial(12)),
        block('iron',(0,3.481,.498),(.093,.066,.491),.008,.127,repeat=radial(8)),
        bolt((0,3.517,.578),.038,(0,0,0),'copper',repeat=radial(8))]
    return parts


def pulp():
    return trough()+basket()+fruit()+platen()
