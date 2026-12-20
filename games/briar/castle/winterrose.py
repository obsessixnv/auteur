"""An empty rose above the tree. Open sky behind the stone wheel."""

from math import cos, sin, tau

from . import carving, court, crown
from .mason import block, bond, cap, group, line, opening, piece, turn


def rosette(size):
    # The upper western lights have fallen away. A section of bronze
    # binding, still pinned into the stone, holds the remaining ribs.
    rim = [piece("ring","nosing",(0,0,0),inner=size-.367,width=.368,depth=.546,
                 stones=56,joint=.013,bevel=.021,wear=.916),
           piece("rim","plinth",(0,0,.276),orbit=size-.313,radius=.078,sides=8,segments=56),
           piece("rim","copper",(0,0,.296),orbit=size-.151,radius=.033,sides=6,segments=56),
           piece("ring","plinth",(0,0,0),inner=.867,width=.162,depth=.442,stones=16,
                 joint=.012,bevel=.031),
           piece("rim","copper",(0,0,.261),orbit=.872,radius=.043,segments=26),
           crown.bloom((0,0,.17),.806)]
    for j in range(12):
        if j==2:
            continue
        leaf = [turn("plinth",(0,.967,0),[(.116,-.031),(.14,.059),(.081,.191),
               (.077,1.271),(.191,1.479),(.123,1.664)],8),
               piece("rim","calcite",(0,2.911,.011),orbit=.607,radius=.086,
                       sides=8,segments=28)]
        for s in (-1,1):
            leaf += [line("nosing",(0,0,0),[(s*.066,1.386,.125),(s*.066,1.969,.106),
                       (s*.851,2.457,.093),(s*.572,3.124,.011)],.076,8,cubic=9),
                     line("plinth",(0,0,0),[(s*.492,3.186,0),(s*.422,3.668,0),
                       (s*.167,3.862,0),(0,size-.288,0)],.124,8,cubic=8)]
        if j not in (1,3,7):
            leaf.append(crown.bloom((0,2.923,.094),.469))
        if j==3:
            leaf.pop(1)
        leaf += [carving.relief("calcite",(0,1.022,.119),.48)]
        rim.append(dict(items=leaf,rotate=(0,0,30*j),at=(0,0,0)))
    return rim


def gallery(t,x,y,z):
    # The outer wings meet the last pier of the arcade. A low stone
    # parapet lets the player look back through the hollow of the tree.
    opening_width=9.976
    sill=6.136
    rise=7.626
    t.wall(-x,x,z-.246,z+.243,y-.392,y+1.288)
    t.geometry("horizon",[
        bond("basalt",(0,.579,0),(2*x,1.18,.674),3,18),
        block("plinth",(0,1.204,0),(2*x,.191,.768),.038),
        block("nosing",(0,1.332,0),(2*x,.136,.789),.015),
        block("copper",(0,1.421,0),(2*x,.043,.762),.009),
    ],at=(0,y,z))
    parts = [
        piece("arch","courses",(0,sill,0),span=opening_width,rise=rise,depth=1.311,
              stones=22,thickness=.751,key=.194,joint=.018,bevel=.037,wear=.89),
        group((0,sill,.67),carving.archivolt(opening_width,rise,15,False)),
        piece("arch_rail","gilt",(0,sill,.719),span=opening_width,rise=rise,
              offset=.479,radius=.057),
        group((0,9.328,-.277),rosette(4.361)),
        block("copper",(0,4.848,-.241),(10.433,.197,.679),.034),
        block("plinth",(0,4.656,-.209),(10.416,.24,.63),.041)]
    t.geometry("rose",parts,at=(0,y,z))
    for sign,code in [(-1,"vigil"),(1,"hymn")]:
        w=x-opening_width/2
        a,b = sorted((sign*opening_width/2,sign*x))
        t.wall(a,b,z-.51,z+.518,y+1.288,y+7.932)
        t.box((sign*5.45,y+3.038,z+.332),(1.286,6.167,1.291))
        wing = [
            bond("courses",(0,5.49,0),(w,11.02,1.024),15,4),
            block("basalt",(0,11.824,0),(w,1.687,1.161),.083),
            crown.lancet((0,2.33,.551),2 if sign<0 else 0,1.94,material="glass"),
            crown.bloom((0,11.736,.624),.596),
            group((0,12.763,.093),court.frieze(w,0,.118,5)),
            group((0,0,0),court.cornice(w,11.016)),
            piece("panel","basalt",(0,13.686,0),
                  points=[(-w/2,0),(w/2,0),(0,3.86)],depth=1.023,bevel=.042),
            *cap("slate",(0,13.636,0),w+.44,4.16,1.878,.24),
            court.pier(sign*(5.45-abs(a+b)/2),.514,sill),
            turn("nosing",(sign*(5.45-abs(a+b)/2),sill,.509),[(.626,0),(.601,.376),
                 (.416,.58),(.406,5.46),(.553,5.581),(.52,5.796),(.377,6.493),
                 (.349,7.587),(.466,7.842),(.31,8.118),(.042,11.079)],8,smooth=False)]
        t.geometry(code+"tower",wing,at=((a+b)/2,y,z))
        t.light(((a+b)/2,y+5.23,z+1.111),(.914,.457,.181),27241,7.321)
