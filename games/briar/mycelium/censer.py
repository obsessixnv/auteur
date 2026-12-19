"""A small lamp hung just east of the graft, above the Grafter's hand."""

from math import cos, sin, tau

from authoring.architecture.space import add, sub
from castle import cellar, oratory
from grove.carve import Surface, stem
from grove.offerings import link
from grove.spurs import collar

from .coats import IRON


# The fine cream lip of the shelf atlas also makes marbled alabaster.
HORN = Surface('shelf',.21,(1,.944,.818),emission=(10.61,7.36,3.319))
WEST = add(cellar.CELL,(.538,1.846,-.714))
EAST = add(oratory.CELL,(.538,1.846,-.714))
COAL = (-1.164,-1.12,.487)


def install(t):
    # oratory.altar already supplies each light and controls the fruit.
    for light in (WEST,EAST):
        t.box(light,(.192,.43,.192),'metal')
        t.box(add(add(light,COAL),(0,-.262,0)),(.154,.437,.149),'metal')


def shade(yard):
    """The horn is thin enough to glow through six petals of copper."""
    contour=[(-.089,.021),(-.079,.047),(-.063,.068),(-.038,.077),
             (-.012,.079),(.021,.071),(.064,.052),(.087,.043),
             (.112,.039),(.134,.024)]
    n=12 if yard.draft else 18
    shell,tex=[],[]
    for h,r in contour:
        row=[]
        for j in range(n):
            a=tau*j/n
            width=r*(1-.042*cos(6*a))
            row.append((width*sin(a),h,width*cos(a)))
        shell.append(row)
        tex.append([(.006+.986*j/n,.566-.54*h) for j in range(n+1)])
    yard.patch(HORN,shell,tex,'horn',wrap=True)
    for j in range(6):
        knot=[]
        for h,r in contour:
            a=tau*j/6+.117*sin(21*h-.26)
            w=r+.007
            knot.append((w*sin(a),h,w*cos(a),.0072+.011*abs(h)))
        stem(yard,knot,4 if yard.draft else 5,IRON,'lantern rib')
    for y,radius in [(-.081,.051),(-.037,.084),(.089,.051),(.126,.04)]:
        collar(yard,(0,y,0),radius,.0071,IRON,n)
    stem(yard,[(0,.099,0,.027),(0,.109,0,.073),(0,.123,0,.075),
               (0,.145,0,.036),(0,.152,0,.029),(0,.168,0,.024)],
         n,IRON,'chimney',cap=True)
    stem(yard,[(0,-.071,0,.047),(0,-.086,0,.057),(0,-.094,0,.053),
               (0,-.104,0,.032),(0,-.117,0,.016),(0,-.139,0,.022),
               (0,-.165,0,.004)],n,IRON,'pendant',cap=True)
    for j in range(3):
        link(yard,(0,.191+.055*j,0),.093+.25*tau*j,.024,.034,.0067,IRON)


def standard(yard):
    """On the high terrace a foot behind the tapers carries the arm."""
    foot=(oratory.X+.617,oratory.Y+.585,oratory.NORTH+1.032)
    x,y,z=sub(foot,EAST)
    outline=[(-.032,.073),(.003,.084),(.022,.089),(.052,.073),(.093,.066),
             (.108,.078),(.126,.066),(.238,.046),(.361,.033),(.383,.047),
             (.419,.039),(1.532,.023),(1.597,.042),(1.724,.031),(1.763,.062),
             (1.783,.062),(1.815,.046),(1.879,.05),(1.913,.067),(1.941,.058),
             (1.977,.022),(2.043,.005)]
    stem(yard,[(x,y+h,z,r) for h,r in outline],9 if yard.draft else 12,IRON,'staff',cap=True)
    return x,z


def cleat(yard):
    """Hammered into a growing knot just behind the sawn end."""
    x,z=.263,-1.039
    stem(yard,[(x,.647,z,.049),(x,.647,z+.11,.059),
               (x,.647,z+.157,.098),(x,.647,z+.181,.103),
               (x,.647,z+.197,.063),(x,.647,z+.233,.061)],
         10,IRON,'anchor',cap=True)
    return x,z+.193


