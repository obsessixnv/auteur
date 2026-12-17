"""Leaded windows of the Reliquary, seen by a parallel light shaft.

Run as a standalone bake after editing keep_glazier.py or keep_lancet.py.
A pane covers four by nine vertical metres centred on y=5.75. Its X axis
is reversed because the painter faces local +Z and light travels along −Z.
Rows describe the three frame types, columns the red, moon and amber stories.
"""
from math import ceil, cos, hypot, pi, radians, sin
from pathlib import Path
import shutil
from struct import pack
from zlib import compress, crc32

from keep_glazier import SIZE, WIDTH, pane, rose
from keep_lancet import GLASS, MID, OCULUS, SETBACK, glass


PITCH=112
WIDTH_PX=4*PITCH
HEIGHT_PX=9*PITCH
CENTRE=5.75
TOP=CENTRE+4.5
SAMPLES=2


def project(keep,key,group,colour,kind):
    """Aim a parallel shaft from behind this pane at the crossing."""
    sheet="keep_prism.png"
    if "projections" not in keep.built:
        shutil.copyfile(Path(__file__).with_name(sheet),keep.models/sheet)
        keep.lines.append("world.projections models/"+sheet)
        keep.built.add("projections")
    x,y,z,yaw=group
    slope=radians(-25.5)
    # The window faces +Z, the projector faces -Z. Set its back plane
    # beyond the entire tilted opening, including the bottom edge.
    heading=yaw-pi if yaw>0 else yaw+pi
    offset=GLASS-SETBACK-2.3*cos(slope)
    centre=x+offset*sin(yaw),y+CENTRE-2.3*sin(slope),z+offset*cos(yaw)
    c,s=cos(heading*.5),sin(heading*.5)
    a,b=cos(slope*.5),sin(slope*.5)
    rotation=c*b,s*a,-s*b,c*a
    width=WIDTH_PX/PITCH
    height=HEIGHT_PX/PITCH*cos(slope)
    crop=colour*WIDTH_PX,kind*HEIGHT_PX,WIDTH_PX,HEIGHT_PX

    def numbers(values):
        return " ".join(f"{n:.9g}" for n in values)

    keep.lines.extend(f"{15000+key}.{line}" for line in (
        "body static","shape ball .015","collision off",
        "position "+numbers(centre),"rotation "+numbers(rotation),
        "projector "+numbers((width,height,29,7.6,.023,*crop))))


def rgba_png(path,width,height,rows):
    """Write a straight-alpha PNG, sRGB channels with linear coverage."""
    def block(tag,data):
        return pack('>I',len(data))+tag+data+pack('>I',crc32(tag+data))
    scanlines=b''.join(b'\0'+row for row in rows)
    assert len(scanlines)==height*(4*width+1)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+
        block(b'IHDR',pack('>2I5B',width,height,8,6,0,0,0))+
        block(b'sRGB',b'\0')+block(b'IDAT',compress(scanlines,8))+block(b'IEND',b''))


def pieces(cartoon):
    """Opaque lead, each jewel left at the colour mixed by the glazier."""
    rows=cartoon.rows
    bank=[bytes((*c,255)) for c in cartoon.pieces]
    strip=[]
    for j,row in enumerate(rows):
        result=bytearray()
        above=rows[max(0,j-1)]
        below=rows[min(len(rows)-1,j+1)]
        for i,k in enumerate(row):
            a=0
            if k and 0<i<len(row)-1 and k==row[i-1] and k==above[i]:
                a=255 if k==row[i+1] and k==below[i] else 89
            result+=bank[k] if a==255 else bytes((*cartoon.pieces[k],a))
        strip.append(result)
    return strip


def source():
    panels=[pieces(pane(k)) for k in range(6)]
    roses=[pieces(rose(k)) for k in range(3)]
    def join(group):
        return [b''.join(line) for line in zip(*group)]
    return join(panels)+join(roses)


