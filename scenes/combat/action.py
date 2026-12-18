"""A hand-keyed two-handed point, saved as a glTF 2.0 control rig.

Times are intervals at 60 Hz. Coordinates are right, up, back in centimetres.
The source is independent of the runtime pose solver and the wardrobe.
"""
from base64 import b64encode
import json
from math import cos, radians, sin
from struct import Struct


# The right boot takes weight at 35. Drive the hips through the guard after
# that contact. Let the rear heel catch the weight before drawing back.
# Time, travel, pelvis xyz, pelvis yaw/pitch/roll, chest ypr, head ypr.
# Angles are in degrees. Positive yaw faces right. Pitch bends forward.
BODY = [
    ( 0,   0.0, ( 0,90, 0), (  6, 5, 0), ( 14, 7, 0), ( 2,12, 0)),
    ( 6,  -1.3, (-2,88, 1), ( 13, 6,-2), ( 19,11,-4), ( 3,13,-1)),
    (14,  -6.4, (-5,82, 2), ( 21, 8,-3), ( 34,16,-7), ( 3,14,-3)),
    (21,  -3.2, (-7,77, 3), ( 25, 8,-4), ( 42,11,-8), ( 4, 9,-4)),
    (25,   7.3, (-6,76, 2), ( 21, 7,-5), ( 39, 5,-6), ( 4, 6,-3)),
    (30,  31.7, (-3,78,-1), ( 11, 6,-4), ( 32, 4,-6), ( 3, 5,-2)),
    (35,  55.8, ( 2,80,-5), ( -3, 9,-3), ( 21,10,-4), ( 2, 8,-2)),
    (39,  64.9, ( 6,76,-9), (-14,14,-2), (  9,20,-7), ( 0, 9,-4)),
    (44,  70.0, ( 7,70,-13),(-21,18,-2), ( -9,33,-7), (-2, 9,-3)),
    (47,  71.4, ( 8,68,-13),(-23,19,-2), (-14,38,-5), (-1, 8,-2)),
    (51,  71.7, ( 8,69,-12),(-20,17, 0), (-13,37,-3), ( 0, 6,-1)),
    (59,  70.4, ( 5,74,-7), (-13,15, 2), ( -3,27, 4), ( 0, 7, 2)),
    (68,  65.2, ( 0,81,-2), (  1, 8, 3), ( 11,13, 6), ( 1, 9, 3)),
    (78,  59.8, (-1,88, 1), ( 10, 4, 2), ( 18, 5, 1), ( 2,11, 1)),
    (90,  59.1, ( 0,90, 0), (  6, 5, 0), ( 14, 7, 0), ( 2,12, 0)),
]
# Delay the point behind the shoulders. The blade rises outside the mask,
# dips at release, settles on the ribs and peels away to the left.
# Time, hilt xyz, blade azimuth/elevation/edge rotation.
STEEL = [
    ( 0, ( 10,113,-57), ( 24,-19, 92)),
    ( 7, ( 16,108,-54), ( 31,-15, 88)),
    (13, ( 25,111,-43), ( 36,  3, 80)),
    (20, ( 34,122,-33), ( 34, 29, 69)),
    (26, ( 37,141,-28), ( 25, 60, 62)),
    (30, ( 35,149,-31), ( 15, 66, 60)),
    (33, ( 32,150,-36), (  6, 53, 56)),
    (36, ( 27,143,-45), ( -6, 20, 54)),
    (39, ( 18,127,-65), ( -8,  1, 60)),
    (43, (  8,123,-88), ( -4,  1, 72)),
    (47, (  2,118,-97), ( -1,  1, 76)),
    (50, (  1,115,-96), ( -2,  0, 75)),
    (55, ( -2,107,-83), ( -6, -6, 69)),
    (62, ( -6, 96,-58), (-14,-18, 53)),
    (70, ( -3,103,-54), (-10,-26, 59)),
    (78, (  8,115,-58), ( 11,-24, 80)),
    (84, ( 11,116,-58), ( 22,-20, 91)),
    (90, ( 10,113,-57), ( 24,-19, 92)),
]
INTERVALS = BODY[-1][0]


def compose(a,b):
    x,y,z,w = a
    i,j,k,r = b
    return (w*i+x*r+y*k-z*j, w*j+y*r+z*i-x*k, w*k+z*r+x*j-y*i, w*r-x*i-y*j-z*k)


