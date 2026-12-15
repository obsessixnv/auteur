"""Locate a replayed value in the original edit, independently of write locations."""
from collections import deque

from .project import require


def value_spans(shots,case,through,history,*,limit=8):
    """Project a verified history onto matching shots in reel order.

    The first retained write also tells us the preceding picture's value.
    A truncated history proves nothing earlier. A missing value (None) is
    an observation, distinct from an unreplayed or discarded picture.
    """
    require(type(limit) is int and 1<=limit<=64,"Choose a range limit of 1–64")
    entries=history["entries"]
    require(entries and 0<=entries[0]["picture"]<=through
            and entries[-1]["after"]==history["value"],"Incomplete value history")
    start=max(0,entries[0]["picture"]-1) if history["truncated"] else 0
    value=entries[0]["before"]
    intervals=[]
    previous=-1
    for entry in entries:
        picture=entry["picture"]
        require(previous<picture<=through and entry["before"]==value,"Inconsistent value history")
        previous=picture
        if entry["after"]!=value:
            if picture>start:
                intervals.append((start,picture-1,value))
            start,value=picture,entry["after"]
    intervals.append((start,through,value))

    ranges=deque(maxlen=limit)
    total=known=matched=earlier=later=0
    for number,shot in enumerate(shots,1):
        if shot["case"]!=case:
            continue
        lo,hi=shot["start"],shot["end"]
        earlier+=max(0,min(hi+1,intervals[0][0])-lo)
        later+=max(0,hi-max(lo-1,through))
        for a,b,v in intervals:
            first,last=max(lo,a),min(hi,b)
            if first>last:
                continue
            count=last-first+1
            total+=1
            known+=count
            if v==history["value"]:
                matched+=count
            ranges.append(dict(shot=number,first_frame=shot["offset"]+first-lo,
                               last_frame=shot["offset"]+last-lo,
                               first_picture=first,last_picture=last,value=v))
    return dict(key=history["key"],through_picture=through,selected_value=history["value"],
                frames_with_selected_value=matched,known_frames=known,
                unknown_before_history=earlier,unknown_after_picture=later,
                ranges=list(ranges),total=total,truncated=total>len(ranges),
                scope="Matching case only. Inclusive trace ranges in reel order. "
                      "Counts include repeated shots. Visibility requires an image check.")
