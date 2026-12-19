"""An enamel barb, shaft, sliver of brass and a fan of wax at the tail."""

from .mason import block, group, line, piece, turn, radial

STOW = (0,-83,0)


def thorn():
    return [
        turn("gilt",(0,0,0),[(.006,-.291),(.017,-.225),(.014,-.049),(.029,-.039),
             (.039,-.013),(.033,.006),(.023,.026),(.001,.069)],10),
        turn("flame",(0,0,0),[(.015,-.207),(.023,-.163),(.025,-.068),(.038,-.039),
             (.047,-.019),(.041,.009),(.029,.031)],10),
        group((0,0,0),[
            piece("panel","copper",(0,0,0),points=[(0,-.061),(.047,-.083),
                 (.029,.011),(0,.067)],depth=.008),
            piece("panel","ember",(0,0,0),points=[(0,-.226),(.083,-.334),
                 (.057,-.184),(0,-.102)],depth=.005),
            line("ember",(0,-.129,0),[(.016,0,0),(.03,-.163,0),(.038,-.351,0)],
                 .009,5,end_radius=.001)],repeat=radial(4))
    ]


def point():
    return [
        piece("rim","sconce",(0,0,0),orbit=.144,radius=.006,segments=32,rotate=(90,0,0)),
        group((0,0,0),[
            block("ember",(0,0,.143),(.048,.011,.036),.004,rotate=(0,47,0)),
            line("flame",(0,0,0),[(0,-.272,.312),(0,-.073,.148),(0,.016,.111)],
                 .004,5,end_radius=.009),
        ],repeat=radial(6)),
    ]


def install(t,ids):
    darts = []
    for owner in ids:
        body = t.hook(STOW)
        star = t.hook(STOW)
        lamp = t.light(STOW,(1,.44,.19),3789,2.526)
        t.geometry("quill"+str(owner),thorn(),at=STOW,parent=body)
        t.geometry("whorl"+str(owner),point(),at=STOW,parent=star)
        darts.append(dict(owner=owner,body=body,lamp=lamp,star=star))
        t.rows.append(f"value.dart{owner} 0\n")
    t.mark("quiver",STOW,darts=darts)
