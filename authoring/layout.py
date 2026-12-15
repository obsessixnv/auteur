"""Look up authored button captions and control bounds on a verified replay."""
from itertools import chain, combinations
import json
from pathlib import Path
import tempfile

from . import evidence, observations
from .player import WIDTH, HEIGHT
from .project import Project, destination, require, version, write_json
from .requests import requests
from .screens import screens
from .sightline import project as project_point
from .trace import media_replay, position, recorded


def controls(row):
    clipped = {}
    for warning in row["clipped"].split():
        key,n,capacity = warning.split(":")
        clipped[key] = dict(length=int(n),capacity=int(capacity))
    boxes = {}
    for item in row["layout"].split():
        key,player,x,y,w,h,hover,active,caption = item.split(":")
        field = caption=="field"
        text = None if field else "" if caption=="-" else "".join(chr(int(c,16)) for c in caption.split(","))
        boxes[key] = dict(control=key,kind="field" if field else "button",player=int(player),
                          bounds=list(map(int,(x,y,w,h))),caption=text,hovered=hover=="1",active=active=="1",
                          clipped=clipped.get(key),overlaps=[])
    require(list(boxes)==row["controls"].split(),"Control inventory changed in layout trace")
    require(len(boxes)<=128,"Layout supports up to 128 simultaneous controls")
    for a,b in combinations(boxes.values(),2):
        x,y,w,h = a["bounds"]
        u,v,m,n = b["bounds"]
        if x<u+m and u<x+w and y<v+n and v<y+h:
            a["overlaps"].append(b["control"])
            b["overlaps"].append(a["control"])
    return boxes


def track(game, case, tmp, body, start, end):
    """Project one stable ID. A spatial trace starts with all static positions."""
    candidate = Project(tmp/"game",engine=game.engine)
    spec = candidate.cases[case]
    path = tmp/"spatial"
    args = ["--inputs",candidate.local(spec["inputs"]),"--from",str(start),"--ticks",str(end-start),
            "--details","spatial","--hashes",tmp/"poses","--trace",path]
    stage = spec.get("stage")
    if stage:
        args += ["--levels",candidate.local(stage+".levels")]
    candidate.run("run",args,stage,capture_output=True,text=True,timeout=300)
    result = {}
    level = None
    static = None
    with path.open() as file:
        for row in evidence.frames(file,{},start):
            level = level or row["level"]
            require(row["level"]==level,"Select pictures in one level to follow a body ID")
            if not row["local"]:
                static = None
            static = position(row["static_updates"],body) or static
            target = static or position(row["bodies"],body)
            require(target is not None,f"Body {body} missing at picture {row['tick']}")
            _,*view = row["view"].split()
            camera = dict(position=list(map(float,view[:3])),target=" ".join(view[3:6]),fov=float(view[6]))
            uv = project_point(camera,target["position"])
            xy = [uv[0]*640,uv[1]*360] if uv and all(0<=v<1 for v in uv) else None
            result[row["tick"]] = (row["hash"],row["level"],row["local"],row["view"],xy)
    require(len(result)==end-start+1,"Incomplete body trace")
    return result


