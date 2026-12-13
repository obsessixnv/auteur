"""Make ordinary input logs. No engine internals or cheats."""
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).parent
GAMES = {"sundae":520, "piggy":780, "tub":650}
START = 30

def actions(game, players):
    yield START, 1, [f"+crew={players}", "+go"]
    yield START+3, 1, ["-crew", "-go"]
    if game == "sundae":
        for i, t in enumerate([60, 152, 286, 378]):
            p = 1 + i % players
            side = ("left", "right")[i%2]
            yield t, p, ["+"+side]
            yield t+8, p, ["-"+side]
    elif game == "piggy":
        for i in range(4):
            t = START+1+i*180
            side = ("left", "right")[i%2]
            for p in range(1,players+1):
                yield t+8+p*2, p, ["+"+side]
                yield t+175, p, ["-"+side]
    elif game == "tub":
        for p in range(1,players+1):
            t = START+14+p*5
            yield t,p,["+left"]
            yield t+82,p,["-left","+right"]
            yield t+142,p,["-right"]


def recording(game, players, mode="win", missing=None):
    rows = defaultdict(list)
    for t,p,names in actions(game, players):
        if t > START+3 and (p == missing or mode=="idle"):
            continue
        if mode=="shared" and p>1:
            names = [name[:1]+f"p{p}_"+name[1:] for name in names]
            p=1
        rows[t,p].extend(names)
    return "".join(f"{t} {p} {' '.join(names)}\n" for (t,p),names in sorted(rows.items()))


if __name__=="__main__":
    for game in GAMES:
        for players in (2,3,4):
            (HERE/game/f"team{players}.log").write_text(recording(game,players))
        for mode in ("shared","idle"):
            (HERE/game/f"{mode}.log").write_text(recording(game,4,mode))
