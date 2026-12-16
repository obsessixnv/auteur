"""Verify both exports against full replays before publishing a synchronized local player."""
import csv
import json
from pathlib import Path
import subprocess

from .project import digest, require
from .reel import FPS, reel, verify_movie


def verify(folder, report, side, clip, frames):
    case = report[side]["case"]
    require(clip["source"]==report["source"] and clip["engine"]==report["engine"] and
            clip["pictures"]==len(frames) and clip["shots"][0]["inputs"]==report[side]["inputs"],
            f"Recording changed while rendering {case}")
    with (folder/"frames.tsv").open(encoding="utf-8",newline="") as stream:
        reader = csv.DictReader(stream,delimiter="\t")
        for i, frame in enumerate(frames):
            row = next(reader,None)
            picture = frame["picture"]
            require(row and row["case"]==case and int(row["frame"])==i and int(row["picture"])==picture and
                    row["state"]==frame[side]["state"], f"Wrong frame for {case} at picture {picture}")
        require(next(reader,None) is None, f"Extra frame for {case}")


def combine(folder, count):
    movie = folder/"pair.mp4"
    inputs = []
    for side in ("left","right"):
        inputs.extend(["-threads","2","-i",folder/side/"film.mp4"])
    # Keep one clock even at quarter speed. Remux the same video with the
    # second soundtrack so local browsers need neither a server nor Web Audio.
    subprocess.run(["ffmpeg","-v","error","-nostdin",*inputs,
                    "-filter_complex","[0:v][1:v]hstack=inputs=2:shortest=1[pair]","-map","[pair]",
                    "-map","0:a","-c:a","copy","-c:v","libx264","-threads","4","-preset","fast","-crf","16",
                    "-g","30","-pix_fmt","yuv420p","-movflags","+faststart",movie],
                   check=True,timeout=300)
    other = folder/"pair-b.mp4"
    subprocess.run(["ffmpeg","-v","error","-nostdin","-i",movie,"-i",folder/"right/film.mp4",
                    "-map","0:v","-map","1:a","-c","copy","-movflags","+faststart",other],
                   check=True,timeout=90)
    expected = dict(width=1920,height=540,pictures=count,seconds=count/FPS)
    for path in (movie,other):
        verify_movie(path,expected)
    return {path.name:digest(path) for path in (movie,other)}


def page(folder, report, frames):
    template = Path(__file__).with_name("replay_diff.html").read_text(encoding="utf-8")
    data = json.dumps(dict(report=report, frames=frames), separators=(",",":"), allow_nan=False)
    (folder/"index.html").write_text(template.replace("__REPLAY__",data.replace("<",r"\u003c")),encoding="utf-8")


def export(game, report, frames, folder):
    for side in ("left","right"):
        shot = dict(case=report[side]["case"],start=report["start"],end=report["end"])
        path = folder/side
        clip = reel(game,[shot],path,controls=(game.root/"play.keys").is_file())
        verify(path,report,side,clip,frames)
        report[side]["reel_sha256"] = digest(path/"report.json")
    report.update(page="index.html", fps=FPS, pictures=len(frames),
                  videos=combine(folder,len(frames)))
    page(folder,report,frames)
