"""Count early failures as well as successful pairs in a one-author trial.

The scorer accepts a game after two cold outcomes on one revision. This
additional diagnostic asks the stricter question of whether the author's
first two launches with named input files already proved both endings.
A short preview, a repeated input file or a failure counts as a launch.
"""
import json
import sys
from score import candidates, decode, END, HASH
from studio import HERE

def audit(room):
    tape=[json.loads(line) for line in (room/"wire.jsonl").read_text().splitlines()]
    total=sum("launch" in row for row in tape)
    failed=sum("exit" in row and row["exit"]!=0 for row in tape)
    calls=sum("request" in row for row in tape)
    errors=0
    revisions=set()
    for row in tape:
        if "reply" in row:
            obj=json.loads(row["reply"])
            errors+=int("error" in obj or bool(obj.get("result",{}).get("isError")))
        if "launch" in row:
            raw=row["launch"]
            if any(k.startswith("rules/") and k.endswith(".ts") for k in raw["files"]):
                revisions.add(raw["revision"])
    assert total==sum("exit" in row for row in tape)
    _,_,verified=candidates(room)[0]
    assert set(verified)=={"won","lost"}
    # Establish the chronological order before consulting proof filenames.
    named = [(r["ns"], i, r) for i,r in enumerate(tape, 1)
             if r.get("launch",{}).get("input") is not None]
    assert len(named) >= 2 and named == sorted(named, key=lambda x:x[:2])
    def first_outcome(pid):
        for row in tape:
            if row["channel"] == pid and "reply" in row:
                text = decode(row)
                end = END.search(text)
                if HASH.search(text) and end:
                    return end[1]
        return "none"
    pair_ids = {proof["pid"] for proof in verified.values()}
    assert len(pair_ids) == 2
    def proved(rows):
        channels = {row["channel"] for _,_,row in rows}
        return channels == pair_ids and all(
            first_outcome(proof["pid"]) == name for name,proof in verified.items())
    filenames = [next(row for row in named if row[2]["launch"]["input"] == proof["input"])
                 for proof in verified.values()]
    entries = [f'{i}:{row["launch"]["input"]}/{first_outcome(row["channel"])}'
               for _,i,row in named[:2]]
    return total,failed,calls,errors,len(revisions),entries,proved(named[:2]),proved(filenames)

def main():
    batch=sys.argv[1]
    rooms=[HERE/batch/f"{int(n):02}" for n in sys.argv[2:] or range(1,11)]
    print("Room launches nonzero requests errors revisions first two named inputs (line:log/result) chronological by-filename")
    both=by_name=0
    for room in rooms:
        starts,failed,calls,errors,versions,report,pair,filenames=audit(room)
        both+=pair
        by_name+=filenames
        print(f"{room.name} {starts:8} {failed:7} {calls:8} {errors:6} {versions:9} "
              f"{report[0]:>20} {report[1]:>20} {str(pair):>13} {str(filenames):>11}")
    print(f"First two named launches proved the pair for {both}/{len(rooms)} games")
    print(f"First launch per proof filename proved the pair for {by_name}/{len(rooms)} games")

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
