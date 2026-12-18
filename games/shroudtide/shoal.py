"""The four climbing districts. Coordinates are metres, north is negative Z.

Floor edges and hard obstacles are the same in navigation, controller,
AI and scenery. Points on the two lips of each break are landing marks.
"""
from math import atan2, cos, pi, sin, sqrt


def stone(x0,x1,z0,z1,y0,y1=None,style="flag"):
    if y1 is None:
        y1 = y0
    return dict(x0=x0,x1=x1,z0=z0,z1=z1,y0=y0,y1=y1,style=style)


def knot(x,z,width,depth,height,style="pier"):
    return dict(x0=x-width/2,x1=x+width/2,z0=z-depth/2,z1=z+depth/2,h=height,style=style)


def crossing(x,z,u,v):
    return dict(a=[x,z],b=[u,v])


def barred(x,z,width,key):
    return dict(x=x,z=z,w=width,key=key)


def wreck():
    return dict(
        level="wreck", name="The Wreck Steps", spawn=[0,1.8], exit=[0,-198],
        floors=[
            stone(-4.4,4.4,-17,8,4,style="deck"),
            stone(-2.8,2.8,-38,-17,5.8,4,"deck"),
            stone(-11,11,-63,-38,5.8,style="quay"),
            stone(-8,10,-92,-73,6.6,style="quay"),
            stone(-4,4,-115,-92,10,6.6,"steps"),
            stone(-14,14,-136,-115,10),
            stone(14,32,-133,-124,10,style="deck"),
            stone(32,42,-137,-120,10,style="quay"),
            stone(-6,6,-167,-136,12,10,"flag"),
            stone(-10,10,-182,-167,12),
            stone(-3.8,3.8,-195,-182,14,12,"steps"),
            stone(-5,5,-202,-195,14)],
        walls=[
            knot(-3, -9,1.2,1.3,4,"mast"),
            knot(6,-47,3,2,1.4,"cargo"),knot(-6,-56,2,2,4.3),
            knot(-4.8,-88,2,2,4.3),knot(5,-88,2,2,4.3),
            knot(-8.2,-123,2.7,2.7,7),knot(8.2,-123,2.7,2.7,7),
            knot(9,-132,2.4,1.8,.97,"cargo"),knot(38,-133,2,2,5),
            knot(-5.4,-178,2,2,6),knot(5.4,-178,2,2,6)],
        links=[crossing(0,-60.4,0,-75.5)],
        gates=[barred(0,-185,7.6,1)],
        rests=[[-4,-43],[-10,-129]],
        tools=[[37,-125,"vial",2],[6.8,-172,"wheel",1]],
        spawnlist=[
            [0,0,-28,0],[0,-3,-52,0],[0,2,-82,0],
            [1,0,-106,0],[0,6,-119,0],[2,9,-131,0],
            [1,32,-128,0],[0,-1,-148,0],
            [1,1,-173,1],[0,-4,-169,1]])


def close():
    return dict(
        level="close", name="Breakers’ Close", spawn=[0,1], exit=[12,-159],
        floors=[
            stone(-6,6,-20,7,14),
            stone(-32,24,-42,-20,14),
            stone(-4,4,-46,-42,14),
            stone(-32,-22,-57,-42,18,14,"steps"),
            stone(-41,-19,-74,-57,18),
            stone(-41,-29,-95,-74,18),
            stone(-29,-22,-95,-79,18,style="deck"),
            stone(-15,-8,-95,-79,18),
            stone(-8,24,-103,-69,18),
            stone(-4,4,-69,-46,18,14,"steps"),
            stone(24,44,-99,-84,18),
            stone(31,43,-84,-62,18,style="deck"),
            stone(29,46,-62,-46,18),
            stone(7,17,-124,-103,22,18,"steps"),
            stone(-5,29,-149,-124,22),
            stone(8,16,-163,-149,22)],
        walls=[
            knot(-12,-34,3,4,6),knot(12,-34,3,4,6),
            knot(-23,-70,2,2,1.5,"cargo"),knot(-36,-65,3,2,9),
            knot(-35,-91,3,3,8),knot(11,-78,2.4,2.4,11),
            knot(11,-94,2.4,2.4,11),knot(20,-94,2,2,4),
            knot(36,-53,2,3,2,"cargo"),
            knot(2,-135,2.5,2.5,8),knot(22,-135,2.5,2.5,8)],
        links=[crossing(-24.4,-86,-12.3,-86)],
        gates=[barred(0,-46,8,1),barred(12,-151,8,2)],
        rests=[[6,-24],[20,-75]],
        tools=[[2.4,-73,"shortcut",1],[41,-53,"heart",4],[12,-144,"wheel",2]],
        spawnlist=[
            [0,-5,-26,0],[0,-23,-34,0],[2,-25,-59,0],[1,-31,-68,0],
            [0,-35,-82,0],[2,-2,-96,0],[1,1,-81,0],[0,16,-88,0],
            [1,37,-68,0],[2,31,-55,0],[1,12,-114,0],
            [2,3,-143,2],[0,10,-130,2],[1,19,-139,2]])


