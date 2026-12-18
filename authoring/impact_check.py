"""Sample authored capsule distances when a campaign value changes."""
from collections import Counter, deque
import math
import re

from .playtime import replay_values
from .project import require
from .sightline import cross, dot, sub

NAME = r"[a-z_][a-z0-9_]{0,62}"
ZERO = "0,0,0,0,0,0,0"


def body_id(text):
    require(isinstance(text, str) and re.fullmatch(r"0|[1-9][0-9]{0,19}", text)
            and int(text) < 2**64, "Use a decimal body ID")
    return text


def number(word):
    require(re.fullmatch(r"[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", word),
            "Use finite decimal coordinates")
    value = float(word)
    require(abs(value) <= 10000, "Local coordinates and radii must be within 10,000 metres")
    return value


def capsule(text):
    numbers = text.split(",")
    require(len(numbers) == 7, "Give the two endpoints and radius in metres as x,y,z,x,y,z,r")
    values = tuple(map(number, numbers))
    require(values[6] >= 0, "A capsule radius cannot be negative")
    return values[:3], values[3:6], values[6]


def selection(body, parts, target, shape, rise, fall, at, watch, radius, limit):
    body = body_id(body)
    require(type(radius) is int and 0 <= radius <= 60, "Use 0–60 pictures either side of an impact")
    require(type(limit) is int and 1 <= limit <= 16, "Show 1–16 examples")
    require(sum(v is not None for v in (rise,fall,at)) == 1, "Use one of --rise, --fall or --at")
    if at is not None:
        require(type(at) is int and at >= 0, "Give a nonnegative picture number")
    else:
        require(re.fullmatch(NAME,rise if rise is not None else fall), "Watch a named value")
    require(1 <= len(parts) <= 12, "Choose 1–12 named capsules")
    tools = {}
    for part in parts:
        name, sep, spec = part.partition("=")
        require(sep and re.fullmatch(NAME,name) and name not in tools, "Give distinct parts as name=x,y,z,x,y,z,r")
        tools[name] = capsule(spec)
    fields = watch.split(",") if watch is not None else []
    require(len(fields) == len(set(fields)) and all(re.fullmatch(NAME,k) for k in fields),
            "Use distinct comma-separated names in --watch")
    if at is None:
        fields.append(rise or fall)
    bodies = [body]
    if target.startswith("body:"):
        origin = body_id(target[5:])
        require(origin != body, "Choose different bodies for tool and target")
        bodies.append(origin)
    else:
        axes = target.split(",")
        require(len(axes) == 3, "Use a target body:ID or three world values such as x,0,z")
        origin = tuple(axis if re.fullmatch(NAME,axis) else number(axis) for axis in axes)
        fields.extend(v for v in origin if isinstance(v,str))
    fields = list(dict.fromkeys(fields))
    require(len(fields)+len(bodies) <= 24, "Select at most 24 values and bodies in total")
    return fields, bodies, tools, origin, capsule(shape)


