"""Describe the sampled foreground, its closest rivals and a source for each finding."""
from collections import Counter
from math import floor

from ..project import require


def inclusion(h, rectangles):
    cols,rows=h["columns"],h["rows"]
    result=bytearray([1])*(cols*rows)
    if not rectangles:
        return result
    step=h["step"]
    def axis(n,pixels):
        return [(min(pixels-1, i*step+step//2)+0.5)/pixels for i in range(n)]
    x=axis(cols,h["width"])
    y=axis(rows,h["height"])
    for l,t,r,b in rectangles:
        ix=[i for i,u in enumerate(x) if l<=u<r]
        if ix:
            for j,v in enumerate(y):
                if t<=v<b:
                    result[j*cols+ix[0]:j*cols+ix[-1]+1]=bytes(len(ix))
    require(any(result),"Exclusions removed every sample")
    return result


def quantile(values, q):
    """Lower order statistic, including at the ends. Empty is missing evidence."""
    if not values:
        return None
    return sorted(values)[floor((len(values)-1)*q)]


def pct(n, d):
    return n * 100. / d if d else None


def locate(owners, source, slot):
    owner = owners[slot]
    if not slot:
        return {"kind":"background"}
    lines = source.get(int(owner["id"]), {})
    primary = next((lines[k] for k in ("model","deform","skin","shape") if k in lines), None)
    return dict(id=owner["id"], kind=owner["kind"], asset=owner["source"] or None,
                definition=primary, position=lines.get("position"), opacity=lines.get("opacity"))


def dominant(counter, limit, record):
    return [dict(**record(slot),samples=n) for slot,n in
            sorted(counter.items(), key=lambda pair:(-pair[1],pair[0]))[:limit]]


def brightness_patch(s, bit, record, included):
    # Compare areas, not isolated pixels or a lucky specular glint. Ignore
    # tiles containing the subject. Include the sky and display overlays.
    cols, rows = s.header["columns"],s.header["rows"]
    nx,ny = min(16,cols),min(9,rows)
    sums, counts = [0]*(nx*ny),[0]*(nx*ny)
    excluded = set()
    for i, y in enumerate(s.luma):
        k = (i//cols*ny//rows)*nx + (i%cols*nx//cols)
        if not included[i] or s.owners[s.slots[i]]["groups"] & bit:
            excluded.add(k)
        sums[k] += y
        counts[k] += 1
    candidates = [i for i,n in enumerate(counts) if n and i not in excluded]
    if not candidates:
        return None
    best = max(candidates,key=lambda i:sums[i]/counts[i])
    x,y = best%nx,best//nx
    x0,x1 = (x*cols+nx-1)//nx, ((x+1)*cols+nx-1)//nx
    y0,y1 = (y*rows+ny-1)//ny, ((y+1)*rows+ny-1)//ny
    region=Counter(s.slots[r*cols+c] for r in range(y0,y1) for c in range(x0,x1))
    return dict(luma=sums[best]/counts[best], rect=[x0/cols,y0/rows,x1/cols,y1/rows],
                surface=record(region.most_common(1)[0][0]))


def subject(s, index, limits, source, included):
    mask = 1<<index
    h=s.header
    cols,rows=h["columns"],h["rows"]
    slots=s.slots
    own=[bool(owner["groups"]&mask) for owner in s.owners]
    visible=[i for i,slot in enumerate(slots) if included[i] and own[slot]]
    blocked=Counter(slots[i] for i,m in enumerate(s.projected) if included[i] and (m&mask) and not own[slots[i]])
    count=len(visible)
    projected=count+blocked.total()
    top=Counter(slots[i] for i in visible)
    record=lambda slot:locate(s.owners,source,slot)
    colours=[s.colour_scale[i] for i in visible if s.colour_scale[i]>=0]
    normals=[s.normal_scale[i] for i in visible if s.normal_scale[i]>=0]
    shortest=min((i for i in visible if s.colour_scale[i]>=0),key=lambda i:s.colour_scale[i],default=None)
    thinnest=None
    if shortest is not None:
        thinnest=dict(**record(slots[shortest]), at=[shortest%cols,shortest//cols],
                      texels=s.colour_scale[shortest])
    edges=[]
    samples=[]
    rival=None
    if s.luma and visible:
        samples=[s.luma[i] for i in visible]
        for i in visible:
            r,c=divmod(i,cols)
            for neighbour in (i-1 if c else i,i+1 if c+1<cols else i,
                              i-cols if r else i,i+cols if r+1<rows else i):
                if included[neighbour] and not own[slots[neighbour]]:
                    edges.append(abs(s.luma[i]-s.luma[neighbour]))
        rival=brightness_patch(s,mask,record,included)
    paths=Counter(s.owners[slot]["source"] for slot in top if s.owners[slot]["source"])
    repeated=[]
    if paths:
        path,n=paths.most_common(1)[0]
        if n>1:
            repeated=[record(k) for k in top if s.owners[k]["source"]==path][:4]
    # Bounds are the footprint of the sampled cells. Centre uses the exact
    # delivered pixel centres, including the last partial cell.
    centre=bounds=None
    if count:
        x=[i%cols for i in visible]
        y=[i//cols for i in visible]
        def axis(indices, pixels):
            return sum(min(pixels-1, i*h["step"]+h["step"]//2)+0.5 for i in indices) / pixels / count
        centre=[axis(x,h["width"]),axis(y,h["height"])]
        bounds=[min(x)/cols,min(y)/rows,(max(x)+1)/cols,(max(y)+1)/rows]
    measured=dict(samples=count,area_pct=pct(count,included.count(1)),visible_pct=pct(count,projected),
                  textured_pct=pct(len(colours),count),
                  colour_texels=quantile(colours,0.1),normal_texels=quantile(normals,0.1),
                  edge_luma=quantile(edges,0.5), dark_pct=pct(sum(v<=12 for v in samples),len(samples)),
                  bright_pct=pct(sum(v>=245 for v in samples),len(samples)),
                  rival_luma=rival["luma"] if rival else None,copies=max(paths.values(),default=None),
                  centre=centre)
    blockers=dominant(blocked,3,record)
    coverage=dominant(top,3,record)
    issues=[]
    if not count:
        if projected:
            why="occluded"
        elif any(m&mask for m in s.projected):
            why="excluded"
        elif not any(own):
            why="no_drawn_owner"
        elif all(o["coverage"]==0 for o,within in zip(s.owners,own) if within):
            why="transparent"
        else:
            why="no_projected_sample"
        issues.append(dict(check="visibility",reason=why,actual=0,
                           surface=blockers[0] if blockers else record(own.index(True)) if any(own) else None))
    else:
        for key,limit in limits.items():
            value=measured[key if key=="centre" else key[4:]]
            if value is not None:
                if key=="centre":
                    ok=limit[0]<=value[0]<=limit[2] and limit[1]<=value[1]<=limit[3]
                else:
                    ok=value>=limit if key.startswith("min_") else value<=limit
                if ok:
                    continue
            culprit=coverage[0]
            if key=="min_visible_pct" and blockers:
                culprit=blockers[0]
            elif key=="max_rival_luma" and rival:
                culprit=rival["surface"]
            elif key=="max_copies" and repeated:
                culprit=repeated[0]
            elif key in ("min_colour_texels","min_normal_texels") and value is not None:
                values=s.colour_scale if key=="min_colour_texels" else s.normal_scale
                offender=Counter(slots[i] for i in visible if 0<=values[i]<limit)
                if offender:
                    culprit=record(offender.most_common(1)[0][0])
            elif key=="min_textured_pct":
                missing=Counter(slots[i] for i in visible if s.colour_scale[i]<0)
                if missing:
                    culprit=record(missing.most_common(1)[0][0])
            issues.append(dict(check=key,reason="no_measurement" if value is None else "outside_limit",
                               actual=value,limit=limit,surface=culprit))
    return dict(passed=not issues,measured=measured,limits=limits,findings=issues,projected=projected,
                visible_owners=len(top),bounds=bounds,edge_samples=len(edges),
                colour_samples=len(colours),normal_samples=len(normals),
                focus_surfaces=coverage,blockers=blockers,repeated=repeated,
                lowest_density=thinnest,bright_patch=rival,
                depth_m=quantile([s.depths[i] for i in visible],0.5))


def assess(s, brief, view, source):
    names=list(brief["subjects"])
    included=inclusion(s.header,view.get("exclude",[]))
    readings={key:subject(s,names.index(key),limits,source,included) for key,limits in view["checks"].items()}
    camera=source.get(int(s.header["view"]),{})
    return dict(**s.header, passed=all(row["passed"] for row in readings.values()),
                focus=view["focus"],read=view["read"],subjects=readings,
                camera={k:camera[k] for k in ("view","position","target") if k in camera},
                visible_surfaces=len({slot for i,slot in enumerate(s.slots) if included[i]}-{0}),
                sample_count=included.count(1),exclude=view.get("exclude",[]))
