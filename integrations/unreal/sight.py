"""Reduce the optional Unreal depth samples to a testable camera observation.

A depth gap measures the solid surface *in front of an anchor*. It can
include part of the object itself. Pick a tolerance larger than that object's
front-to-pivot distance. No confidence is assigned to transparent objects,
thin details, color legibility or cutscenes with a different projection.
"""

import math
import statistics
import struct
import sys
from pathlib import Path

from .observation import require


def gap(anchor, eye, samples, depth_size, picture_size):
    """Sample a 3x3 neighborhood around this anchor, in camera-space cm."""
    w, h = picture_size
    x, y = anchor["sx"], anchor["sy"]
    if not anchor["projected"] or not (0 <= x < w and 0 <= y < h):
        return {"within": False}
    pitch, yaw = map(math.radians, [eye["pitch"], eye["yaw"]])
    forward = (math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
    axial = sum((anchor[k] - eye[k]) * v for k, v in zip("xyz", forward))
    require(math.isfinite(axial) and axial > 0, "Invalid projected depth")
    dw, dh = depth_size
    a, b = int(x * dw / w), int(y * dh / h)
    neighborhood = [
        samples[j * dw + i]
        for j in range(max(0, b - 1), min(dh, b + 2))
        for i in range(max(0, a - 1), min(dw, a + 2))
    ]
    valid = [v for v in neighborhood if v > 0 and math.isfinite(v)]
    result = {
        "within": True,
        "at_cm": round(axial, 3),
        "valid": len(valid),
        "area": len(neighborhood),
    }
    if len(valid) * 2 <= len(neighborhood):
        return result
    median = statistics.median(valid)
    result["near_cm"] = round(min(valid), 3)
    result["median_cm"] = round(median, 3)
    result["gap_cm"] = round(max(0, axial - median), 3)
    center = samples[b * dw + a]
    if center > 0 and math.isfinite(center):
        result["center_cm"] = round(center, 3)
        result["center_gap_cm"] = round(max(0, axial - center), 3)
    return result


def witnesses(raw, rows, ticks, size):
    """Attach sight observations to the matching rows, with exact framing."""
    require(sys.byteorder == "little", "Expected little-endian Unreal recording")
    require(bool(ticks) and size, "A depth pass requires frames")
    raw = Path(raw)
    require(raw.is_file(), "No depth pass. Recompile the observer with depth support.")
    with raw.open("rb") as f:
        header = f.read(8)
        require(len(header) == 8, "Missing depth dimensions")
        width, height = struct.unpack("<ii", header)
        require(
            0 < width <= size[0] and 0 < height <= size[1] and width * size[1] == height * size[0],
            "Mismatched depth and picture dimensions",
        )
        count = width * height
        require(
            raw.stat().st_size == 8 + len(ticks) * (4 + 4 * count),
            "Truncated or oversized depth pass",
        )
        for t in ticks:
            require(struct.unpack("<i", f.read(4))[0] == t, "Depth pass out of sync")
            samples = memoryview(f.read(count * 4)).cast("f")
            row = rows[t]
            require(row["tick"] == t and "image" in row, "No image at depth timestamp")
            require("eye" in row["pose"], "Depth pass requires a view point")
            row["sight"] = {
                name: gap(p, row["pose"]["eye"], samples, (width, height), size)
                for name, p in row["pose"].items()
                if name != "eye"
            }
    return dict(
        size=[width, height], frames=len(ticks), method="solid_depth", area="3x3 median", unit="cm"
    )
