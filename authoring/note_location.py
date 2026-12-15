"""Small text preview for an already verified reel note. No file access."""
from .jump import locate_picture
from .reel import FPS


def timecode(n):
    ms=(1000*n+FPS//2)//FPS
    return f"{ms//60000:02}:{ms//1000%60:02}.{ms%1000:03}"


def times(frames,*,cut=False):
    items=[(f"{n-1} → " if cut else "")+f"{n} ({timecode(n)})" for n in frames[:3]]
    if len(frames)>3:
        items.append(f"{len(frames)-3} more")
    return ", ".join(items)


def orientation(note,shots):
    """Shots are the verified plan, including all cases in edit order."""
    frame,at,case=note["frame"],note["picture"],note["case"]
    ctx=note.get("context",{})
    h=ctx.get("history")
    spans=ctx.get("reel_values")
    first=note.get("comparison",{}).get("first_state_difference")
    out=[f"Original reel pin at frame {times([frame])}, shot {note['shot']}. "
         f"Source {case} picture {at} ({timecode(at)} from picture 0)."]
    change=next((x for x in reversed(h["entries"]) if x["picture"]>0 and x["before"]!=x["after"]),None) if h else None
    if change:
        def display(x):
            return "absent" if x is None else str(x)
        target=locate_picture(shots,case,change["picture"])
        label=f"Latest {h['key']} change {display(change['before'])} → {display(change['after'])}"
    elif first:
        target=first
        label="First state difference between versions"
    else:
        target=None
    if target:
        out.extend(location(target,label))
    if first and target["picture"]!=first["picture"]:
        out.extend(location(first,"First state difference between versions"))
    if not h and first:
        out.append("Request history for the relevant value to locate its actual change.")
    if spans:
        hit=next((r for r in spans["ranges"] if r["first_frame"]<=frame<=r["last_frame"]),None)
        if hit:
            lo,hi=hit["first_frame"],hit["last_frame"]
            out.append(f"Verified trace at the pin spans reel frames {lo}–{hi} inclusive for {h['key']} = "
                       f"{hit['value'] if hit['value'] is not None else 'absent'}. Check images for visibility.")
        if spans["unknown_before_history"]:
            out.append(f"{spans['unknown_before_history']} reel frames predate the retained history.")
        if spans["unknown_after_picture"]:
            out.append(f"{spans['unknown_after_picture']} reel frames use source pictures beyond {at} and remain unverified.")
    return out


def location(target,label):
    out=[]
    t=target["picture"]
    where="in the original reel at frame "+times(target["frames"]) if target["frames"] else "omitted from the original reel"
    out.append(f"{label} at source picture {t} ({timecode(t)}), {where}.")
    if "earlier" in target and "later" in target:
        a,b=target["earlier"],target["later"]
        adjacent=[n for n in b["frames"] if n-1 in a["frames"]]
        if adjacent:
            out.append(f"Reel jumps from source {a['picture']} to {b['picture']} between frames "+times(adjacent,cut=True)+".")
        else:
            out.append(f"Nearest included source pictures are {a['picture']} at reel frame {times(a['frames'])} "
                       f"and {b['picture']} at reel frame {times(b['frames'])}. The edit places these pictures in separate positions or in reverse order.")
    return out
