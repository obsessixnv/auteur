"""Rehearse a recorded journey alone or with a partner without touching a save."""
from pathlib import Path
import tempfile

from .index import lines
from .project import require


def require_binding(game, player):
    bound = {int(row[2]) if len(row)>2 else 1 for _,row in lines(game.local("play.keys"))}
    require(player in bound, f"No keys bound for player {player}")


def record_args(record, hashes):
    if record is None:
        require(hashes is None,"Use --hashes with --record")
        return []
    args = []
    for option,path in [("--record",record),("--hashes",hashes)]:
        if path is not None:
            require(not path.exists() and not path.is_symlink() and path.parent.is_dir(),
                    f"Choose a new {option} file in an existing folder")
            args += [option,path.absolute()]
    require(hashes is None or hashes.resolve()!=record.resolve(),"Use separate recording and hash files")
    return args


def takeover(game, case, player, at, record, size, duration=None, audio=None, *, hashes=None, stdout=None, wait_for=None, live_ticks=None):
    spec = game.cases[case]
    require(0<=at<spec["ticks"],"Choose a picture before the end of the recording")
    require(duration is None or 1<=duration<=36000, "Use a duration of 1–36000 ticks")
    if live_ticks is not None:
        remaining = spec["ticks"]-at
        if duration is None:
            duration = remaining
        require(type(live_ticks) is int and 1<=live_ticks<=duration<=remaining,
                f"Choose 1 <= --live-ticks <= --for <= {remaining} remaining ticks")
    outputs = record_args(record,hashes)
    if player!="all":
        require_binding(game,player)
    stage = spec.get("stage")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        args = ["--keys",game.local("play.keys"),"--inputs",game.local(spec["inputs"]),
                "--from",str(at),"--takeover",str(player),
                "--size",size,"--render","pbr"]
        # Engines supporting --hashes create both files exclusively. Older
        # --record implementations can overwrite files, so stage that form.
        args += outputs if hashes is not None else ["--record",tmp/"played.log"]
        if live_ticks is not None:
            args += ["--live-ticks",str(live_ticks)]
        if wait_for is not None:
            args += ["--wait-for",wait_for]
        if stage:
            args += ["--levels", game.local(stage+".levels")]
        if duration:
            args += ["--for",str(duration)]
        if audio:
            args += ["--audio",audio]
        game.run("play",args,stage,stdout=stdout)
        if hashes is None:
            data = (tmp/"played.log").read_bytes()
            with record.open("xb") as f:
                f.write(data)
