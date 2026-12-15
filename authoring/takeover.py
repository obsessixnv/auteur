"""Rehearse a recorded journey alone or with a partner without touching a save."""
from pathlib import Path
import tempfile

from .index import lines
from .project import require


def require_binding(game, player):
    bound = {int(row[2]) if len(row)>2 else 1 for _,row in lines(game.local("play.keys"))}
    require(player in bound, f"No keys bound for player {player}")


def takeover(game, case, player, at, record, size, duration=None, audio=None):
    spec = game.cases[case]
    require(0<=at<spec["ticks"],"Choose a picture before the end of the recording")
    require(duration is None or 1<=duration<=36000, "Use a duration of 1–36000 ticks")
    require(not record.exists() and not record.is_symlink() and record.parent.is_dir(),
            "Choose a new recording in an existing folder")
    if player!="all":
        require_binding(game,player)
    stage = spec.get("stage")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        args = ["--keys",game.local("play.keys"),"--inputs",game.local(spec["inputs"]),
                "--from",str(at),"--takeover",str(player),
                "--record",tmp/"played.log","--size",size,"--render","pbr"]
        if stage:
            args += ["--levels", game.local(stage+".levels")]
        if duration:
            args += ["--for",str(duration)]
        if audio:
            args += ["--audio",audio]
        game.run("play",args,stage)
        data = (tmp/"played.log").read_bytes()
        with record.open("xb") as f:
            f.write(data)
