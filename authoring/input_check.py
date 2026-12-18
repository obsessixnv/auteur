"""What followed a raw button press in an exact replay, without asserting causality."""
from collections import Counter
from itertools import pairwise
import re

from .playtime import HZ, replay_values
from .project import require
from .reaction import condition


def selection(button, player, expect, watch, within, limit):
    def name(key):
        return re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", key)

    require(name(button) and type(player) is int and 1 <= player <= 0xffffffff,
            "Give one raw button name and a positive player number")
    require(type(within) is int and 1 <= within <= 3600, "Use a response window of 1–3600 ticks")
    require(type(limit) is int and 1 <= limit <= 32, "Show 1–32 examples per group")
    field, target = condition(expect) if "=" in expect else (expect, None)
    require(name(field), "Expect a value name or NAME=NUMBER")
    extra = [] if watch is None else watch.split(",")
    require(len(extra) <= 23 and len(set(extra)) == len(extra) and all(map(name, extra)),
            "Watch up to 23 distinct additional game values")
    return field, target, list(dict.fromkeys([field, *extra]))


def follow(rows, start, key, field, target, within, limit):
    """Press on edge n of raw input. Picture n+1 is the earliest possible response."""
    status = Counter()
    delays = Counter()
    samples = {"observed": [], "other": []}
    pending = None

    def close(reason, picture, values):
        nonlocal pending
        status[reason] += 1
        found = reason == "observed"
        elapsed = picture - pending["input_tick"]
        if found:
            delays[elapsed] += 1
        group = samples["observed" if found else "other"]
        if len(group) < limit:
            group.append(dict(**pending, status=reason, last_picture=picture, last=values,
                              response_ticks=elapsed if found else None))
        pending = None

    for (tick, level, local, before, previous), (picture, _, next_local, now, raw) in pairwise(rows):
        if tick < start:
            continue
        if key in raw and key not in previous:
            if pending:
                close("superseded", tick, before)
            pending = dict(input_tick=tick, level=level, local=local, raw_value=raw[key],
                           before=before, first=now, first_changes={})
        if not pending:
            continue
        # The newest frame already belongs to another visit. Never confuse
        # its default values with the last input being accepted.
        if next_local == 0:
            close("level_change", picture, now)
            continue
        for name, value in now.items():
            if name in before and value != before[name] and name not in pending["first_changes"]:
                pending["first_changes"][name] = dict(picture=picture, value=value)
        if field not in before or field not in now:
            close("missing", picture, now)
        elif target is not None and pending["before"][field] == target:
            close("already_at_target", picture, now)
        elif now[field] != before[field] and (target is None or now[field] == target):
            close("observed", picture, now)
        elif picture - pending["input_tick"] >= within:
            close("expired", picture, now)
    if pending:
        close("recording_end", picture, now)

    return dict(control=key, field=field, equals=target, within_ticks=within, hz=HZ,
                start_input=start, presses=status.total(), counts=dict(status),
                response_ticks=dict(sorted(delays.items())), examples=samples,
                examples_omitted=dict(observed=status["observed"]-len(samples["observed"]),
                                      other=status.total()-status["observed"]-len(samples["other"])))


def input_check(game, *, button, expect, within, player=1, watch=None, limit=6,
                case=None, recording=None, hashes=None, playtest=None, start=None):
    field, target, keys = selection(button, player, expect, watch, within, limit)

    def analyze(rows, first):
        return follow(rows, first, f"{player}:{button}", field, target, within, limit)

    return replay_values(game, keys, analyze, case=case, recording=recording,
                         hashes=hashes, playtest=playtest, start=start)