def layout(project,case,at=None,start=None,end=None,x=None,y=None,body=None,query=None,issue=None,limit=24,baseline=None):
    require(1<=limit<=100,"Choose 1–100 control intervals")
    require(issue in (None,"overlap","clipped"),"Use overlap or clipped for issue")
    require(query is None or 1<=len(query.strip())<=128,"Use a short control ID or button caption")
    require((x is None)==(y is None),"Provide both screen coordinates")
    require(body is None or body>0 and x is None,"Choose a positive body ID or a fixed screen point")
    point = None
    if x is not None:
        require(0<=x<WIDTH and 0<=y<HEIGHT,"Pick a point on a 960×540 picture")
        point = [x*640//WIDTH,y*360//HEIGHT]
    if at is not None:
        require(start is None and end is None,"Pick one picture or an inclusive interval")
        start = end = at
    with recorded(project,case,baseline) as (game,stream,info), tempfile.TemporaryDirectory() as work:
        start = 0 if start is None else start
        end = game.cases[case]["ticks"] if end is None else end
        require(0<=start<=end<=game.cases[case]["ticks"],"Choose pictures within the case")
        tmp = Path(work)
        path = tmp/"layout.tsv"
        replay = media_replay(game,case,stream,info["stamp"],tmp,0,end,
                              ["--trace",path,"--details","layout"])
        # The first reference row is yielded after the native trace is complete.
        first = next(replay)
        path_points = track(game,case,tmp,body,start,end) if body is not None else None
        on_screen = 0
        previous = {}
        intervals = []
        matches = pictures = 0
        with path.open() as file:
            for reference,row in zip(chain([first],replay),evidence.frames(file,{}),strict=True):
                tick = row["tick"]
                require("layout" in row and all(reference[k]==row[k] for k in
                        ("hash","tick","level","local","controls","clipped")),
                        f"Layout differs from recorded interface at picture {tick}")
                if tick<start:
                    continue
                xy = point
                if path_points is not None:
                    *stamp,xy = path_points[tick]
                    require(stamp==[reference[k] for k in ("hash","level","local","view")],
                            f"Body trace differs at picture {tick}")
                    if xy is None:
                        previous = {}
                        continue
                    on_screen += 1
                current = {}
                for key,box in controls(row).items():
                    if query and not any(query.casefold() in s.casefold() for s in (key,box["caption"] or "")):
                        continue
                    if xy is not None:
                        a,b,w,h = box["bounds"]
                        if not (a<=xy[0]<a+w and b<=xy[1]<b+h):
                            continue
                    if (issue=="overlap" and not box["overlaps"]) or (issue=="clipped" and not box["clipped"]):
                        continue
                    state = (row["level"],box)
                    prior = previous.get(key)
                    if prior and prior[0]==state and prior[1]+1==row["local"]:
                        span = prior[2]
                        span["last"] = tick
                    else:
                        matches += 1
                        span = dict(first=tick,last=tick,level=row["level"],**box)
                        if path_points is not None:
                            span["first_center"] = xy
                        if matches<=limit:
                            intervals.append(span)
                    current[key] = (state,row["local"],span)
                pictures += bool(current)
                previous = current
        context = observations.context(game,game.cases[case],info["stamp"],[],stream,spans=intervals)
        if at is not None:
            context["hash"] = row["hash"]
        if path_points is not None:
            context["projection"] = dict(body=body,on_screen=on_screen,outside=end-start+1-on_screen,
                                         method="16:9 body center against logical rectangles")
        return dict(case=case,baseline=baseline,stamp=info["stamp"],start=start,end=end,verified_states=end+1,
                    **context,point=point,canvas=[640,360],matched_pictures=pictures,matches=matches,
                    truncated=matches>limit,intervals=intervals,
                    scope="Rule controls only. Bounds are logical left, top, width, height. "
                          "Button captions precede clipping. Fields omit their text. "
                          "Overlaps are geometric and may be intentional.")


def attach_issuers(project, report):
    case,at,baseline = report["case"],report["start"],report["baseline"]
    stamp = report["stamp"]
    issuers = {}
    if at and report["intervals"]:
        commands = requests(project,case,at,query="control",limit=160,baseline=baseline)
        require(commands["stamp"]==stamp,"Source changed before rule inspection")
        require(not commands["truncated"],"Too many control requests for one picture")
        if commands["stage"]==commands["destination"] and not commands["event"].startswith("exit "):
            for group in commands["groups"]:
                for item in group["commands"]:
                    key = item["command"].split()[1]
                    issuers.setdefault(key,[]).append(dict(rule=group["rule"],definitions=group["definitions"]))
    for span in report["intervals"]:
        span["issuers"] = issuers.get(span["control"],[])


def inspect_layout(project, case, out, *, at=None, baseline=None, **options):
    """Export a native picture, control hit areas and source locations together."""
    require(at is not None, "Select a single picture with --at for the layout page")
    require(not out.resolve().is_relative_to(project.root),"Export outside this game")
    with destination(out) as folder:
        report = layout(project,case,at=at,baseline=baseline,**options)
        require(not report["truncated"], "Narrow the selection or increase --limit for the layout page")
        attach_issuers(project,report)
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            rendered = Path(temp)/"frame"
            movie = screens(project,case,str(at),baseline=baseline,out=rendered)
            picture, = movie["pictures"]
            require(movie["stamp"]==report["stamp"] and picture["hash"]==report["hash"],
                    "Source or state changed before rendering")
            require(all(span["control"] in picture["controls"] for span in report["intervals"]),
                    "Layout differs from rendered controls")
            (rendered/picture["file"]).rename(folder/"picture.png")
        report.update(image_sha256=picture["sha256"],page="index.html")
        if "observation" in picture:
            report["observation"] = picture["observation"]
        write_json(folder/"report.json",report)
        game = version(project.root,baseline)[0] if baseline else project
        payload = dict(title=game.data.get("title",case),picture=at,image="picture.png",report=report)
        page = Path(__file__).with_suffix(".html").read_text()
        data = json.dumps(payload,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
        (folder/"index.html").write_text(page.replace("__DATA__",data),encoding="utf-8")
    return report


def read_note(game, data):
    """Reconstruct a selected control without executing any text from the page."""
    case,baseline,picture = data["case"],data["baseline"],data["picture"]
    item,note,point,body = data["control"],data["note"],data["pixel"],data.get("body")
    require(data["format"]==1 and type(picture) is int and isinstance(case,str)
            and (baseline is None or isinstance(baseline,str) and baseline)
            and (body is None or type(body) is int) and data["canvas"]==[640,360]
            and isinstance(note,str) and 0<len(note.strip())<=4000,
            "Expected a layout note with a case, picture and comment")
    require(item is None or isinstance(item,dict) and isinstance(item.get("control"),str),
            "Expected a selected control")
    require(point is None or item is not None and isinstance(point,list) and len(point)==2
            and all(type(v) is int for v in point) and 0<=point[0]<WIDTH and 0<=point[1]<HEIGHT,
            "Expected a point inside the picture")
    report = layout(game,case,at=picture,baseline=baseline,body=body,
                    query=item["control"] if item else None,limit=100)
    require(report["stamp"]==data["stamp"] and report["hash"]==data["hash"],
            "Layout note does not match the project, engine or recording")
    selected = None
    if item is not None:
        attach_issuers(game,report)
        selected = next((span for span in report["intervals"] if span["control"]==item["control"]),None)
        require(selected==item,"Selected control no longer matches the recording")
        if point:
            x,y,w,h = selected["bounds"]
            require(x<=point[0]*640//WIDTH<x+w and y<=point[1]*360//HEIGHT<y+h,
                    "Note points outside the selected control")
    return dict(case=case,baseline=baseline,states_verified=True,image_verified=False,
                notes=[dict(picture=picture,hash=report["hash"],text=note,control=selected,pixel=point)])