def add(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def scale(a,f):
    return tuple(v*f for v in a)


def transform(q,v):
    # The pose is the rotation from the authored body into world space.
    c = cross(q[:3],v)
    return add(v,scale(add(cross(q[:3],c),scale(c,q[3])),2))


def place(pose, shape):
    a,b,r = shape
    return add(pose[:3],transform(pose[3:],a)), add(pose[:3],transform(pose[3:],b)), r


def segment_distance(a,b,c,d):
    """Minimum over the four edges and the interior of the parameter square."""
    u,v,w = sub(b,a), sub(d,c), sub(a,c)
    uu,vv,uv = dot(u,u),dot(v,v),dot(u,v)
    uw,vw = dot(u,w),dot(v,w)
    def clamp(s):
        return min(1.,max(0.,s))
    def distance(s,t):
        return math.dist(add(a,scale(u,s)),add(c,scale(v,t)))
    candidates = [distance(s,clamp((vw+s*uv)/vv) if vv else 0.) for s in (0.,1.)]
    candidates += [distance(clamp((t*uv-uw)/uu) if uu else 0.,t) for t in (0.,1.)]
    # The cross product avoids subtracting two nearly equal squared lengths.
    normal = cross(u,v)
    det = dot(normal,normal)
    if det:
        s = dot(cross(v,w),normal)/det
        t = dot(cross(u,w),normal)/det
        if 0. < s < 1. and 0. < t < 1.:
            candidates.append(distance(s,t))
    return min(candidates)


def distances(poses, values, body, tools, origin, shape):
    if body not in poses:
        return None
    if isinstance(origin,str):
        other = poses.get(origin)
        if other is None:
            return None
    else:
        if any(isinstance(v,str) and v not in values for v in origin):
            return None
        other = tuple(values[v] if isinstance(v,str) else v for v in origin)+(0.,0.,0.,1.)
    c,d,r = place(other,shape)
    gaps = {}
    for name in tools:
        a,b,tool_r = place(poses[body],tools[name])
        gaps[name] = segment_distance(a,b,c,d)-(tool_r+r)
    return gaps


def decode(raw, bodies):
    words = raw.split()
    require(len(words)%8 == 0, "Incomplete body sample")
    result = {}
    for i in range(0,len(words),8):
        name = words[i]
        pose = tuple(map(float,words[i+1:i+8]))
        require(name in bodies and name not in result and all(map(math.isfinite,pose)),
                "Invalid body sample")
        result[name] = pose
    return result


def summarize(rows, first, *, radius, limit, bodies, tools, origin, shape, rise, fall, at):
    past = deque(maxlen=radius)
    pending = []
    previous = None
    samples = []
    count = missing = touching = field_samples = 0
    totals = Counter()
    trigger = rise or fall
    last = -1

    def observe(sample,t,gaps):
        if gaps is None:
            return
        offset = t-sample["picture"]
        for key,gap in gaps.items():
            n = sample["parts"][key]
            n["measured"] += 1
            if gap <= 0 and n["first_touch"] is None:
                n["first_touch"] = t
            if n["minimum_m"] is None or gap < n["minimum_m"]:
                n.update(minimum_m=gap, nearest=t, offset=offset)

    for t,level,local,values,raw,digest in rows:
        last = t
        require(all(math.isfinite(x) for x in values.values()), "Nonfinite campaign value")
        positions = decode(raw,bodies)
        if local == 0:
            previous = None
            pending.clear()
            past.clear()
        if t < first:
            continue
        current = values.get(trigger)
        field_samples += int(current is not None)
        event = t == at if at is not None else (
            current is not None and previous is not None and
            (current > previous if rise else current < previous))
        if event or pending:
            gaps = distances(positions,values,bodies[0],tools,origin,shape)
            for sample in pending:
                observe(sample,t,gaps)
            pending = [s for s in pending if t < s["picture"]+radius]
            if event:
                count += 1
                hits = [] if gaps is None else [k for k,g in gaps.items() if g <= 0]
                totals.update(hits)
                missing += int(gaps is None)
                touching += int(bool(hits))
                if len(samples) < limit:
                    sample = dict(picture=t,level=level,local=local,hash=digest,values=values,
                                  previous=previous,touching=hits if gaps is not None else None,
                                  parts={k:dict(at_m=None if gaps is None else gaps[k],measured=0,
                                                first_touch=None,minimum_m=None,nearest=None,offset=None)
                                         for k in tools})
                    for tick,past_poses,past_values in past:
                        observe(sample,tick,distances(past_poses,past_values,bodies[0],tools,origin,shape))
                    observe(sample,t,gaps)
                    samples.append(sample)
                    if radius:
                        pending.append(sample)
        if len(samples) < limit and radius:
            past.append((t,positions,values))
        previous = current
    require(at is None or first <= at <= last, "Picture is outside the observation range")
    require(at is not None or field_samples, "Trigger value absent from the observed campaign")
    return dict(start=first,events=count,measured=count-missing,unavailable=missing,
                touching=touching,separated=count-missing-touching,
                per_part={k:totals[k] for k in tools},examples=samples,omitted=count-len(samples))


def impact_check(game, *, body, parts, target, shape=ZERO, rise=None, fall=None, at=None,
                 watch=None, radius=6, limit=6, case=None, recording=None, hashes=None,
                 playtest=None, start=None):
    fields, bodies, tools, origin, probe = selection(body,parts,target,shape,rise,fall,at,watch,radius,limit)
    def analyze(rows, first):
        return summarize(rows,first,radius=radius,limit=limit,bodies=bodies,tools=tools,
                         origin=origin,shape=probe,rise=rise,fall=fall,at=at)
    data = replay_values(game,fields,analyze,case=case,recording=recording,hashes=hashes,
                         playtest=playtest,start=start,bodies=bodies)
    data.update(query=dict(body=body,parts=tools,target=origin,shape=probe,rise=rise,fall=fall,
                           at=at,radius=radius,watch=fields),
                measurement="Signed capsule gaps in metres at recorded poses. Zero or less means contact.")
    return data
