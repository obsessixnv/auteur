"""Shape the stone under a wear path without resampling the painted finish."""

from .paving import use_at
from .space import unit


class WornEdge:
    """Sink the leading edge under traffic before rotating the course."""

    def __init__(self, face, lines, depth, h, d, rows):
        self.face = face
        self.stock = face.stock
        self.lines = lines
        self.depth = depth
        self.front = -.5*h
        self.run = min(.24, .62*h/rows)
        self.thickness = d

    def loss(self, x, y):
        t = 1.-(y-self.front)/self.run
        if t <= 0:
            return 0.
        t = min(1., t)
        return self.depth*t*t*(3.-2.*t)*use_at(x, y, self.lines)

    def facet(self, points, normals=None, uv=None):
        d = self.thickness
        shaped = []
        smooth = [] if normals is not None else None
        for i, (x, y, z) in enumerate(points):
            # Compress the flag toward its flat underside. All copies of
            # a point, including UV and normal seams, get one position.
            amount = self.loss(x, y)
            weight = .5+z/d
            shaped.append((x, y, z-weight*amount))
            if smooth is not None:
                if not amount:
                    smooth.append(normals[i])
                    continue
                # Inverse transpose of the local squeeze. Sample the slope
                # over a shoe contact patch, even for a very thin track.
                r = max(.016, 2*self.depth)
                dx = (self.loss(x+r, y)-self.loss(x-r, y))/(2*r)
                dy = (self.loss(x, y+r)-self.loss(x, y-r))/(2*r)
                a, b, c = normals[i]
                k = 1.-amount/d
                smooth.append(unit((k*a+weight*c*dx, k*b+weight*c*dy, c)))
        self.face.facet(shaped, normals=smooth, uv=uv)
