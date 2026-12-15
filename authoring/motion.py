"""Measure the sampled path of one body without inferring intent from game rules."""
import math

from .evidence import frames, timeline_cues
from .project import require
from .player import WIDTH, HEIGHT
from .sightline import screen_center
from .spatial import camera
from .trace import position, recorded
from .index import lines


def excursions(coordinates, start):
    """Greatest ordered rises and falls. Keep the earliest equal pair."""
    low = high = coordinates[0]
    bottom = top = start
    rise = fall = dict(distance=0, start=start, end=start)
    for tick, x in enumerate(coordinates, start):
        if x-low > rise["distance"]:
            rise = dict(distance=x-low, start=bottom, end=tick)
        if high-x > fall["distance"]:
            fall = dict(distance=high-x, start=top, end=tick)
        if x < low:
            low, bottom = x, tick
        if x > high:
            high, top = x, tick
    return dict(delta=coordinates[-1]-coordinates[0], min=low, max=high,
                rise=rise, fall=fall)


def framing(path, start):
    """Summarize center projections. Never infer a jump across missing pictures."""
    seen = 0
    nearest = peak = previous = gap = longest = None
    for tick, uv in enumerate(path, start):
        if uv is None:
            previous = None
            if gap is None:
                gap = dict(start=tick, end=tick)
            gap["end"] = tick
            if longest is None or tick-gap["start"] > longest["end"]-longest["start"]:
                longest = gap
            continue
        seen += 1
        gap = None
        x, y = point = (uv[0]*WIDTH, uv[1]*HEIGHT)
        distance = min(x, WIDTH-x, y, HEIGHT-y)
        if nearest is None or distance < nearest["pixels"]:
            nearest = dict(picture=tick, pixels=distance, center=[x,y])
        if previous is not None:
            step = math.dist(previous, point)
            if peak is None or step > peak["pixels"]:
                peak = dict(start=tick-1, end=tick, pixels=step)
        previous = point
    return dict(canvas=[WIDTH,HEIGHT], on_screen=seen, outside=len(path)-seen,
                longest_outside=longest, nearest_edge=nearest, peak_step=peak,
                scope="Projected center only. No occlusion, silhouette or UI test.")


def motion(project, case, body, start, end, baseline=None, contact=None):
    require(0 <= start < end <= start+3600, "Select 1–3600 intervals in one stage visit")
    require(body >= 0 and (contact is None or contact >= 0 and body != contact),
            "Use distinct nonnegative body IDs")
    with recorded(project, case, baseline) as (game, stream, info):
        spec = game.cases[case]
        require(end <= spec["ticks"], "End picture exceeds the recording")
        pairs = {f"{body}:{contact}", f"{contact}:{body}"}
        samples = []
        screen = []
        has_camera = False
        touches = []
        for row in frames(stream, timeline_cues(game, spec)):
            tick = row["tick"]
            if tick < start:
                continue
            if tick == start:
                level, offset, first = row["level"], row["local"], row["hash"]
                if contact is not None:
                    require(any(key == f"{contact}.body" for _,(key,*_) in lines(game.worlds[level])),
                            f"No authored contact body {contact} in {level}")
            require(row["level"] == level and row["local"] == offset+tick-start,
                    f"Stage changed or restarted at picture {tick}")
            pose = position(row["bodies"], body)
            require(pose is not None, f"Body {body} has no recorded pose at picture {tick}. Use moment for static bodies.")
            samples.append(pose["position"])
            view = row["view"]
            has_camera |= view!="-"
            screen.append(None if view=="-" else screen_center(camera(view),pose["position"]))
            if contact is not None:
                require("contacts" in row, "This binary does not support detailed contacts")
                if not pairs.isdisjoint(row["contacts"].split()):
                    touches.append(tick)
            if tick == end:
                break
        require(len(samples) == end-start+1, "Incomplete recording")
        segments = [math.dist(a,b) for a,b in zip(samples,samples[1:])]
        fastest = segments.index(max(segments))
        axes = {name:excursions(axis,start) for name,axis in zip("xyz",zip(*samples),strict=True)}
        report = dict(case=case, body=body, stage=level, stamp=info["stamp"], baseline=baseline,
                      start=start, end=end, samples=len(samples), first_hash=first, last_hash=row["hash"],
                      origin=samples[0], destination=samples[-1], axes=axes, distance=math.fsum(segments),
                      peak_step=dict(distance=segments[fastest], start=start+fastest, end=start+fastest+1))
        report["framing"] = framing(screen,start) if has_camera else None
        if contact is not None:
            report["contact"] = dict(body=contact, samples=len(touches),
                                     first=touches[0] if touches else None, last=touches[-1] if touches else None)
        return report
