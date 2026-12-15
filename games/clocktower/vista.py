"""Look back across the alpine pass from the elevated gallery."""
from math import cos, sin


def vista():
    fields = []

    def scenery(body, name, position, rotation):
        fields.extend([
            f"{body}.body static",
            f"{body}.shape box .1 .1 .1",
            f"{body}.position {position}",
            f"{body}.rotation {rotation}",
            f"{body}.model tower/{name}.gltf",
        ])

    # Turn the tower panorama around and pitch it under the high gallery camera.
    panorama = ("sky", "chain", "crest", "shoulder", "lake", "westbank", "eastbank")
    for body, name in enumerate(panorama, 9001):
        scenery(body, name, "0 1.4 -6.5", f"0 {cos(.345)} {sin(.345)} 0")

    # The treetops rise along each side of the platform, outside both rails.
    pines = [
        (7.2, -4, -1.7, 3), (7.7, -3.6, -.2, 2), (9.05, -3.5, 2.4, 3),
        (9.6, -3.9, 3.8, 2), (10.8, -3.5, 4.2, 3), (10.4, -3.9, 2, 2),
    ]
    for side, first in [(-1, 9030), (1, 9020)]:
        for i, (x, y, z, tree) in enumerate(pines):
            angle = i * 1.16 + side * .4
            scenery(first + i, f"fir{tree}", f"{side*x} {y} {z}",
                    f"0 {sin(angle)} 0 {cos(angle)}")
    return "\n".join(fields) + "\n"
