"""Check the B4 evidence with fresh CLI processes, without the bot harness.

Run at the repo root. By default replay three trials (one of each team
size) per level and policy. Pass --all for all 1,800 replays. With
--collect DIR, read the experiment output there and save a new CSV
in DIR after checking it. The checked-in evidence is never overwritten.
"""
import argparse
import csv
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import subprocess as sp
import tempfile

PROGRESS = {"sundae": ("tosses", (4,8,16)), "piggy": ("wave", (4,8,16)),
            "tub": ("washed", (4,12,32))}
EVIDENCE = Path("docs/milestones/night-4-players.csv")


def row_key(r):
    return r["game"], int(r["level"]), r["player"]


def read_evidence(folder):
    source = folder/"results.csv" if folder else EVIDENCE
    with source.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for r in rows:
        if folder:
            game, level, player = row_key(r)
            folder_name = f"{game}-{level}-{player}"
            log = folder / folder_name / f"{int(r['trial']):02}.log"
            r["actions"] = "|".join(log.read_text().splitlines())
    return rows


def check_pairs(rows):
    # The first cue is drawn at the end of tick 31. In Sundae the second
    # TOSS follows the first press by 59 ticks including flight and landing.
    pairs = defaultdict(dict)
    for row in rows:
        game, level, player = row_key(row)
        trial = int(row["trial"])
        presses = {}
        for line in row["actions"].split("|"):
            tick, seat, button = line.split()
            if 33 < int(tick) < int(row["finish"]) and button in ("+left=1", "+right=1"):
                presses.setdefault(int(seat), int(tick))
        assert {1,2} <= presses.keys(), (game,level,trial,player,presses)
        times = presses[1], presses[2]
        pairs[game,level,trial][player] = times
    grids = defaultdict(set)
    for (game,level,trial), sides in pairs.items():
        key = game,level,trial
        assert set(sides) == {"follow","mistake"} and sides["follow"] == sides["mistake"], (
            "unpaired reactions", key, sides)
        a,b = sides["follow"]
        first = {"sundae":16,"piggy":6,"tub":17}[game]
        second_cue = a + 59 if game == "sundae" else 31
        delay = a-31-first, b-second_cue-first
        assert delay == (trial%10, trial//10), ("wrong reaction grid",key,delay)
        grids[game,level].add(delay)
    assert len(grids) == 9
    for name, grid in grids.items():
        assert grid == set(product(range(10),repeat=2)), name
    print(f"{len(pairs)} matched pairs across {len(grids)} complete 10 by 10 reaction grids.")


def check_table(rows):
    check_pairs(rows)
    groups = defaultdict(list)
    for r in rows:
        groups[row_key(r)].append(r)
    assert set(groups) == set(product(PROGRESS, (1,2,3), ("follow","mistake")))
    for name, group in sorted(groups.items()):
        game, level, style = name
        assert sorted(int(r["trial"]) for r in group) == list(range(100)), name
        distinct = set()
        assert len({r["board_after_tally"] for r in group}) == 100, name
        for r in group:
            assert r["won"] in ("0","1")
            assert int(r["seats"]) == 2 + int(r["trial"]) % 3
            # Exclude menu actions and key releases at the terminal frame.
            play = tuple(line for line in r["actions"].split("|")
                         if 33 < int(line.split()[0]) < int(r["finish"]))
            assert len({line.split()[1] for line in play}) >= 2
            distinct.add(play)
            if int(r["won"]):
                assert int(r["progress"]) == PROGRESS[game][1][level-1]
        wins = sum(int(r["won"]) for r in group)
        times = sorted(int(r["finish"])-31 for r in group)
        print(*name, f"{wins}/100 won, {len(distinct)} plays, "
              f"median {(times[49]+times[50])/120:.2f} s", flush=True)
        assert len(distinct) == 100
        assert wins == (100 if style=="follow" else 0)


def replay(row, engine, folder):
    name, level, style = row_key(row)
    trial = int(row["trial"])
    ticket = f"{name}-{level}-{style}-{trial:02}"
    log = folder / f"{ticket}.log"
    log.write_text(row["actions"].replace("|","\n")+"\n")
    finish = int(row["finish"])
    world = Path("fixtures")/name
    # Look on both sides of the claimed finish. A correct answer at
    # the end alone could conceal an earlier, different outcome.
    text = f"step {finish-1}\nstep 1\nstep 1\nstatus\nquit\n"
    child = sp.run([engine,"live",world/"game.world","--rules",world/"rules","--inputs",log],
                   text=True, input=text, capture_output=True, timeout=120, check=True)
    lines = child.stdout.splitlines()
    result, tone = ("won","win") if int(row["won"]) else ("lost","lose")
    out = f"outcome {result} {row['score']}"
    expected = f"ok tick {finish+1} hash {row['board_after_tally']}"
    checkpoints = [i for i,line in enumerate(lines) if line.startswith("ok tick ")]
    assert len(checkpoints) == 4, (ticket,lines)
    a,b,c,d = checkpoints
    assert lines[a].startswith(f"ok tick {finish-1} hash ")
    assert lines[b].startswith(f"ok tick {finish} hash ")
    assert lines[c] == lines[d] == expected, (ticket,expected,lines)
    assert not any(line.startswith("outcome ") for line in lines[:a])
    assert lines[b-1] == lines[c-1] == lines[d-1] == out
    assert f"sound {finish-1} {tone}" in lines[a+1:b]
    for key, value in [("level",level),("crew",row["seats"]),
                       (PROGRESS[name][0],row["progress"])]:
        assert f"value {key} {value}" in lines
    assert f'button tally "{result.upper()}   SCORE {row["score"]}" hovered false' in lines
    return ticket,expected


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--collect", type=Path)
    p.add_argument("--engine", type=Path, default=Path("target/debug/eng"))
    p.add_argument("--all", action="store_true")
    p.add_argument("--workers", type=int, default=4)
    args=p.parse_args()
    rows=read_evidence(args.collect)
    check_table(rows)
    selected=[r for r in rows if args.all or int(r["trial"]) in (97,98,99)]
    with tempfile.TemporaryDirectory(dir="target") as tmp, ThreadPoolExecutor(args.workers) as pool:
        jobs=[pool.submit(replay,r,args.engine,Path(tmp)) for r in selected]
        for job in jobs:
            print(*job.result(),flush=True)
    print(f"{len(selected)} complete replays matched the outcome tick, cue, score, "
          "progress, on-screen tally and hash.")
    if args.collect:
        with (args.collect/EVIDENCE.name).open("w",newline="") as out:
            writer=csv.DictWriter(out,fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__=="__main__":
    main()
