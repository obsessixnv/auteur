"""Count early failures as well as successful pairs in a one-author trial.

The scorer accepts a game after two cold outcomes on one revision. This
additional diagnostic asks the stricter question of whether the author's
first attempts at the two recordings already worked without any revision.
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
    # A probe that stops early for a snapshot does not prove a win/loss.
    # Neither does a failed launch or a result from a later process.
    pair=True
    report=[]
    for name in ("won","lost"):
        proof=verified[name]
        launch=next(r for r in tape if r.get("launch",{}).get("input")==proof["input"])
        stream=[r for r in tape if r["channel"]==launch["channel"]]
        results=[END.search(decode(r))[1] for r in stream if "reply" in r
                 and HASH.search(decode(r)) and END.search(decode(r))]
        result=results[0] if results else "none"
        report.append(result)
        pair &= (launch["channel"]==proof["pid"] and result==name)
    return total,failed,calls,errors,len(revisions),report,pair

def main():
    batch=sys.argv[1]
    rooms=[HERE/batch/f"{int(n):02}" for n in sys.argv[2:] or range(1,11)]
    print("Room launches nonzero requests errors revisions first-win-log first-lose-log first-pair")
    both=0
    for room in rooms:
        starts,failed,calls,errors,versions,report,pair=audit(room)
        both+=pair
        print(f"{room.name} {starts:8} {failed:7} {calls:8} {errors:6} {versions:9} "
              f"{report[0]:>13} {report[1]:>14} {str(pair):>10}")
    print(f"Original two log launches were the scored pair for {both}/{len(rooms)} games")

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
