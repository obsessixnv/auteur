"""Rigging, thick folded canvas, lanterns and worn nautical fittings."""
from __future__ import annotations

from math import cos,sin,pi,tau
from random import Random
from pathlib import Path
import json

from castle.stonework import O,Y,X,Z,add,sub,mul,offset,lerp,length,unit,cross


def line(g,a,b,r=.028,*,m="line",sag=.42,segments=6):
    """Approximate the catenary between two eyes, with slack below the chord."""
    def pt(i):
        t=i/segments
        return offset(lerp(a,b,t),Y,-sag*4*t*(1-t))
    for j in range(segments):
        g.pole(m,pt(j),pt(j+1),r,sides=5,cap=False)


def spar(g,a,b,r,*,m="oak",r2=None,bindings=(),sides=9):
    t=r2 or r
    g.pole(m,a,b,r,sides=sides,r2=t)
    axis=unit(sub(b,a))
    for f in bindings:
        p=lerp(a,b,f)
        width=(t*f+r*(1-f))*1.13
        g.pole("iron",offset(p,axis,-width*.36),offset(p,axis,width*.36),width,sides=sides)


def canvas(g,rng,m,top_l,top_r,bot_l,bot_r,*,across=12,down=9,
           blow=.51,scallop=.35,shred=.31,holes=.05,uv=(1.,1.),gust=None):
    """Torn double-faced sail. Woven grain follows the hanging length."""
    ref_n=unit(cross(sub(bot_l,top_l),sub(top_r,top_l)))
    ends=[]
    for i in range(across+1):
        a=rng.random()
        ends.append(1-shred*(a**2.5+.18*sin(i*1.41)))
    pts=[]
    if gust:
        strips,folds,theta,phase=gust
        cuts=[round(i*across/strips) for i in range(strips+1)]
        rows=[max(1,round(down*(.16+.42*j/(folds-1)))) for j in range(folds)]
        tail=.792*rows[-1]/down
    for j in range(down+1):
        row=[]
        for i in range(across+1):
            u,v=i/across,j/down
            if gust:
                v=.792*v if j<=rows[-1] else tail+(max(ends[i],tail+.084)-tail)*(j-rows[-1])/(down-rows[-1])
            else:
                v+=v**1.45*(ends[i]-1)
            p=lerp(lerp(top_l,top_r,u),lerp(bot_l,bot_r,u),v)
            p=offset(p,Y,-scallop*sin(pi*u)*(.32+.68*v))
            fold=.15*sin(tau*(u*5+v*.083))+.074*sin(tau*(u*3.14-v*.13))+.08*sin(tau*(u*8-.09*v))
            curl=sin(v*pi*.82)*(sin(u*pi)*.94+fold)+.2*sin(v*pi*2.7-u*2.4)*v
            p=offset(p,ref_n,blow*curl)
            row.append((p,(u*uv[0],v*uv[1])))
        pts.append(row)
    # Draw holes in row order before separating the moving pieces. Later
    # decoration uses the same seeded random stream regardless of the rig.
    torn={(i,j) for j in range(down) for i in range(across)
          if i>0 and i<across-1 and j>1 and rng.random()<holes*(j/down)**1.37}

    def cloth(x0,x1,y0,y1):
        for j in range(y0,y1):
            for i in range(x0,x1):
                notch=(i,j) in torn
                cell=(pts[j+1][i],pts[j+1][i+1],pts[j][i+1],pts[j][i])
                for side in (-1,1):
                    q=[offset(p,ref_n,.006*side) for p,t in cell]
                    st=[(u*3.1,v*4.5) for p,(u,v) in cell]
                    if notch:
                        # Tears start at different corners and follow the weave.
                        # Avoid straight-sided rectangular missing patches.
                        k=(i+j*3)%4
                        q=q[k:]+q[:k]
                        st=st[k:]+st[:k]
                    g.tri(m,q[0],q[1],q[2],uv=st[:3],flip=side<0)
                    if not notch:
                        g.tri(m,q[0],q[2],q[3],uv=(st[0],st[2],st[3]),flip=side<0)
    if not gust:
        cloth(0,across,0,down)
        return
    # Only the seam is straight. Each span between two seams keeps the
    # measured belly, folds and varying torn lengths of the original canvas.
    for j in range(down+1):
        separation=min(abs(j-h) for h in rows)
        tension=min(1.,.294*separation)
        if j>rows[-1]:
            tension=min(1.,.46*separation)
        for a,b in zip(cuts,cuts[1:]):
            p,q=pts[j][a][0],pts[j][b][0]
            for i in range(a+1,b):
                flat=lerp(p,q,(i-a)/(b-a))
                pts[j][i]=(lerp(flat,pts[j][i][0],tension),pts[j][i][1])
    cloth(0,across,0,rows[0])
    for strip,(a,b) in enumerate(zip(cuts,cuts[1:])):
        for k,(j,t) in enumerate(zip(rows,rows[1:]+[down])):
            p,q=g.point(pts[j][a][0]),g.point(pts[j][b][0])
            axis=unit(sub(q,p))
            pivot=lerp(p,q)
            number=10100+len(g.folds)
            amplitude=theta*((k+1)/folds)**1.47
            row=(number,k,*pivot,*axis,amplitude,phase+strip*.684,k*1.283)
            g.folds.append(row)
            with g.joint("sail_fold",number,pivot):
                cloth(a,b,j,t)