def dock():
    return dict(
        level="dock", name="The Inverted Dock", spawn=[0,1], exit=[0,-183],
        floors=[
            stone(-6,6,-18,8,22),
            stone(-25,25,-40,-18,22),
            stone(-5,5,-103,-40,22,style="deck"),
            stone(-25,-15,-67,-40,27,22,"steps"),
            stone(-30,-12,-88,-67,27),
            # Reach deck height before the side opening onto the catwalk.
            stone(-26,-13,-103,-88,22,27,"steps"),
            stone(15,25,-58,-40,22,style="deck"),
            stone(13,28,-85,-69,22),
            stone(16,25,-106,-85,22,style="deck"),
            stone(-26,16,-106,-103,22),
            stone(-30,30,-133,-106,22),
            stone(-4.5,4.5,-153,-133,26,22,"steps"),
            stone(-18,18,-175,-153,26),
            stone(-5,5,-187,-175,26)],
        walls=[
            knot(-11,-28,3,3,16),knot(11,-28,3,3,16),
            knot(-24,-75,2,2,9),knot(22,-81,2,2,8),
            knot(0,-67,2.1,4,1.5,"cargo"),
            knot(11,-119,3,3,18),knot(-11,-119,3,3,18),
            knot(-23,-112,2,2,1.5,"cargo"),knot(25,-126,2,3,1,"cargo"),
            knot(-10,-164,3,3,15),knot(10,-164,3,3,15)],
        links=[crossing(20,-55.4,20,-71.5)],
        gates=[barred(0,-136,9,3),barred(0,-177,10,4)],
        rests=[[6,-22],[-7,-127]],
        tools=[[-27,-82,"chain",1],[25,-74,"chain",2],[0,-170,"wheel",4],
               [-24,-121,"edge",8]],
        spawnlist=[
            [0,3,-33,0],[2,15,-36,0],[1,-18,-47,0],[2,-14,-81,1],
            [0,-21,-77,1],[1,19,-78,2],[0,21,-94,0],
            [0,1,-61,0],[2,-2,-94,0],[1,-5,-116,0],[2,24,-114,0],
            [0,-21,-126,0],[0,8,-157,4],[1,-7,-163,4],[1,0,-169,4]])


def crown():
    # Narrow horizontal chords define a nearly circular arena.
    floor = [stone(-5,5,-22,8,26),stone(-4,4,-36,-22,30,26,"steps")]
    for z in range(-76,-36):
        width = max(4, sqrt(20**2-(z+56.5)**2))
        floor.append(stone(-width,width,z,z+1,30,style="arena"))
    return dict(level="crown", name="The Widow’s Sound", spawn=[0,1],
                exit=[0,-72],floors=floor,walls=[],links=[],gates=[],
                rests=[[2,-10]],tools=[],spawnlist=[[3,0,-61,0]])


# Local dimensions of the contact surfaces, shared by the brass workshop
# and the operator. The wheel's axle points along the fitting's +Z axis.
AXLE=(1.131,.253)
CRANK=(.398,.17)
DIAL=(.966,.273,.134,.015)


def fixtures(zone, seats, switches):
    """Keep the brake, winding drum and mooring foot out of the landing.

    The interaction coordinates mark a place to stand. The solid fitting
    beside it is used by collision, sight tests and the brass workshop.
    """
    items=[]

    def fit(kind,i,seat,direction,distance,r,h):
        x,z=seat[:2]
        a=direction*pi/4
        dx,dz=round(distance*cos(a),6),round(distance*sin(a),6)
        p,q=x+dx,z+dz
        yaw=atan2(-dz,dx) if kind=="jib" else atan2(-dx,-dz)
        item=knot(p,q,2*r,2*r,h,kind)
        item.update(x=p,z=q,yaw=yaw,slot=i)
        if kind=="winch":
            item["grip"]=[CRANK[0],AXLE[0],AXLE[1]+CRANK[1]]
        elif kind=="pump":
            item["grip"]=[-DIAL[2],DIAL[0],DIAL[1]+DIAL[3]]
        items.append(item)

    for i,(seat,a) in enumerate(zip(zone["rests"],seats,strict=True)):
        fit("pump",i,seat,a,1.24,.381,1.81)
    for i,(switch,a) in enumerate(zip(zone["tools"],switches,strict=True)):
        winch=switch[2] in ("wheel","chain","shortcut")
        fit("winch" if winch else "relic",i,switch,a,1.14,.49 if winch else .33,1.76 if winch else 1.13)
    for i,link in enumerate(zone["links"]):
        along_x=link["a"][0]!=link["b"][0]
        for side,seat in enumerate(link.values()):
            fit("jib",2*i+side,seat,(2 if along_x else 0)+4*side,2.24,.286,4.32)
    # The Leadsmen posted at a brake carry the watch's amber-banded pikes.
    zone["veterans"]=[i for i,(role,x,z,brake) in enumerate(zone["spawnlist"]) if role==0 and brake]
    zone["fixtures"]=items
    return zone


def chapters():
    return [fixtures(wreck(),[4,6],[0,0]),fixtures(close(),[6,4],[1,0,0]),
            fixtures(dock(),[2,4],[4,0,0,3]),fixtures(crown(),[0],[])]
