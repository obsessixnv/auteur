"""Three passenger compartments on a stepped frame, with a working wheelset."""
from math import hypot, sin, cos, pi, atan
from workshop import (Mesh, Bench, bodies, world, norm, turn_x, turn_y, turn_z,
                      turned, save, face)

GRADE = .27
PITCH = atan(GRADE)
RUN = 25.2
TICKS = 360
HALF = 1.29
BAY = 2*HALF+.012
GAUGE = .824
TYRE = .317
EYE = (8.95, .62, 11.6)
LOOK = (.24,1.815,0)


def canopy(name,width):
    # A rolled metal roof, three joined curves at each end.
    m=Mesh()
    section=[]
    for i in range(25):
        a=(i/24-.5)*pi
        z=1.245*sin(a)
        section.append((.25*cos(a),z))
    depth=.073
    for i,((a,u),(b,v)) in enumerate(zip(section,section[1:])):
        for delta,side in [(0,1),(-depth,-1)]:
            p=[(-width,a+delta,u),(-width,b+delta,v),(width,b+delta,v),(width,a+delta,u)]
            uv=[(0,i/24),(0,(i+1)/24),(1,(i+1)/24),(1,i/24)]
            face(m,p,(0,side,0),uv)
        for side in (-1,1):
            x=width*side
            face(m,[(x,a,u),(x,a-depth,u),(x,b-depth,v),(x,b,v)],(side,0,0))
    for a,z in [section[0],section[-1]]:
        face(m,[(-width,a,z),(width,a,z),(width,a-depth,z),(-width,a-depth,z)],(0,0,z))
    save(m,name,"copper","rolled standing seam carriage roof")


def window():
    # The outer edge sits in the sash. A shallow bow in each pane
    # changes the reflected direction across the glass.
    m=Mesh()
    rings=[]
    for k in range(6):
        r=1-k/6
        pts=[]
        for i in range(4):
            a=i*pi/2
            x=.295*(1 if i in (0,3) else -1)
            y=.442*(1 if i<2 else -1)
            for j in range(5):
                angle=a+j*pi/8
                pts.append(((x+.061*cos(angle))*r,(y+.061*sin(angle))*r,.029*(1.-r*r)))
        rings.append(pts)
    def pane(points):
        uv=[(.5+x/.714,.5-y/1.008) for x,y,z in points]
        face(m,points,(0,0,1),uv)
    for i in range(20):
        for a,b in zip(rings,rings[1:]):
            pane((a[i-1],a[i],b[i],b[i-1]))
        pane((rings[-1][i-1],rings[-1][i],(0,0,.029)))
    # The reflected sky should travel smoothly across the rounded glass.
    m.normals=[norm((x*.55,y*.32,1)) for x,y,z in m.positions]
    save(m,"glass","pane","bowed cold blue window with four radiused corners")


def eaves(w):
    w.body((0,2.278,0),(2.6,.33,2.49),model="roof")
    for x in (-1.229,-.623,.011,.64,1.233):
        w.body((x,2.30,0),(.039,.33,2.49),"C3DEDD",model="seam")
    for z in (-1,1):
        w.pin((0,2.235,1.235*z),.036,2.62,"brass",q=turn_y(pi/2))
    # One low vent in each roof, sheltered under an overhanging mushroom.
    w.pin((0,2.554,0),.134,.197,"steel",q=turn_x(pi/2))
    w.pin((0,2.658,0),.195,.049,"copper",q=turn_x(pi/2))


