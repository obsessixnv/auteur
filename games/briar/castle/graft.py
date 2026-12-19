"""Visible signs of each graft. Local +Y is the long axis of the working blade."""

from . import carving, objects
from .mason import block, group, line, piece, turn

OFF = (0,-83,0)


def pear(m="wax"):
    p = [carving.pear((0,-.038,0),m,.077,(0,0,0),16),
         line("oak",(0,.013,0),[(0,0,0),(.002,.021,0),(-.012,.034,.003)],.0024,6),
         carving.leaf("gilt",(0,.029,0),.035,-62,.217),
         carving.leaf("copper",(0,.027,0),.024,53,.13)]
    return p


def point(n):
    """The steel runs into an ivory socket secured by two small bands."""
    length = 1.15+.158*n
    parts = [
        piece("panel","iron",(0,0,0),points=[(-.019,1.05),(.019,1.05),(.015,length-.086),
              (.002,length-.002),(-.009,length-.019),(-.018,length-.079)],depth=.009,bevel=.002),
        piece("panel","wax",(0,0,0),points=[(.014,1.085),(.022,1.087),(.018,length-.104),
              (0,length)],depth=.005),
        turn("copper",(0,1.042,0),[(.023,-.01),(.027,.011),(.021,.031)],12),
        objects.torc("gilt",(0,1.067,0),.022,.004,count=12)]
    for s in (-1,1):
        parts += [
            piece("panel","gilt",(0,0,s*.0049),
                  points=[(-.013,1.048),(-.006,1.042),(.009,length-.113),(-.006,length-.059)],
                  depth=.0024),
            block("copper",(0,1.084,s*.007),(.022,.032,.011),.003),
            carving.pear((0,1.076,s*.012),"ember",.022)]
        for j in range(n):
            parts.append(carving.leaf("wax",(-.003,1.132+.065*j,s*.005),.04,18*(2*j-1),.064))
    return parts


def install(t):
    for i in (1,2):
        name = "reach_"+str(i)
        root = t.hook(OFF,name)
        t.geometry(name,point(i),at=OFF,parent=root)
        name = "bud_"+str(i)
        root = t.hook(OFF,name)
        buds = []
        for s in (-1,1):
            y = .175+.066*i
            buds.append(group((-.008,y,s*.012),[carving.pear((0,0,0),"ember",.032),
                         carving.leaf("gilt",(0,.013,0),.027,41*s,.11)]))
        t.geometry(name,buds,at=OFF,parent=root)
    root = t.hook(OFF,"medicine")
    t.geometry("medicine",pear("wax"),at=OFF,parent=root)
    root = t.hook(OFF,"seed")
    t.geometry("seed",pear("ember"),at=OFF,parent=root)
