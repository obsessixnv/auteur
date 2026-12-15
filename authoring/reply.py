"""Answer a pinned question with a clip of an observed change in the original game."""
from .project import read, require, version
from .reel import reel
from .review import reel_note


def reply(game, file, out, *, trailer, reuse, history, at=None, radius=240, against=None):
    require(type(radius) is int and 1<=radius<=600,"Choose a radius of 1–600 pictures")
    require(not out.exists() and not out.is_symlink(),"Choose a new folder for the reply")
    require(not any(out.resolve().is_relative_to(root.resolve()) for root in (game.root,trailer,reuse)),
            "Choose a folder outside the game and both reels")
    require(file.is_file() and file.stat().st_size<=65536,"Choose a local reel note up to 64 KiB")
    data=read(file)
    require(isinstance(data,dict) and data.get("kind")=="reel","Expected a reel note")
    if against is not None:
        game,_=version(game.root,against,engine=game.engine)
    states=[]
    note=reel_note(game,data,trailer,history=history,collect=states)
    entries=note["context"]["history"]["entries"]
    # A value can survive a stage transition. The new stage's initial
    # observation then has no change to show. Skip initial state as well.
    match=next((e for e in reversed(entries) if e["picture"]>0 and e["before"]!=e["after"]
                and (at is None or e["picture"]==at)),None)
    require(match is not None,"Choose a changed picture among the retained history entries after picture zero")
    t=match["picture"]
    shot=dict(case=note["case"],start=max(0,t-radius),end=min(note["picture"],t+radius))
    answer=dict(question=note["text"],original_frame=note["frame"],original_picture=note["picture"],
                original_receipt=note["receipt"],key=history,before=match["before"],after=match["after"],
                picture=t,frame=t-shot["start"],in_original_reel=match["in_original_reel"])
    return reel(game,[shot],out,note["size"],reuse=reuse,answer=(note,answer,states))