def side(w,sign):
    w.plank((0,.375,0),(2.536,.724,.105),sign,bevel=.014)
    for pos,height,thickness,material in [
            (.005,.096,.131,"cherry"),(.78,.117,.157,"cherry"),
            (.831,.032,.175,"brass"),(.868,.047,.130,"varnish"),
            (1.435,1.098,.088,"ivory"),(2.025,.082,.14,"varnish"),
            (2.12,.155,.119,"ivory"),(2.181,.037,.157,"cherry")]:
        w.plank((0,pos,0),(2.556,height,thickness),material,bevel=.008)
    for x in (-1.217,-.405,.405,1.217):
        w.plank((x,1.44,.012),(.087,1.128,.134),"ivory",bevel=.010)
        w.plank((x,1.44,.079),(.026,1.128,.02),"varnish")
    for x in (-.81,0,.81):
        w.body((x,1.437,.048),(.712,1.006,.029),model="glass")
        w.plank((x,1.781,.073),(.745,.046,.039),"brass",bevel=.007)
        w.plank((x,1.742,.074),(.745,.045,.047),"ivory",bevel=.006)
        w.pin((x,2.108,.060),.038,.017,"brass")
        # Sliding sash, with a finger pull along its bottom edge.
        w.plank((x,.947,.083),(.248,.038,.023),"brass",bevel=.009)
        for corner in (-.091,.091):
            w.pin((x+corner,.947,.094),.012,.013,"rail")
    for sign_x in (-1,1):
        x=1.211*sign_x
        w.plank((x,.366,.057),(.107,.722,.047),"cherry")
        for y in (.135,.567):
            w.pin((x,y,.126),.031,.126,"brass")
        w.pin((x,.351,.180),.024,.462,"brass",q=turn_x(pi/2))
        w.pin((x,2.094,.06),.034,.024,"brass")
    # Running board and a step under the passenger door.
    w.plank((0,-.099,.028),(2.507,.071,.213),"varnish")
    w.plank((0,-.091,.139),(2.502,.034,.023),"brass")
    w.plank((.006,-.286,.033),(1.044,.084,.257),"spruce")
    for x in (-.412,.412):
        w.plank((x,-.212,.055),(.045,.21,.062),"steel")
        w.pin((x,-.294,.169),.026,.028,"brass")


def end(w,front):
    # This wall faces either downhill or uphill. It is also the frame
    # into which the end windows and outside grab rails are let.
    w.plank((0,.394,0),(2.229,.834,.092),"cherry",bevel=.023)
    w.plank((0,1.467,0),(2.194,1.321,.089),"ivory",bevel=.019)
    w.plank((0,2.148,0),(2.227,.153,.149),"cherry",bevel=.012)
    w.plank((0,.826,0),(2.259,.086,.165),"varnish")
    for x in (-.47,.47):
        w.body((x,1.439,.064),(.712,1.006,.029),model="glass")
        w.plank((x,1.785,.083),(.785,.043,.039),"ivory")
    w.plank((0,1.443,.051),(.082,1.184,.114),"varnish")
    for y in (.07,.74,2.1):
        w.plank((0,y,.06),(2.245,.04,.055),"brass")
    for s in (-1,1):
        w.pin((s*.986,1.465,.139),.027,1.11,"brass",q=turn_x(pi/2))
        for y in (.928,1.99):
            w.pin((s*.986,y,.101),.046,.102,"brass")
        w.body((s*.773,.456,.177),(.35,.35,.29),model="headlight")
        w.pin((s*.773,.456,.291),.123,.059,"ivory","FFF2CF" if front else "FF4837")
        w.pin((s*.773,.456,.328),.115,.019,"ivory","FFFDEF" if front else "CF2241")
    w.plank((0,.41,.068),(1.045,.512,.081),"seven",bevel=.012)
    w.plank((0,-.103,.098),(2.465,.149,.257),"steel",bevel=.019)
    for x in (-.82,.82):
        w.pin((x,-.124,.237),.074,.34,"steel")
        w.pin((x,-.124,.415),.132,.089,"rail")


