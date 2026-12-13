"""Replay both players' actual held keys in separate loopback windows."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from routes import Flight, build, CHECKS
from build import ROOT
from duo import play

def check():
    f=Flight(build())
    check_routes(f, f.routes(), CHECKS)


def check_routes(f, inputs, checks):
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as tmp:
        folder=Path(tmp)
        if sys.platform=="linux":
            config=folder/"alsa.conf"
            config.write_text("pcm.!default { type null }\n")
            os.environ["ALSA_CONFIG_PATH"]=str(config)
        for label,n,answer,score,digest in checks:
            room=folder/label
            game=room/"game"
            shutil.copytree(f.game,game)
            data=inputs[label]
            result=f.observe(data,[n-1,n,n+1])
            assert result[n-1]["outcome"]=="playing" and result[n+1]["outcome"]==answer
            assert (result[n]["outcome"],result[n]["score"],result[n]["hash"])==(answer,score,digest)
            source=game/(label+".log")
            if not source.exists():
                source.write_text(data)
            assert source.read_text()==data
            # The existing two-window runner reads its expectations
            # from a file in a temporary room. No author file changes.
            expected = dict(input=source.name, ticks=n, state=digest, score=score)
            (room/"score.json").write_text(json.dumps({"observed":{answer:expected}}))
            play(folder,room,answer)


if __name__=="__main__":
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run from project root, assertions enabled")
    check()
