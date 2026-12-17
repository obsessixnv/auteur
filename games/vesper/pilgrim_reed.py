"""The pilgrim's paired reeds. Dimensions are millimetres in the bracer frame.

Three nested slides share one centre line each side. The two hollow sections
retain the next section by its shoulders. A fork of unequal length makes a
different outline from the back and the front. Everything runs along -Y.
"""
from pilgrim_mesh import Garment, X, Y, Z, arc, mul

CENTRE=96
PARTS=("reed_slide","reed_pipe","reed_fork")


def face_axes(side):
    """Front of the working plate faces away from the pilgrim."""
    return (mul(Z,-side),Y,mul(X,side))


def collet(g,x,y,w,d,h,thickness,mat,lip):
    """Open octagonal ferrule, bevelled at both ends. w and d are half sizes."""
    def rim(y,inset):
        a,b=w-inset,d-inset
        k=min(4,a*.39)
        return [(x+u,y,v)for u,v in
                ((-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),
                 (a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k))]
    edge=min(1.4,h*.23,thickness*.42)
    a,b=y-h*.5,y+h*.5
    skin=[rim(a,edge),rim(a+edge,0),rim(b-edge,0),rim(b,edge)]
    bore=[rim(a,thickness),rim(b,thickness)]
    g.grid(skin,mat,closed=True,flat=True,flip=True)
    g.grid(bore,"iron",closed=True,flat=True)
    g.grid([skin[0],bore[0]],lip,closed=True,flat=True)
    g.grid([bore[1],skin[-1]],lip,closed=True,flat=True)


def housing(g,side):
    """The slotted box and latch are fixed to two straps on the vambrace."""
    x=CENTRE*side
    axes=face_axes(side)
    for y,length in ((-67,53),(-208,39)):
        # Saddle between the two pieces. Let the straps disappear below it.
        g.box((side*(length+73)*.5,y,0),(77-length,24,64),"bronze",radius=5,bevel=2)
        for k in (-1,1):
            g.line([(side*45,y,k*45),(side*70,y,k*49),(x,y,k*49)],4,"leather")
    for k in (-1,1):
        g.box((x,-137,k*50),(47,241,7),"lead",radius=3,bevel=1.7)
        g.line([(x,-255,k*54),(x,-47,k*54),(x,-20,k*53)],2,"brass",7)
        g.box((x+side*k*23.5,-133,0),(5,224,94),"iron",radius=2,bevel=1.3)
    g.box((x,-14,0),(50,10,100),"bronze",radius=4,bevel=2.3)
    for y,h in ((-249,19),(-222,7),(-58,11),(-18,10)):
        collet(g,x,y,28,57,h,7,"brass" if h>10 else "pewter","gold")
    # Two chased ribs sweep around a garnet pivot. The fine cord catches
    # the light at grazing angles even while the blade is at rest.
    surface=x+26*side
    for k in (-1,1):
        rib=arc((surface,-216,k*21),(surface,-179,k*47),(surface,-66,k*24),12)
        g.line(rib,2.1,"bronze",6)
        g.line([(a+side*2,b,c)for a,b,c in rib],.9,"gold",5)
        for y in (-249,-58):
            g.bead((x+28*side,y,k*33),(4,5,5),"iron",9,5)
            g.bead((x+31*side,y,k*33),2.6,"silver",7,4)
        g.line([(surface,-146,k*18),(surface,-180,k*14),(surface,-212,k*9)],
               2.7,"brass",6)
    g.gem((surface,-124,0),29,55,3,"brass",axes=axes)
    g.gem((surface+3*side,-124,0),24,49,3,"enamel",axes=axes)
    g.ellipse((surface+6*side,-124,0),15,19,2,"gold",axes=axes)
    g.gem((surface+7*side,-124,0),12,16,6,"gem",axes=axes)
    for k in range(3):
        g.bead((surface+side,-202+k*10,0),2.6,"brass",7,4)


