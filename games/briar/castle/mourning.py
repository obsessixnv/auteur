"""Private gifts gathered at the pillars. The middle of the nave stays open."""

from math import cos, sin, tau
from random import Random

from . import carving, figures, objects
from .mason import along, block, group, line, turn


def honey(rng, width, left):
    # A thin uneven waterfall of spent tallow gathers on the edge of a shelf.
    parts = []
    for i in range(13):
        x = rng.uniform(-.45,.45)*width
        z = rng.uniform(-.117,.028)
        length = rng.uniform(.032,.174)
        if i%5==1:
            length += .136
        a = rng.uniform(.006,.018)
        parts += [
            turn("wax",(x,.006,z),[(.021,0),(.049,.003),(.061,.009),(.056,.013),
                 (.025,.022)],8,smooth=False),
            line("wax",(x,0,.014),[(0,.013,-.092),(a,.014,-.044),
                 (-a,.004,.013),(0,-length,.019)],a,6,cubic=9,end_radius=.003),
            turn("wax",(x,-length,.033),[(.004,-.002),(.007,.009),(.004,.016)],5)]
    # One blackened wick deliberately left out.
    parts += [turn("wax",(left,.014,-.07),[(.032,-.004),(.031,.024),(.023,.037)],7),
              turn("shade",(left,.047,-.07),[(.003,0),(.003,.021)],6)]
    return parts


def altar(luck):
    rng = Random(luck)
    shelf = [
        block("plinth",(0,.194,.024),(.677,.393,.326),.041),
        block("nosing",(0,.399,.032),(.735,.105,.404),.022),
        block("iron",(0,.475,.029),(.714,.053,.375),.012),
        block("gilt",(0,.461,.218),(.683,.012,.016),.003),
        group((0,.499,.22),honey(rng,.625,-.226)),
        group((.017,.506,.058),figures.vigil(luck,5))]
    for s in (-1,1):
        shelf += [block("copper",(.241*s,.217,.199),(.063,.249,.027),.008),
                  turn("gilt",(.24*s,.308,.187),[(.014,0),(.018,.034),(.003,.044)],
                       8,rotate=(90,0,0),repeat=along(2,0,-.17))]
    return shelf


def kneeler(worn=False):
    # Housed ends with a canted back board and a second foot for kneeling.
    parts = [
        block("oak",(0,.094,-.046),(2.09,.172,.158),.017),
        block("oak",(0,.431,.027),(2.033,.099,.441),.026),
        block("oak",(0,.633,-.185),(2.04,.46,.081),.017,rotate=(-13,0,0)),
        block("copper",(0,.856,-.231),(2.117,.081,.114),.016),
        block("gilt",(0,.829,-.17),(2.087,.012,.023),.003),
        block("oak",(0,.135,.333),(2.101,.093,.194),.016),
        block("iron",(0,.192,.333),(2.01,.026,.162),.009),
        block("plinth",(0,.68,-.125),(1.663,.294,.041),.014,rotate=(-13,0,0)),
        block("shade",(-.759,.661,-.098),(.254,.273,.036),.011,rotate=(-13,0,0),
              repeat=along(6,.299)),
        turn("copper",(-.751,.741,-.096),[(.018,0),(.024,.013),(.017,.027)],
             7,rotate=(90,0,0),repeat=along(6,.299))]
    for s in (-1,1):
        parts.extend([
            block("oak",(s*.962,.355,0),(.134,.712,.418),.024),
            block("oak",(s*.964,.128,.288),(.134,.26,.27),.017),
            block("iron",(s*.968,.043,.061),(.171,.104,.676),.019),
            turn("oak",(s*.96,.652,-.168),[(.081,0),(.097,.058),(.084,.106),(.055,.242),
                 (.08,.306),(.069,.329)],8,smooth=False),
            carving.pear((s*.96,.959,-.168),"copper",.183,sides=8),
            line("oak",(s*.953,0,0),[(0,.313,.163),(0,.469,.358),
                 (0,.721,.328),(0,.697,.19),(0,.695,-.074),(0,.754,-.155),
                 (0,.877,-.188)],.051,8,cubic=19),
        ])
    if worn:
        # A sheaf of unsigned name slips under a brass button.
        for j in range(4):
            parts.append(block("wax",(-.552,.487+j*.005,.052),(.346,.005,.149),
                               rotate=(0,-24+j*7,0)))
        parts.extend([objects.torc("copper",(-.518,.518,.037),.049,.011,count=16),
                      turn("russet",(-.518,.511,.037),[(.039,-.005),(.045,.012),(.021,.017)],10)])
    return parts


def orders(t,x,y,z,bay):
    pieces = []
    for i in (-1,1):
        for j in (-1,1):
            # Place the tray on the inner bevel of the pier, above the toe.
            a,b = i*(bay/2-.496), j*(bay/2-.496)
            pieces += [group((a,0,b),altar(9523+12*i+j),-i*(135 if j>0 else 45))]
    t.geometry("offerings",pieces,at=(x,y,z))
    seats = []
    for k in (-1,0,1):
        # The two western stalls between each return are left for visitors.
        a,b = -bay*1.5+1.123,k*bay
        seats.append(group((a,0,b),kneeler(k==0),90))
        t.box((x+a,y+.378,z+b),(.641,.823,2.053),"wood")
    for j in (0,1):
        # The westernmost bay is open to the lower stair.
        a,b = j*bay,bay*1.5-1.228
        for sign in (-1,1):
            u,v = a+1.362*sign,b-.063*sign
            seats.append(group((u,0,v),kneeler(j+sign==0),180+sign*2.7))
            t.box((x+u,y+.379,z+v),(2.067,.844,.761),"wood")
    t.geometry("family",seats,at=(x,y,z))


def stone_eye(t,x,y,z):
    # Brass thread set between the stones. The enamel tear points to the
    # north gallery. Use the same motif above the slot at the southern gate.
    floor = [objects.torc("copper",(0,-.016,0),2.182,.022,count=64),
             objects.torc("gilt",(0,-.006,0),2.117,.011,count=64),
             objects.torc("copper",(0,-.008,0),1.958,.014,count=48),
             objects.torc("copper",(0,-.014,0),.534,.021,count=32),
             objects.torc("calcite",(0,-.032,0),.477,.037,count=32)]
    for s in (-1,1):
        floor += [
            line("gilt",(0,-.013,0),[(-1.706,0,0),(-.986,0,.687*s),(-.254,0,.692*s),
                 (.019,0,.692*s),(.27,0,.692*s),(1.013,0,.67*s),(1.706,0,0)],
                 .021,6,cubic=24),
            line("gilt",(0,-.009,0),[(0,0,-1.89),(.248*s,0,-1.16),
                 (.346*s,0,-.864),(0,0,-.855)],.016,6,cubic=11),
            block("copper",(3.946,-.015,2.126*s),(7.996,.036,.041)),
            block("gilt",(4.626,-.007,2.192*s),(9.198,.024,.021)),
        ]
    for i in range(36):
        k = tau*i/36
        floor.append(block("calcite",(2.041*sin(k),-.023,2.041*cos(k)),(.078,.059,.078),
                           .006,rotate=(0,(i*10+45)%360,0)))
    t.geometry("eye",floor,at=(x,y,z))
