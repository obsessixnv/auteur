"""Compare selected game values in event order, keeping the original clock."""
from contextlib import ExitStack
from itertools import zip_longest

from .evidence import differences, frames, shared_case, timeline_cues
from .project import inventory, require
from .trace import matching, recorded


def observations(game, key, stream, event, selected):
    previous=None
    for row in frames(stream,timeline_cues(game,game.cases[key])):
        if matching(row,previous,event,game.cases[key].get("physics")):
            missing=[name for name in selected if name not in row["values"]]
            require(not missing,f"Missing values {missing} at picture {row['tick']} of {key}")
            yield dict(picture=row["tick"],level=row["level"],
                       values={name:row["values"][name] for name in selected})
        previous=row
    require(previous is not None and previous["tick"]==game.cases[key]["ticks"],"Incomplete trace")


def align(game,case,event,values,other=None,baseline=None,limit=8):
    """Compare two player takes OR the same take across saved source versions."""
    require(bool(other)!=bool(baseline),"Choose either another case or a saved version")
    require(other is None or other!=case,"Select two different cases")
    require(event.strip() and 1<=limit<=50,"Supply an event and a limit of 1–50")
    fields=list(dict.fromkeys(k.strip() for k in values.split(",") if k.strip()))
    require(1<=len(fields)<=16,"Select 1–16 comma-separated values")
    with ExitStack() as stack:
        first=stack.enter_context(recorded(game,case,baseline))
        second=stack.enter_context(recorded(game,other or case))
        if baseline:
            shared_case(first[0],inventory(first[0].root),game,case,baseline)
        else:
            require(first[2]["stamp"]["source"]==second[2]["stamp"]["source"],"Project changed")
            require(game.cases[case].get("stage")==game.cases[other].get("stage"),
                    "Both recordings must start in the same stage")
        require(first[2]["stamp"]["engine"]==second[2]["stamp"]["engine"],"Engine changed")
        def rows(side):
            source,stream,info=side
            return observations(source,info["stamp"]["case"],stream,event,fields)
        pairs=zip_longest(rows(first),rows(second))
        counts=[0,0]
        changes=[]
        total=offsets=worst=0
        for number,(a,b) in enumerate(pairs,1):
            counts[0]+=int(a is not None)
            counts[1]+=int(b is not None)
            if a and b:
                delta=b["picture"]-a["picture"]
                offsets+=int(delta!=0)
                worst=max(worst,abs(delta))
                changed=differences(a["values"],b["values"])
                if not changed and a["level"]==b["level"]:
                    continue
            else:
                changed=None
            total+=1
            if len(changes)<limit:
                changes.append(dict(ordinal=number,before=a,after=b,changed=changed))
        require(any(counts), "The chosen event never occurred on either side")
        def describe(side,count):
            info=side[2]
            return dict(stamp=info["stamp"],baseline=info["baseline"],count=count,
                        result=info["result"]["result"],score=info["result"]["score"])
        before,after=describe(first,counts[0]),describe(second,counts[1])
        return dict(event=event,values=fields,before=before,after=after,
                    same_observations=not total,same_result=(before["score"],before["result"])==
                    (after["score"],after["result"]),timing_changes=offsets,max_tick_offset=worst,
                    differences=total,truncated=total>len(changes),changes=changes)
