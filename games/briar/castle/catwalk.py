"""An oak pentice high over the screw press. The frames stand on the wall piers."""

from math import atan2, degrees, hypot
from random import Random

from . import ascent, carving, court, method, objects, winter
from .mason import along, block, group, line, piece, turn

Y = ascent.HIGH
NORTH = ascent.TOP+ascent.SIDE/2
WEST = winter.E+.768
EAST = WEST+3.99
BACK = winter.S+.543
FRONT = court.PORT+1.921
LANDING = 24.561
GOLD = (1,.608,.277)


def boards(t,name,w,e,n,s,along_z):
    # Slab and collision top both touch the same joist. Small gaps
    # between boards catch light at a grazing angle.
    rng=Random(673 if along_z else 9687)
    a = s-n if along_z else e-w
    b = e-w if along_z else s-n
    count = round(a/.337)
    step = a/count
    pieces = []
    for i in range(count):
        u=(i+.5)*step-a/2
        if i%7 in (3,6):
            joint = rng.uniform(-.761,.437)
            runs = [(-b/2,joint-.009),(joint+.009,b/2)]
        else:
            runs = [(-b/2,b/2)]
        for lo,hi in runs:
            pieces += [block("oak",(u,-.071,(lo+hi)/2),(step-.007,.142,hi-lo),
                .015,rotate=(rng.uniform(-.103,.103),rng.uniform(-.124,.124),0))]
        if i%3==2:
            pieces.append(block("iron",(u+.083,-.207,0),(.177,.214,b+.14),.016))
    for k in (-1,1):
        z=k*(b/2-.138)
        pieces += [
            block("oak",(0,-.209,z),(a+.065,.314,.311),.023),
            block("copper",(0,-.191,z+k*.145),(a,.113,.053),.012),
            turn("iron",(-a/2+step/2,-.01,z-.18*k),
                 [(.025,-.017),(.03,.012),(.021,.016)],7,repeat=along(count,step)),
            block("iron",(0,-.016,z-k*.335),(a,.038,.061),.006)]
    t.geometry(name,[group((0,0,0),pieces,90 if along_z else 0)],
               at=((w+e)/2,Y,(s+n)/2),receives=True)
    t.floor(w,e,n,s,Y)


def rail(t,name,a,b,c,*,vertical=False):
    d=b-a
    pieces=[]
    n = max(1,round(d/1.76))
    for i in range(n):
        step=d/n
        u=-d/2+i*step
        post=[
            block("oak",(0,.381,0),(.192,1.598,.215),.013),
            block("iron",(0,.159,0),(.227,.313,.239),.016),
            block("copper",(0,1.081,0),(.216,.148,.253),.012),
            turn("copper",(0,1.183,0),[(.148,-.037),(.178,.005),(.057,.118),(.022,.151)],6),
            turn("gilt",(0,.212,.118),[(.037,-.268),(.036,.024)],8,rotate=(90,0,0)),
        ]
        pieces.append(group((u,0,0),post))
        if i==n-1:
            pieces.append(group((u+step,0,0),post))
        for s in (-1,1):
            pieces.append(line("iron",(u+.047,.206,.041*s),
                [(0,.697 if s==1 else 0,0),(step-.094,0 if s==1 else .697,0)],
                .039,6))
    pieces += [block("oak",(0,1.006,0),(d,.166,.182),.018),
               block("iron",(0,.145,0),(d,.146,.119),.015),
               block("copper",(0,1.084,0),(d,.029,.227),.009)]
    mid = (a+b)/2
    if vertical:
        t.wall(c-.105,c+.105,a,b,Y-.38,Y+1.163,"wood")
        at = (c,Y,mid)
    else:
        t.wall(a,b,c-.105,c+.105,Y-.38,Y+1.163,"wood")
        at = (mid,Y,c)
    t.geometry(name,[group((0,0,0),pieces,90 if vertical else 0)],at=at)


def bracket():
    return [
        block("oak",(2.001,-.417,0),(4.756,.316,.242),.025),
        block("iron",(4.286,-.417,0),(.141,.369,.317),.018),
        block("oak",(.168,-1.816,0),(.337,3.167,.33),.017),
        block("copper",(.15,-3.279,0),(.533,.216,.563),.018),
        line("oak",(0,0,0),[(.162,-3.052,0),(.878,-2.631,0),
             (3.703,-.45,0),(4.347,-.369,0)],.208,6,cubic=9),
        line("iron",(0,0,0),[(.081,-2.913,.042),(.708,-1.743,.036),
             (1.493,-.527,.037),(3.554,-.362,.037)],.071,7,cubic=10),
        block("iron",(.246,-2.953,0),(.46,.312,.384),.023),
        turn("copper",(4.341,-.411,0),[(.097,-.017),(.101,.044),(.049,.151)],9,
             rotate=(0,0,-90)),
    ]


def bracket_lamp(t,index,x,z,side):
    p=x,Y,z
    t.geometry("pendant"+str(index),[
        group((0,0,0),[
            turn("iron",(0,0,0),[(.099,-.427),(.105,.18),(.061,.241),
                 (.052,2.24),(.096,2.271),(.064,2.663),(.034,2.781)],9),
            line("iron",(0,2.44,0),[(0,0,0),(0,.392,.314),(0,.271,.897),(0,.106,.827)],
                 .041,7,cubic=10),
            line("copper",(0,2.261,0),[(0,0,0),(0,.345,.264),(0,.345,.643)],
                 .027,6),
            objects.link((0,2.502,.829),False,.078),
            group((0,1.928,.83),carving.droplight()),
            carving.pear((0,2.741,0),"gilt",.177),
        ],side)],at=p)
    t.box((x,Y+1.31,z),(.181,2.776,.191),"metal")
    t.light((x-.816*(side==-90),Y+2.181,z+.806*(side==0)),GOLD,13621,5.558)


def build(t):
    boards(t,"cantilever",WEST,EAST,NORTH,BACK,True)
    boards(t,"veranda",LANDING,EAST,BACK,FRONT,False)
    rail(t,"wicket",NORTH,FRONT,EAST-.104,vertical=True)
    rail(t,"returnrail",LANDING,EAST-.14,FRONT-.104)
    rail(t,"uppermill",LANDING,WEST+.052,BACK+.119)
    # The north end joins the bridge exactly. Keep the low parapet
    # between the outer wall and the footway at hip height.
    method.stone(t,"watersill",NORTH,BACK,WEST-.123,Y,.831,axis="z",
                 thick=.492,skirt=False)
    for i in range(5):
        z = winter.N+(winter.S-winter.N)*i/4
        t.geometry("bracket"+str(i),bracket(),at=(winter.E+.36,Y,z))
        if i%2==1:
            bracket_lamp(t,i,EAST-.11,z,-90)
    for i in range(3):
        at = (LANDING+.579+i*4.797,Y,BACK-.473)
        t.geometry("rack"+str(i),[group((0,0,0),bracket(),-90)],at=at)
        if i!=2:
            bracket_lamp(t,i+6,at[0]+1.641,BACK+.128,0)
    # A hanging lap of ladder reaches the underside of the gallery.
    t.geometry("maintenance",[
        block("oak",(0,-.793,-.399),(.16,2.339,.121),.019,repeat=along(2,z=.781)),
        turn("iron",(0,-1.71,-.509),[(.035,0),(.036,1.006)],7,
             rotate=(90,0,0),repeat=along(6,y=.289)),
    ],at=(EAST+.121,Y,NORTH+2.142))
