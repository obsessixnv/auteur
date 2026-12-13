"""Check the first result in two real windows, or compare the recorded films."""
import argparse
from pathlib import Path
import tempfile

from controls import Flight, build, cases, WIN
from course import HERE, ROOT
from seats import check_routes
import movies

CHECKS = [
    ("win", WIN, "won", "650", "942af62e9854c10e"),
    ("lose", 599, "lost", "250", "ef35f6223bed60de"),
    ("copy", 1013, "lost", "400", "d21630de3c4cf965"),
    ("cap", WIN, "won", "650", "2ca377a6c266b4ce"),
    ("miss", 463, "lost", "100", "2a0719a559ae2bb8"),
    ("short", 465, "lost", "100", "25440f67a8b940de"),
]

SOUNDS = {
    "win":[("433","bell"),("898","bell"),("981","bell"),("1359","finish")],
    "lose":[("433","bell"),("598","snag")],
    "copy":[("433","bell"),("898","bell"),("1012","snag")],
    "cap":[("437","bell"),("898","bell"),("981","bell"),("1359","finish")],
    "miss":[("462","snag")],
    "short":[("464","snag")],
}


def films(f, routes, write):
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as tmp:
        folder=Path(tmp)
        takes={name:movies.check(name,f.game,routes[name],n,state,folder,write,
                                 directory=HERE,expected=SOUNDS)
               for name,n,_,_,state in CHECKS}
        movies.sheet(takes,folder,write,directory=HERE,
                     frames=(("cap",438),("miss",463),("win",982),("copy",1013)))


if __name__=="__main__":
    if not __debug__ or Path.cwd()!=ROOT:
        raise RuntimeError("Run from project root, assertions enabled")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["windows","films","write"])
    args=parser.parse_args()
    f=Flight(build(),WIN)
    routes=cases(f)
    if args.mode=="windows":
        check_routes(f,routes,CHECKS)
    else:
        films(f,routes,args.mode=="write")
