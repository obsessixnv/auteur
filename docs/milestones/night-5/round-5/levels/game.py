"""Steer on Switchback's centre lines, taking a side lane for some optional bells."""
from pathlib import Path
from random import Random
import sys

GAME = Path(__file__).resolve().parents[5]/"scenes/story/switchback"
sys.path.insert(0, str(GAME))
from course import ROUTES, SPEED, SIDE

# Input begins on the tick *before* each step.
HZ = 60


def sections(seed: int, miss=False):
    """Yield the duration and local key changes for each bridge."""
    rng = Random(seed)
    for route in ROUTES:
        events = []
        start = rng.randint(24, 54)

        def at(distance):
            return start+round(distance*HZ/SPEED)

        def hold(action, press, release):
            events.append((press, "+"+action))
            events.append((release, "-"+action))

        stop = at(route.goal)-5
        hold("up", start, stop)
        lane = rng.choice((0., 1.2)) if route.name != "summit" else 0.
        actual = 0.
        for (d, x), (end, target) in zip(route.marks, route.marks[1:]):
            if x == target:
                continue
            if end == 12:
                target += lane if target > 0 else -lane
            extra = rng.randint(-3, 3)
            ticks = round((target-actual)*HZ/SIDE) + extra
            # Exit a side lane early enough to line up before the next bend.
            lead = round(abs(x-actual)*HZ/SIDE) if d in (22, 18) else 0
            t = at(d) - lead + rng.randint(-3, 3)
            hold("right" if ticks > 0 else "left", t, min(stop-2, t+abs(ticks)))
            actual += ticks*SIDE/HZ
        for gap in route.gaps:
            if miss and route.name == "gorge":
                continue
            t = at(gap-3)+rng.randint(-5, 5)
            hold("jump", t, t+rng.randint(5, 11))
        yield route.name, stop+2, sorted(events)
        if miss and route.name == "gorge":
            break


def log(events, offset=0):
    return "".join(f"{tick+offset} 1 {action}\n" for tick, action in events)


def sequence(seed: int, miss=False) -> str:
    offset = 0
    lines = []
    for _, steps, events in sections(seed, miss):
        lines.append(log(events, offset))
        offset += steps
    return "".join(lines)


def continuation(log: str, tick: int) -> str:
    """Replay the controls from a checkpoint. Tick zero drives the next step.

    A new recording starts with empty hands. Reconstruct the controls held
    through the first resumed step, including changes on the checkpoint tick.
    Keep the relative timing of all later presses and releases.
    """
    if tick < 0:
        raise ValueError("negative checkpoint tick")
    held = {}
    later = []
    for line in log.splitlines():
        words = line.partition("#")[0].split()
        if not words:
            continue
        when, player, *changes = words
        offset = int(when) - tick
        if offset > 0:
            later.append(" ".join([str(offset), player, *changes]) + "\n")
            continue
        for change in changes:
            key = (player, change[1:].partition("=")[0])
            if change.startswith("+"):
                held[key] = change
            elif change.startswith("-"):
                held.pop(key, None)
            else:
                raise ValueError("expected named action in input log")
    initial = [f"0 {player} {action}\n" for (player, _), action in sorted(held.items())]
    return "".join(initial + later)


if __name__ == "__main__":
    (GAME/"win.log").write_text(sequence(0))
    (GAME/"fail.log").write_text(sequence(0, miss=True))
