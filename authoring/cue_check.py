"""Identify consecutive one-shot triggers in a complete campaign replay."""
import re

from .evidence import cues
from .playtime import replay_values
from .project import require


def selection(sound, watch, min_pictures, limit):
    fields = watch.split(",") if watch is not None else []
    require(sound is None or re.fullmatch(r"[a-z_][a-z0-9_]*", sound), "Use one sound name")
    require(len(fields) <= 24 and len(set(fields)) == len(fields)
            and all(re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", k) for k in fields),
            "Use at most 24 distinct value names")
    require(type(min_pictures) is int and 2 <= min_pictures <= 3600, "Count runs of 2–3600 pictures")
    require(type(limit) is int and 1 <= limit <= 32, "Show 1–32 examples")
    return fields


def runs(rows, first, sound, min_pictures, limit):
    """Count by name across positions. A run cannot cross a level reset."""
    active, longest = {}, []
    matched = repeated = starts = channel_updates = silent = 0

    def close(name):
        nonlocal matched, repeated
        run = active.pop(name)
        if run["pictures"] < min_pictures:
            return
        matched += 1
        repeated += run["starts"]
        longest.append(run)
        longest.sort(key=lambda r: (-r["pictures"], -r["starts"], r["first_picture"], r["sound"]))
        del longest[limit:]

    for t, level, local, fields, raw in rows:
        # A rule reacting to input t emits its sound on picture t+1.
        if t <= first:
            continue
        if local == 0:
            for name in list(active):
                close(name)
        current = {}
        for cue in cues(raw):
            name, params = cue["name"], cue["params"]
            if sound is not None and name != sound:
                continue
            if params and params[0] in ("music", "ambience"):
                channel_updates += 1
                continue
            if params and params[-1] == "0":
                silent += 1
                continue
            starts += 1
            if name not in current:
                current[name] = dict(count=0, first=params)
            current[name].update(count=current[name]["count"]+1, last=params)
        for name in active.keys() - current.keys():
            close(name)
        for name, cue in current.items():
            if name not in active:
                active[name] = dict(sound=name, level=level, first_picture=t, first=fields,
                                    first_output=cue["first"], starts=0, pictures=0)
            run = active[name]
            run.update(last_picture=t, last=fields, last_output=cue["last"],
                       starts=run["starts"]+cue["count"], pictures=run["pictures"]+1)
    for name in list(active):
        close(name)
    return dict(sound=sound, start=first, min_pictures=min_pictures, starts=starts, runs=matched,
                starts_in_runs=repeated, ignored_channel_updates=channel_updates,
                ignored_zero_gain=silent, longest=longest, omitted=matched-len(longest))


def cue_check(game, *, case=None, recording=None, hashes=None, playtest=None, start=None,
              sound=None, watch=None, min_pictures=4, limit=8):
    fields = selection(sound, watch, min_pictures, limit)

    def analyze(rows, first):
        return runs(rows, first, sound, min_pictures, limit)

    return replay_values(game, fields, analyze, case=case, recording=recording, hashes=hashes,
                         playtest=playtest, start=start, sounds=True)
