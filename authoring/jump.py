"""Connect a local movie frame to a verified input boundary, without decoding video."""
import csv
from pathlib import Path
import tempfile

from .footage import checked_row
from .project import digest, inventory, read, require
from .reel import plan
from .trace import fingerprint


def _frame(path, shots, frame):
    with path.open(encoding="utf-8",newline="") as stream:
        rows=csv.reader(stream,delimiter="\t",strict=True)
        require(next(rows,None)==["frame","shot","case","picture","state","png_sha256"],
                "Invalid reel frame map header")
        for number,shot in enumerate(shots,1):
            for picture in range(shot["start"],shot["end"]+1):
                n=shot["offset"]+picture-shot["start"]
                row=checked_row(rows,n,number,shot["case"],picture)
                if n==frame:
                    result=dict(frame=n,shot=number,case=shot["case"],picture=picture,state=row[4])
        require(next(rows,None) is None,"Extra rows in reel frame map")
        return result


def resolve(game, folder, frame):
    root=folder.resolve()
    def file(name):
        path=root/name
        require(path.resolve()==path and path.is_file(),f"Missing or linked reel file {name}")
        return path

    def stamp(path):
        status=path.stat()
        return status.st_dev,status.st_ino,status.st_size,status.st_mtime_ns,status.st_ctime_ns

    receipt=digest(file("report.json"))
    report=read(file("report.json"))
    shots=read(file("shots.json"))
    try:
        size=f"{report['width']}x{report['height']}"
        expected=plan(game,shots,size)
        require(type(frame) is int and 0<=frame<expected["pictures"],
                f"Choose reel frame 0–{expected['pictures']-1}")
        require(all(type(report[k]) is int and report[k]==expected[k] for k in ("width","height","fps","pictures")) and
                isinstance(report["shots"],list) and len(report["shots"])==len(shots),"Reel plan changed")
        for shot,old in zip(expected["shots"],report["shots"]):
            require(old["inputs"]==shot["inputs"],f"Reel recording changed for {shot['case']}")
            if "last_playable" in old:
                require(old["last_playable"]==shot["last_playable"],"Reel takeover range changed")
            require(all(old[k]==shot[k] and type(old[k]) is type(shot[k])
                        for k in ("case","offset","start","end","pictures")),"Reel shot list changed")
        require(report["source"]==fingerprint(inventory(game.root)),
                "Reel source changed. Restore the original project or render a new reel.")
        require(report["engine"]==digest(game.engine),"Reel engine changed. Select the original AUTEUR_ENGINE.")
        media={}
        for name in ("film.mp4","timeline.wav","frames.tsv"):
            proof=report["files"][name]
            path=file(name)
            media[name]=stamp(path)
            require(path.stat().st_size==proof["bytes"] and digest(path)==proof["sha256"],
                    f"Reel {name} changed")
        result=_frame(file("frames.tsv"),expected["shots"],frame)
    except (KeyError,TypeError,csv.Error) as exc:
        raise ValueError(f"Invalid reel report or frame map: {exc}") from exc

    key,at=result["case"],result["picture"]
    spec=game.cases[key]
    stage=spec.get("stage")
    with tempfile.TemporaryDirectory() as work:
        states=Path(work)/"state"
        args=["--inputs",game.local(spec["inputs"]),"--from",str(at),"--ticks","0","--hashes",states]
        if stage:
            args.extend(["--levels",game.local(stage+".levels")])
        game.run("run",args,stage,capture_output=True,text=True,timeout=300)
        require(states.read_text().split()==[str(at),result["state"]],
                f"Replay differs from reel frame {frame} at {key} picture {at}")
    require(report["source"]==fingerprint(inventory(game.root)) and report["engine"]==digest(game.engine)
            and receipt==digest(file("report.json")) and shots==read(file("shots.json"))
            and all(stamp(file(name))==before for name,before in media.items()),
            "Project, engine or reel changed during verification")
    result.update(receipt=receipt,source=report["source"],engine=report["engine"],
                  size=size,takeover_tick=None,trace=f"./game trace --case {key} --at {at}")
    if at==spec["ticks"]:
        result["reason"]="Final picture of the recording. Choose an earlier frame to take over."
    elif not (game.root/"play.keys").is_file():
        result["reason"]="Missing play.keys for takeover"
    else:
        result["takeover_tick"]=at
    return result
