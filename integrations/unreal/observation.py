"""A local UE take: a real keyboard stream, fixed step and optional frame range.

The clock here indexes input samples. This does not claim that physics, render
scheduling or platforms replay bit-for-bit. Each invocation is a new process.
"""

import hashlib
import json
import math
import re
from pathlib import Path

HZ = 60
MAX_STEPS = 18000
MAX_FRAMES = 3600
KEYS = {chr(i).lower(): chr(i) for i in range(65, 91)}
KEYS.update(
    space="SpaceBar",
    spacebar="SpaceBar",
    enter="Enter",
    shift="LeftShift",
    up="Up",
    down="Down",
    right="Right",
    left="Left",
    ctrl="LeftControl",
    alt="LeftAlt",
    lmb="LeftMouseButton",
    rmb="RightMouseButton",
    tab="Tab",
    backspace="BackSpace",
    escape="Escape",
)
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,62}\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compile_keys(text, end):
    """Expand button taps. Disallow ambiguous same-key transitions in one sample."""
    require(1 <= end <= MAX_STEPS, "Invalid take length")
    events = []
    for line, raw in enumerate(text.splitlines(), 1):
        words = raw.split("#")[0].split()
        if not words:
            continue
        require(
            len(words) >= 2 and words[0].isdigit(), f"Input line {line}: expected tick and keys"
        )
        t = int(words[0])
        for token in words[1:]:
            name = token.lstrip("+-").lower()
            key = KEYS.get(name)
            require(
                key and token.lower() in (name, "+" + name, "-" + name),
                f"Unknown input on line {line}: {token}",
            )
            events.append((t, key, not token.startswith("-")))
            if not token.startswith(("-", "+")):
                events.append((t + 1, key, False))
    events.sort(key=lambda t: t[0])
    seen, down = set(), set()
    for t, key, rising in events:
        require(0 <= t < end, f"Input outside take at {t}")
        require((t, key) not in seen, f"Multiple changes for {key} at {t}")
        require((key in down) != rising, f"Redundant change for {key} at {t}")
        seen.add((t, key))
        if rising:
            down.add(key)
        else:
            down.remove(key)
    return events


def capture(text, end):
    if not text:
        return range(0)
    args = [int(x) for x in text.split(":")]
    require(len(args) in (2, 3), "Use START:STOP[:STEP] for the capture range")
    frames = range(*args)
    require(0 <= frames.start < frames.stop <= end and frames.step > 0, "Invalid capture span")
    require(
        len(frames) <= MAX_FRAMES,
        "At most 3600 frames per video. Narrow the span or increase the step.",
    )
    return frames


def tape(text, end, frames):
    events = compile_keys(text, end)
    header = f"{end} {frames.start} {frames.stop} {frames.step}\n"
    return header + "".join(f"{t} {k} {'+' if state else '-'}\n" for t, k, state in events)


def trace(path, end, samples, expected):
    ticks = [dict(tick=i, pose={}, read={}, keys=[]) for i in range(end)]
    size = None
    seen = []
    delivered = []
    next_frame = 0
    complete = False

    def number(x):
        f = float(x)
        require(math.isfinite(f), "Non-finite measurement")
        return f

    for line, raw in enumerate(Path(path).read_text().splitlines(), 1):
        parts = raw.split("\t")
        require(not complete and len(parts) >= 3, f"Unexpected row {line}")
        op, t, r, *fields = parts
        t = int(t)
        if op == "end":
            require(
                t == end and int(r) == len(samples) and fields == ["0"],
                "Capture did not complete successfully",
            )
            complete = True
            continue
        require(0 <= t < end, f"Invalid sample index at line {line}")
        row = ticks[t]
        if op == "step":
            require(t == next_frame and not fields, f"Step {t} is out of order")
            row["dt"] = number(r)
            require(abs(row["dt"] - 1 / HZ) <= 0.000002, f"Unexpected delta at {t}: {r}")
            next_frame += 1
        elif op == "key":
            require(
                len(fields) == 2 and all(x in ("0", "1") for x in fields),
                f"Invalid button message at {t}",
            )
            delivered.append((t, r, fields[0] == "1"))
            row["keys"].append([r, int(fields[0]), int(fields[1])])
        elif op in ("read", "pose"):
            name = r.lower()
            require(
                bool(NAME.fullmatch(r)) and name not in row[op],
                f"Missing or duplicate {op} name {r} at {t}",
            )
            if op == "pose":
                require(len(fields) == 9 and fields[6] in ("0", "1"), f"Invalid pose at {t}")
                row["pose"][name] = dict(
                    zip(
                        ("x", "y", "z", "pitch", "yaw", "roll", "projected", "sx", "sy"),
                        map(number, fields),
                    )
                )
            else:
                require(
                    len(fields) == 1 and fields[0] and len(fields[0]) < 200,
                    f"Invalid reading {r} at {t}",
                )
                try:
                    scalar = float(fields[0])
                except ValueError:
                    scalar = fields[0]
                else:
                    require(math.isfinite(scalar), f"Non-finite scalar {r}")
                row["read"][name] = scalar
        elif op == "image":
            require(len(fields) == 2 and int(r) == len(seen), f"Invalid frame number at {t}")
            dims = tuple(map(int, fields))
            if size is None:
                size = dims
            require(
                dims == size and min(dims) > 0 and max(dims) <= 4096, "Unexpected frame dimensions"
            )
            row["image"] = int(r)
            seen.append(t)
        else:
            raise ValueError(f"Unknown record {op} on line {line}")
    require(complete and next_frame == end, "Incomplete trace")
    require(list(samples) == seen, "Captured frames do not match the requested interval")
    require(expected == delivered, "Requested key changes differ from the input log")
    return ticks, size


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
