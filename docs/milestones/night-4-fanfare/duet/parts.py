"""A visible rim, clapper, cap or highlight must be able to ring a bell alone."""
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from pathlib import Path
import shutil
import tempfile

from measure import Flight, build, Side, PARTS, ROOT, TARGETS, WIN


def inspect(flight, part, folder):
    i = next(i for i,base in enumerate(TARGETS) if base<=part<base+5)
    n = TARGETS[i]
    other = {f"{p}.position":p for p in range(n,n+5)}
    f = copy(flight)
    f.game = folder / str(part)
    shutil.copytree(flight.game, f.game)
    world = f.game / "game.world"
    rows = []
    for row in world.read_text().splitlines():
        p = other.get(row.partition(" ")[0])
        if p is not None:
            key,x,_,z = row.split()
            # Put just this part at basket height. Keep the others
            # out of reach, with the same horizontal gate and width.
            y = (-3.27 if i<2 else -2.26) if p==part else -7
            row = f"{key} {x} {y} {z}"
        rows.append(row)
    world.write_text("\n".join(rows)+"\n")
    side=Side(f.game)
    centre=round(60+side.xy(n)[0]/side.value("speed"))
    poses=f.observe(f.win,range(centre-25,centre+26),(40,*range(n,n+5)))
    hits=[(t,parts) for t,row in poses.items() if (parts:=side.ring(row,i,t))]
    assert len(hits)==1 and hits[0][1].keys()=={part}, (part,hits)
    t=hits[0][0]
    assert poses[t]["points"]-poses[t-1]["points"]==50
    assert poses[t]["bells"]==i+1==poses[t+1]["bells"]
    return part,t,hits[0][1][part]


def check():
    f=Flight(build(),WIN)
    with tempfile.TemporaryDirectory(dir=ROOT/"target") as folder:
        with ThreadPoolExecutor(max_workers=3) as pool:
            outcomes=pool.map(lambda p:inspect(f,p,Path(folder)),PARTS)
            for p,t,overlap in outcomes:
                print(f"part {p}, tick {t}, overlap {overlap:.5f} m, 50 points")
    print("All 15 parts rang alone in separate test worlds.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check()