def cabins(w):
    canopy("roof",1.293)
    canopy("seam",.019)
    window()
    turned("headlight","brass",[(0,-.14),(.128,-.14),(.161,-.111),
                                 (.161,.048),(.184,.088),(.184,.142),
                                 (.163,.169),(.127,.169),(.121,.11),(0,.11)],36)
    for i,sign in [(-1,"sunrise"),(0,"lettering"),(1,"seven")]:
        x=i*BAY
        bed=w.child((x,1.078+GRADE*x,0))
        bed.plank((0,-.053,0),(2.572,.183,2.203),"varnish",bevel=.019)
        for j in (-1,1):
            side(bed.child((0,0,1.10*j),turn_y(pi if j<0 else 0)),sign)
            if j==i:
                end(bed.child((j*1.292,0,0),turn_y(j*pi*.5)),j==1)
            else:
                bed.plank((j*1.259,1.119,0),(.052,2.23,2.115),"varnish")
            bed.plank((.019,2.158,.851*j),(2.521,.142,.5),"spruce")
        bed.plank((0,2.211,0),(2.568,.092,2.29),"varnish")
        # A pair of triangular brackets supports each level floor.
        for z in (-.897,.897):
            bed.post((-1.15,-.11,z),(-1.15,-.846,z),.102,.089,"steel")
            bed.post((-1.129,-.861,z),(.39,-.132,z),.092,.084,"steel")
            bed.post((.0,-.46,z),(.0,-.123,z),.118,.11,"steel")
            bed.post((-.195,-.479,z),(1.142,-.142,z),.138,.111,"steel")
            bed.plank((.016,-.148,z),(2.523,.083,.237),"steel")
            for x in (-1.122,-.04,.783):
                bed.pin((x,-.155,z*1.127),.041,.039,"brass")
        eaves(bed)


def wheels(w):
    profile=[(0,-.132),(.317,-.132),(.356,-.105),(.356,-.085),(.317,-.071),
             (TYRE,.04),(.292,.065),(.26,.065),(.249,.037),(.095,.037),
             (.077,.075),(.06,.080),(0,.080)]
    turned("wheel","wheel",profile,48,True)
    level=TYRE*hypot(1,GRADE)
    # Centre of each axle sits a tyre radius above the pitched line.
    axle=[-3.046,-1.078,1.078,3.046]
    for x in axle:
        w.pin((x,GRADE*x+level,0),.074,1.72,"rail")
        # Separate bearing blocks and laminated suspension springs.
        for side in (-1,1):
            hanger=w.child((x,GRADE*x+level,side*.95),turn_z(PITCH))
            hanger.plank((0,.121,0),(.143,.311,.071),"steel",bevel=.026)
            for i in range(3):
                hanger.plank((0,.245+i*.037,0),(.476+.128*i,.033,.122),
                             "rail","A68B76",bevel=.011)
            hanger.pin((0,0,0),.104,.094,"steel")
            hanger.pin((0,0,side*.055),.065,.047,"brass")
    world.extend([f"value.first_wheel {len(bodies)+1}",f"value.tyre {TYRE}"])
    for x in axle:
        for side_z in (1,-1):
            w.body((x,GRADE*x+level,GAUGE*side_z),(.712,.712,.212),
                   q=turn_y(0 if side_z>0 else pi),model="wheel")


def coach():
    origin=(-RUN*.5,-RUN*.5*GRADE,0)
    w=Bench(origin)
    cabins(w)
    line=w.child((0,0,0),turn_z(PITCH))
    for sign in (-1,1):
        line.plank((0,.545,.663*sign),(8.252,.225,.153),"steel",bevel=.014)
        line.plank((0,.660,.820*sign),(8.208,.043,.113),"cherry",bevel=.009)
    line.plank((0,.49,0),(7.63,.37,1.122),"steel","807D7A",bevel=.043)
    line.plank((0,.298,0),(6.788,.178,.657),"steel")
    # The hauling cable runs in a central shoe that descends from the frame.
    line.plank((2.801,.123,0),(.465,.178,.099),"steel",bevel=.014)
    line.plank((2.801,.041,0),(.518,.058,.132),"brass",bevel=.009)
    wheels(w)
    world.extend([f"value.last_car {len(bodies)}",f"value.grade {GRADE}",
                  f"value.run {RUN}",f"value.duration {TICKS}"])
    return w.at(EYE),w.at(LOOK)
