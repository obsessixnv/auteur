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


def advanced(game, players, level):
    # The same two buttons choose the course before the start.
    choose = "right" if level == 2 else "left"
    yield 10, 1, ["+"+choose]
    yield 15, 1, ["-"+choose]
    yield START, 1, [f"+crew={players}", "+go"]
    yield START+3, 1, ["-crew", "-go"]
    if game == "sundae":
        t = 60
        for leg in range(2 if level == 2 else 4):
            for pan in (range(4) if leg%2 == 0 else reversed(range(4))):
                p = 1 + (pan + (leg if level == 3 else 0)) % players
                side = ("left", "right")[pan%2]
                yield t, p, ["+"+side]
                yield t+8, p, ["-"+side]
                t += 94 if pan%2 == 0 else 134
    elif game == "piggy":
        route = ([151,-174,133,-139,156,-132,148,-126] if level == 2 else
                 [-130,116,132,-111,150,-114,-148,135,-110,142,-108,134,115,-127,113,-124])
        t = START+1
        for wind in route:
            side = "left" if wind < 0 else "right"
            for p in range(1,players+1):
                yield t+8+p*2, p, ["+"+side]
                yield t+abs(wind)-5, p, ["-"+side]
            t += abs(wind)
    elif game == "tub":
        for bath,mask in enumerate([15,0,15] if level == 2 else [5,10,3,12,9,6,15,0]):
            for p in range(1,players+1):
                a,b = ("right","left") if mask & 1<<(p-1) else ("left","right")
                t = START+14+p*5 + bath*252
                yield t,p,["+"+a]
                yield t+82,p,["-"+a,"+"+b]
                yield t+142,p,["-"+b]


def recording(game, players, mode="win", missing=None, level=1):
    rows = defaultdict(list)
    events = actions(game, players) if level == 1 else advanced(game, players, level)
    for t,p,names in events:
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
        for level in (2,3):
            (HERE/game/f"level{level}.log").write_text(recording(game,4,level=level))
