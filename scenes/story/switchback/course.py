"""Centre lines for the bridge builder and the player who reads the map."""
from typing import NamedTuple

RADIUS = .5
WIDTH = 4.8
SPEED = 6
SIDE = 3.6


class Route(NamedTuple):
    name: str
    marks: tuple  # (metres from the tee, metres east)
    post: int
    gaps: tuple
    bells: tuple  # (distance, lane)
    eye: float

    def x(self, distance):
        for (start, x), (end, y) in zip(self.marks, self.marks[1:]):
            if distance <= end:
                return x + (y - x) * max(0, distance - start) / (end - start)
        return self.marks[-1][1]

    @property
    def goal(self):
        return self.marks[-1][0]


ROUTES = (
    Route("pines", ((0, 0), (4, 0), (12, 4.8), (22, 4.8), (30, 0),
                    (34, 0), (42, -4.8), (46, -4.8)), 20, (), ((16, 1), (32, -1)), 3.6),
    Route("gorge", ((0, 0), (4, 0), (12, -4.8), (18, -4.8), (34, 4.8),
                    (42, 4.8), (52, -1.2)), 26, (38,), ((16, -1), (48, 1)), 4.25),
    Route("summit", ((0, 0), (2, 0), (10, 4.8), (18, 4.8), (28, -1.2),
                     (32, -1.2), (38, -4.8), (48, -4.8), (60, 2.4)),
          30, (14, 44), ((24, 1), (54, -1)), 4.65),
)
