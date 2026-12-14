"""Weld actual intersections between the solids of a rigid railway prop."""
from solids import bounds, normal, sub, add, mul, dot, cross


def overlap(a,b):
    lo = tuple(map(max,a[0],b[0]))
    hi = tuple(map(min,a[1],b[1]))
    return (lo,hi) if all(x<=y for x,y in zip(lo,hi)) else None


def section(t,other,n):
    """Cut the interior of a triangle with the plane of a second triangle."""
    dist = [dot(n,sub(p,other[0])) for p in t]
    if min(dist)>=-1e-9 or max(dist)<=1e-9:
        return None
    points = []
    for i,b in enumerate(t):
        a,u,v = t[i-1],dist[i-1],dist[i]
        if (u>0)!=(v>0):
            points.append(add(a,mul(sub(b,a),u/(u-v))))
    return points


def seam(a,b,na,nb):
    s = section(a,b,nb)
    if not s:
        return
    t = section(b,a,na)
    if not t:
        return
    axis = max(range(3),key=lambda k:abs(s[0][k]-s[1][k]))
    low = max(min(p[axis] for p in seg) for seg in (s,t))
    high = min(max(p[axis] for p in seg) for seg in (s,t))
    if high-low<=1e-6:
        return
    def point(r):
        u,v = s
        fraction = (low+r*(high-low)-u[axis])/(v[axis]-u[axis])
        return add(u,mul(sub(v,u),fraction))
    return point(.23),point(.77)


def split(tri,points):
    """Split at both ends of a seam strictly inside the face."""
    cells = [tri]
    n = normal(tri)
    for p in points:
        for i,t in enumerate(cells):
            pieces = [(t[k-1],t[k],p) for k in range(3)]
            if all(dot(cross(sub(b,a),sub(c,a)),n)>2e-13 for a,b,c in pieces):
                cells[i:i+1] = pieces
                break
        else:
            return
    return cells


def candidates(shape, region):
    for i,t in enumerate(shape.triangles):
        box = bounds(t)
        if overlap(box,region):
            yield i,t,box,normal(t)


def conditioned(t):
    # A tiny angle can round to zero when computing a tangent frame.
    a,b,c = t
    ab,bc,ca = sub(b,a),sub(c,b),sub(a,c)
    area = cross(ab,bc)
    length = max(dot(v,v) for v in (ab,bc,ca))
    return dot(area,area) > (.0012*length)**2


def weld(a,b,region):
    # Avoid sewing along a shared plane. Let the assembler report that
    # a joint is missing if two parts only touch or one encloses another.
    target = list(candidates(b,region))
    if not target:
        return False
    for i,s,sb,sn in candidates(a,region):
        for j,t,tb,tn in target:
            if not overlap(sb,tb) or abs(dot(sn,tn))>.99999:
                continue
            line = seam(s,t,sn,tn)
            if not line:
                continue
            first,second = split(s,line),split(t,line)
            if first and second and all(map(conditioned,first+second)):
                a.triangles[i:i+1] = first
                b.triangles[j:j+1] = second
                return True
    return False


def join(prop):
    """Return one connected component, never link through empty space."""
    parts = prop.parts
    if not parts:
        raise ValueError("empty prop")
    group = list(range(len(parts)))
    # Try nearby components first. Stop as soon as the graph is connected.
    links = []
    for i,a in enumerate(parts):
        for j in range(i):
            b = parts[j]
            region = overlap(a.limits,b.limits)
            if not region:
                continue
            span = sub(*region)
            if any(abs(x)<1e-8 for x in span):
                continue
            links.append((-abs(span[0]*span[1]*span[2]),i,j,region))
    for _,i,j,region in sorted(links):
        if group[i]!=group[j] and weld(parts[i],parts[j],region):
            group = [group[i] if z==group[j] else z for z in group]
            if len(set(group))==1:
                return
    if len(set(group))==1:
        return
    def brief(i):
        p = parts[i]
        center = mul(add(*p.limits),.5)
        return f"{i}:{p.finish}/{p.kind} at {tuple(round(x,5) for x in center)}"
    islands = sorted(([i for i in range(len(parts)) if group[i]==k]
                      for k in sorted(set(group))), key=len)
    raise ValueError("unjoined parts " + " | ".join(
        ", ".join(brief(i) for i in island[:4]) + ("..." if len(island)>4 else "")
        for island in islands[:-1]))