def bracket(yard,east):
    """A wrought crook and a rising scroll support the short chain."""
    x,z=standard(yard) if east else cleat(yard)
    hook=[(x,.611,z,.038),(.86*x,.593,.846*z,.036),
          (.602*x,.569,.574*z,.029),(.43*x,.581,.388*z,.025),
          (.217*x,.617,.219*z,.022),(.097*x,.606,-.108,.019),
          (.013,.578,-.037,.018),(0,.527,.012,.021),
          (0,.49,.004,.021),(0,.456,-.029,.018),
          (0,.417,-.041,.014),(0,.357,-.039,.014),
          (0,.334,-.027,.013),(0,.316,.003,.012),
          (0,.336,.037,.011),(0,.361,.042,.009),(0,.375,.038,.014)]
    stem(yard,hook,6 if yard.draft else 8,IRON,'crook',cap=True)
    scroll=[(.93*x,.603,.931*z,.023),(.86*x,.674,.841*z,.022),
            (.755*x,.704,.741*z,.018),(.551*x,.692,.563*z,.021),
            (.423*x,.608,.47*z,.017),(.391*x,.524,.426*z,.016),
            (.346*x,.481,.381*z,.016),(.317*x,.489,.351*z,.013),
            (.298*x,.518,.329*z,.011),(.319*x,.539,.347*z,.014)]
    stem(yard,scroll,6,IRON,'scroll',cap=True)
    if east:
        stem(yard,[(x,.159,z,.029),(.984*x,.26,.971*z,.024),
                   (.914*x,.388,.882*z,.02),(.821*x,.479,.794*z,.018),
                   (.672*x,.541,.675*z,.018),(.536*x,.576,.546*z,.016)],
             6,IRON,'brace')


def wick(yard):
    """The lower light burns in a bowl bolted to the foot of the altar."""
    def line(path,n,name):
        knots=[(*add(COAL,(x,y,z)),w) for x,y,z,w in path]
        stem(yard,knots,n,IRON,name,cap=True)
    line([(.402,-.571,-.086,.026),(.351,-.577,-.085,.042),
          (.302,-.577,-.067,.041),(.284,-.565,-.057,.032),
          (.242,-.56,-.053,.023),(.161,-.574,-.038,.017),
          (.089,-.555,-.02,.022),(.028,-.483,-.006,.026),
          (0,-.406,0,.022),(0,-.36,0,.032),(0,-.345,0,.021),
          (0,-.174,0,.012),(0,-.128,0,.023),(0,-.11,0,.016)],
         6,'spur')
    n=9 if yard.draft else 12
    line([(0,y,0,r) for y,r in [(-.134,.012),(-.116,.034),(-.102,.034),
          (-.091,.061),(-.073,.081),(-.061,.082),(-.052,.074),
          (-.049,.059),(-.043,.031),(-.033,.017)]],n,'oil cup')
    collar(yard,add(COAL,(0,-.065,0)),.079,.006,IRON,n)
    # From the near side of the cup this leaves a clear opening onto
    # the hand, even in the close lens used at the moment of the catch.
    contour=[(-.046,.009),(-.032,.021),(-.01,.026),(.014,.019),(.035,.01),(.052,.002)]
    shell,tex=[],[]
    for h,r in contour:
        bend=.014*sin(32*h)*max(0,h/.052)
        shell.append([add(COAL,(bend+r*sin(tau*j/n),h,r*cos(tau*j/n))) for j in range(n)])
        tex.append([(.21+.375*j/n,.389-h*1.35) for j in range(n+1)])
    yard.patch(HORN,shell,tex,'wick',wrap=True)


def lamps(yard):
    for at in (WEST,EAST):
        yard.place(at,at,0,1)
        bracket(yard,at==EAST)
        shade(yard)
        wick(yard)
        yard.finish()
