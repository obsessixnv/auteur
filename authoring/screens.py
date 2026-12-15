"""Look at a small selection of native pictures without encoding a movie."""
from base64 import b64encode
from contextlib import nullcontext
from pathlib import Path
import re
import shutil
import tempfile

from . import margins, observations
from .project import destination, digest, require, write_json
from .trace import captures, media_replay, recorded


def selection(pictures):
    parts = pictures.split(",")
    require(1<=len(parts)<=6 and all(re.fullmatch(r"[0-9]{1,5}",p) for p in parts),
            "Choose 1–6 comma-separated picture numbers, e.g. 0,326,645")
    times = list(map(int,parts))
    require(times==sorted(set(times)),"Choose distinct pictures in increasing order")
    return times


def screens(project,case,pictures,baseline=None,out=None,edge=None):
    times = selection(pictures)
    thresholds = margins.thresholds(edge) if edge is not None else None
    if out is not None:
        require(not out.resolve().is_relative_to(project.root),"Export outside this game")
    export = destination(out) if out is not None else nullcontext()
    with export as folder, tempfile.TemporaryDirectory() as work, recorded(project,case,baseline) as (game,stream,info):
        tmp = Path(work)
        rendered = tmp/"pictures"
        options = ["--pictures",",".join(map(str,times)),"--render","pbr",
                   "--size","960x540","--out",rendered]
        images,rows = [],[]
        replay = media_replay(game,case,stream,info["stamp"],tmp,0,times[-1],options)
        for details in captures(replay,game,game.cases[case],times,times):
            t = details["picture"]
            path = rendered/f"tick_{t:06}.png"
            png = path.read_bytes()
            require(png[:8]==b"\x89PNG\r\n\x1a\n" and len(png)<=4*1024*1024 and
                    int.from_bytes(png[16:20],"big")==960 and int.from_bytes(png[20:24],"big")==540,
                    f"Missing or invalid picture {t}")
            if thresholds:
                details["margins"] = margins.margins(png,edge)
            del details["match"]
            rows.append(dict(details,file=path.name,sha256=digest(path)))
            if folder:
                shutil.copyfile(path,folder/path.name)
            else:
                images.append(dict(type="image",mimeType="image/png",data=b64encode(png).decode("ascii")))
        require(len(rows)==len(times),"Incomplete picture selection")
        report = dict(case=case,baseline=baseline,stamp=info["stamp"],verified_states=times[-1]+1,
                      width=960,height=540,pictures=rows)
        if thresholds:
            report["margin_thresholds"] = thresholds
        report.update(observations.context(game,game.cases[case],info["stamp"],rows))
        if folder:
            write_json(folder/"report.json",report)
        else:
            report["images"] = images
        return report