def axis(n,deg):
    h = radians(deg)*.5
    return tuple(sin(h) if i==n else 0 for i in range(3))+(cos(h),)


def torso(angles):
    turn,bend,roll = angles
    return compose(axis(1,-turn),compose(axis(2,roll),axis(0,-bend)))


def sword(angles):
    yaw,elevation,edge = angles
    return compose(axis(1,-yaw),compose(axis(0,elevation-90),axis(1,edge)))


def relative(parent,child):
    x,y,z,w = parent
    return compose((-x,-y,-z,w),child)


def derivatives(times, rows):
    """Flat extrema and a harmonic mean of successive slopes elsewhere."""
    def slope(a,b,c,left,right):
        u,v = (b-a)/left,(c-b)/right
        return 2*u*v/(u+v) if u*v>0 else 0
    data = []
    for i,point in enumerate(rows):
        if i and i+1 < len(rows):
            l,r = times[i]-times[i-1],times[i+1]-times[i]
            tangent = tuple(slope(a,b,c,l,r) for a,b,c in zip(rows[i-1],point,rows[i+1]))
        else:
            tangent = (0,)*len(point)
        data.extend((tangent,point,tangent))
    return data


def write(file):
    """Emit the same upper body with a stepping root and a stationary one."""
    nodes = [
        dict(name="Travel",children=[1,4]),
        dict(name="Hips",translation=[0,.958,0],children=[2]),
        dict(name="Ribs",translation=[0,.393,0],children=[3]),
        dict(name="Gaze",translation=[0,.33,-.016]),
        dict(name="Hilt",children=[5,6]),
        dict(name="LowerGrip",translation=[0,-.143,0]),
        dict(name="Point",translation=[0,1.162,0]),
    ]
    data = bytearray()
    accessors,views = [],[]
    def pack(rows):
        width = len(rows[0])
        fmt = Struct("<"+"f"*width)
        start = len(data)
        for row in rows:
            data.extend(fmt.pack(*row))
        desc = dict(type={1:"SCALAR",3:"VEC3",4:"VEC4"}[width],componentType=5126,
                    bufferView=len(views),count=len(rows))
        if width==1:
            desc.update(min=[rows[0][0]],max=[rows[-1][0]])
        accessors.append(desc)
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(data)-start))
        return len(accessors)-1

    def times(sheet):
        t = [row[0]/60 for row in sheet]
        return t,pack([(s,) for s in t])
    body,steel = times(BODY),times(STEEL)
    def spline(keys,rows):
        seconds,ref = keys
        output = pack(derivatives(seconds,rows))
        return dict(input=ref,output=output,interpolation="CUBICSPLINE")

    def metres(row):
        return tuple(v*.01 for v in row)
    hips = [torso(row[3]) for row in BODY]
    ribs = [torso(row[4]) for row in BODY]
    head = [torso(row[5]) for row in BODY]
    curves = [
        spline(body,[metres(row[2]) for row in BODY]),
        spline(body,hips),
        spline(body,list(map(relative,hips,ribs))),
        spline(body,list(map(relative,ribs,head))),
        spline(steel,[metres(row[1]) for row in STEEL]),
        spline(steel,[sword(row[2]) for row in STEEL]),
    ]
    targets = [(0,"translation"),(1,"translation"),(1,"rotation"),
               (2,"rotation"),(3,"rotation"),(4,"translation"),(4,"rotation")]
    channels = [dict(sampler=i,target=dict(node=n,path=p)) for i,(n,p) in enumerate(targets)]
    actions = []
    for name in ("Step","Hold"):
        path = [(0,0,-row[1]*.01 if name=="Step" else 0) for row in BODY]
        actions.append(dict(name=name,channels=channels,samplers=[spline(body,path),*curves]))
    uri = "data:application/octet-stream;base64,"+b64encode(data).decode()
    doc = dict(asset=dict(version="2.0",generator="Auteur motion study"),
               scene=0,scenes=[dict(nodes=[0])],nodes=nodes,animations=actions,
               buffers=[dict(uri=uri,byteLength=len(data))],bufferViews=views,accessors=accessors)
    file.write_text(json.dumps(doc,indent=2)+"\n")
    return file