def aperture(frame,y):
    """Intervals obscured by saddle bars. The masonry is outside the glass."""
    if frame==2:
        if abs(y-2.119)<.0295 or abs(y-2.833)<.0295:
            return -1
        if abs(y-4.629)<.623:
            return 1
    elif abs(y-2.729)<.026 or abs(y-4.958)<.026 or abs(y-6.311)<.026:
        return -1
    return 2 if y>OCULUS-1.176 else 0


def spans(vertices):
    """Rasterize the authored glazing triangles with their exact exported UVs."""
    scale=PITCH*SAMPLES
    for i in range(0,len(vertices),3):
        triangle=[((2-x)*scale,(TOP-y)*scale,SIZE*u,SIZE*v)
                  for x,y,z,nx,ny,nz,u,v in vertices[i:i+3]]
        start=ceil(min(q[1] for q in triangle)-.5)
        stop=ceil(max(q[1] for q in triangle)-.5)
        for j in range(start,stop):
            line=[]
            for n,(x,y,u,v) in enumerate(triangle):
                xx,yy,uu,vv=triangle[n-1]
                if (y>j+.5)!=(yy>j+.5):
                    t=(j+.5-y)/(yy-y)
                    line.append((x+(xx-x)*t,u+(uu-u)*t,v+(vv-v)*t))
            if len(line)==2:
                (a,u,v),(b,r,s)=sorted(line)
                lo,hi=ceil(a-.5),ceil(b-.5)
                if hi>lo:
                    du,dv=(r-u)/(b-a),(s-v)/(b-a)
                    yield j,lo,hi,u+du*(lo+.5-a),v+dv*(lo+.5-a),du,dv


def panel(art,colour,frame):
    """Sample at twice the destination pitch to preserve the fine lead seams."""
    scale=PITCH*SAMPLES
    rows=[bytearray(4*WIDTH_PX*SAMPLES) for _ in range(HEIGHT_PX*SAMPLES)]
    for j,lo,hi,u,v,du,dv in spans(glass(colour,frame).mesh.vertices):
        y=TOP-(j+.5)/scale
        shape=aperture(frame,y)
        if shape<0:
            continue
        row=rows[j]
        for i in range(lo,hi):
            x=2-(i+.5)/scale
            if shape==0 or (shape==1 and hypot(abs(x)-MID,y-4.629)<.598) or (
                    shape==2 and hypot(x,y-OCULUS)<1.131):
                addr=4*int(u)
                row[4*i:4*i+4]=art[int(v)][addr:addr+4]
            u+=du
            v+=dv
    return rows


def reduce_rows(rows):
    """Average transmitted radiance in linear RGB, retaining straight alpha."""
    assert SAMPLES==2
    linear=[round(65535*(x/3294.6 if x<11 else ((x/255+.055)/1.055)**2.4)) for x in range(256)]
    encoded=[round(255*(12.92*x/65535 if x<205 else 1.055*(x/65535)**(1/2.4)-.055)) for x in range(65536)]
    result=[]
    for top,bottom in zip(rows[::2],rows[1::2]):
        row=bytearray(len(top)//2)
        for i in range(0,len(top),8):
            a,b,c,d=top[i+3],top[i+7],bottom[i+3],bottom[i+7]
            total=a+b+c+d
            if total:
                offset=i//2
                for n in range(3):
                    k=i+n
                    light=a*linear[top[k]]+b*linear[top[k+4]]+c*linear[bottom[k]]+d*linear[bottom[k+4]]
                    row[offset+n]=encoded[(light+total//2)//total]
                row[offset+3]=(total+2)//4
        result.append(row)
    return result


def bake(directory):
    art=source()
    rows=[]
    for frame in range(3):
        cells=[reduce_rows(panel(art,c,frame)) for c in range(3)]
        rows.extend(b''.join(triple) for triple in zip(*cells))
    rgba_png(directory/'keep_prism.png',3*WIDTH_PX,3*HEIGHT_PX,rows)


if __name__=='__main__':
    bake(Path(__file__).parent)