def wind_rule(dest,folds):
    source=Path(__file__).with_name("wind.ts").read_text()
    table=",\n".join("  "+json.dumps(row,separators=(",",":")) for row in folds)
    header="// Generated cloth pivots in world metres.\nconst SALT_FOLDS:number[][] = [\n"+table+"\n]\n"
    Path(dest,"saltwind.ts").write_text(header+source)


def lantern(g,p,*,scale=1,blue=False,light=0,radius=5.9,shadow=None,bracket=0):
    """Small vented firebox, with the point light just outside its glazing."""
    k=scale
    with g.frame(p):
        g.lathe("bronze",O,[(-.371*k,.075*k),(-.346*k,.116*k),(-.269*k,.135*k)],sides=6,spin=pi/6)
        if bracket:
            # Positive bracket length reaches back to a wall along local -Z.
            v=-.376*k
            g.beam("iron",(0,v,.076*k),(0,v,-bracket),.087*k,.103*k)
            g.beam("bronze",(0,v,-.033*k),(0,v-.291*k,-bracket),.051*k,.07*k)
            g.box("iron",(0,v-.127*k,-bracket+.052),(.21*k,.538*k,.12))
        for y in (-.24,.24):
            g.lathe("iron",(0,y*k,0),[(-.052*k,.174*k),(-.029*k,.202*k),(.014*k,.202*k),(.048*k,.172*k)],
                    sides=6,spin=pi/6,smooth=False)
        g.lathe("bronze",O,[(.27*k,.226*k),(.32*k,.226*k),(.417*k,.092*k),(.46*k,.099*k)],sides=6,spin=pi/6,smooth=False)
        g.ring("iron",(0,.535*k,0),.084*k,.034*k,.034*k,steps=7)
        g.lathe("blue" if blue else "wick",O,[(-.214*k,.142*k),(.214*k,.142*k)],sides=6,spin=pi/6,smooth=False,cap=False)
        for i in range(6):
            a=(i+.5)*tau/6
            g.box("bronze",(.17*k*cos(a),0,.17*k*sin(a)),(.037*k,.51*k,.037*k),omit="bt")
        if light:
            g.lamp((0,0,.24*k),(.23,.71,.99) if blue else (1,.56,.22),light,radius,shadow=shadow,
                   bulb=.021*k,emission=(.24,2.4,5.4) if blue else (7.2,2.74,.65))


def bollard(g,p,r=.173,h=.68):
    with g.frame(p):
        g.lathe("iron",O,[(0,r*1.31),(.088*h,1.31*r),(.158*h,r),(.8*h,r*.87),(.86*h,1.24*r),(h,1.24*r)],
                sides=10)
        g.pole("bronze",(-r*1.69,h*.65,0),(r*1.69,h*.65,0),.25*r,sides=8)
        g.lathe("line",O,[(.33*h,1.07*r),(.41*h,1.11*r),(.51*h,1.08*r)],sides=10)


def barrel(g,p,*,r=.41,h=1.04):
    with g.frame(p):
        g.lathe("oak",O,[(0,.87*r),(.25*h,.97*r),(.51*h,r),(.75*h,.967*r),(h,.86*r)],
                sides=12,smooth=False)
        for y,w in ((.049,.91),(.215,.989),(.72,.993),(.93,.921)):
            g.lathe("iron",O,[(y*h,r*w),((y+.049)*h,r*w)],sides=12,smooth=False)
        g.box("bilge",(0,h+.016,0),(.28*r,.049,1.66*r),omit="b")


def crate(g,p,w=.95,*,turn=0):
    with g.frame(p,turn=turn):
        g.box("bilge",(0,w*.5,0),(w*.95,w*.95,w*.95))
        for s in (-1,1):
            for t in (-1,1):
                g.box("oak",(s*w*.49,w*.5,t*w*.49),(.09*w,w,.09*w))
                h=w*(.5+t*.46)
                g.box("oak",(0,h,s*w*.48),(.94*w,.07*w,.069*w))
                g.box("oak",(s*w*.48,h,0),(.071*w,.08*w,.93*w))
            g.beam("oak",(-.44*w,.07*w,s*.48*w),(.44*w,.93*w,s*.48*w),.131*w,.071*w)
            g.beam("oak",(s*.48*w,.07*w,-.44*w),(s*.48*w,.93*w,.44*w),.13*w,.071*w,front=X)