def tube(name,w,d,mat,inlay):
    """Paired open runners with milled edges and a graduated tuning scale."""
    g=Garment()
    for k in (-1,1):
        g.box((0,-142,k*(d-2)),(w*2,234,4),"chrome",radius=1.6,bevel=.8)
        g.box((k*(w-1.6),-141,0),(3.2,232,2*d-8),mat,radius=1.3,bevel=.71)
        for s in (-1,1):
            g.line([(k*w,-254,s*(d-2)),(k*w,-36,s*(d-2))],.94,"silver",5)
            g.line([(k*w,-237,s*(d-8)),(k*w,-46,s*(d-8))],1.3,"brass",5)
        g.line([(k*w,-247,0),(k*w,-44,0)],1.65,inlay,6)
        for j in range(11):
            size=13 if j%5==0 else 8 if j%2==0 else 4
            y=-224+j*16
            g.line([(k*w,y,8),(k*w,y-2,8+size)],1.08,"gold",5)
        axes=face_axes(k)
        g.gem((k*w,-137,-13),7,36,.83,"bronze",axes=axes)
        g.gem((k*(w+.7),-137,-13),5,27,.56,"enamel",axes=axes)
        g.gem((k*(w+1.2),-137,-13),2.8,11,.46,"opal",axes=axes)
    for y,h in ((-250,16),(-234,5),(-34,13)):
        collet(g,0,y,w+1,d+1,h,4,"brass" if h>6 else "pewter","chrome")
    g.save(name,"Engraved slide of a pilgrim's tuning reed")


def tine(g,side):
    # A lenticular section with a narrow polished edge and a deep central
    # fuller. The sharpened edge faces outwards, away from the other tine.
    reach=253 if side>0 else 234
    sections=[(-reach,.19,.24,27),(-reach+18,5,1.55,24),
              (-reach+49,8.4,2.28,21),(-145,9.3,3.8,19.5),
              (-112,9.4,4.2,18.3),(-84,10.2,4.5,17),(-69,13.8,4.6,14)]
    rows=[]
    for y,w,d,z in sections:
        ring=[(0,-1),(.85,-.83),(1,-.28),(.7,.13),(.96,.43),(.49,.81),
              (0,1),(-.49,.81),(-.96,.43),(-.7,.13),(-1,-.28),(-.85,-.83)]
        row=[(a*d,y,side*(z+b*w))for a,b in ring]
        rows.append(row)
    for i,mat in enumerate(("silver","pewter","chrome","silver","mask","chrome",
                            "chrome","mask","silver","chrome","pewter","silver")):
        g.grid([[p[i],p[(i+1)%12]]for p in rows],mat,flat=True,flip=side>0)
    for x in (-1,1):
        path=[(x*d*.81,y,side*(z+.05*w))for y,w,d,z in sections[1:]]
        g.line(path,[.53,.92,1.31,1.28,1.01,.71],"glint",6)
    for i in (0,-1):
        y,w,d,z=sections[i]
        g.cap((0,y,side*z),rows[i],"silver",flip=(i<0)==(side>0))


def fork():
    g=Garment()
    for s in (-1,1):
        tine(g,s)
    g.loft([(-81,4,26),(-74,5,29),(-64,5,29),(-39,4,23),(-23,4,23)],
           "silver",12,power=.52)
    collet(g,0,-66,6,30,9,2.5,"gold","chrome")
    for s in (-1,1):
        axes=face_axes(s)
        g.gem((s*5,-59,0),12,21,.78,"bronze",axes=axes)
        g.gem((s*5.7,-59,0),8,16,.47,"amber",axes=axes)
        g.gem((s*6,-59,0),4,9,.5,"glint",axes=axes)
    g.save("reed_fork","Unequal sharpened tines with luminous inlaid channels")


def geometry():
    tube(PARTS[0],16,43,"lead","amber")
    tube(PARTS[1],10.4,36,"pewter","iris")
    fork()


def fields(lines):
    for arm,side,prefix in ((114,-1,"pil_l"),(124,1,"pil_r")):
        for i,name in enumerate(PARTS):
            part=arm+3+i
            lines.extend([f"{part}.mount {arm}",f"{part}.model models/pil_{name}.gltf",
                          f"{part}.position {side*CENTRE/1000:g} 0 0",
                          f"{part}.slide -y {prefix}_{name}",
                          f"{part}.emission 6.4 3.6 1.7 mask",f"{part}.fade {prefix}_reed"])
