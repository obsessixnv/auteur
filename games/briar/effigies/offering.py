"""Pressed pear set in two leaves of rubbed brass. A clear bead hangs at the eye."""
from math import cos, pi, sin

from atelier.cut import Z, add, along, cross, lin, unit
from .tallow import BRASS, THREAD, aged, dewdrop, run, wax


def leaf(form, root, tip, width):
    x, y, z = root
    dx, dy, dz = tip
    scale = unit((dx, dy, dz))
    u = unit(cross(Z, scale))
    def point(a, t):
        centre = (x+t*dx, y+t*dy+8*sin(pi*t), z+t*dz)
        return add(along(centre, u, a*width*sin(pi*t)**.73), (0, 0, -6*abs(a)*sin(pi*t)))
    rows = [[point(a, t) for a in (-1, -.38, 0, .38, 1)] for t in lin(9)]
    form.sheet(rows, BRASS, flip=True)
    form.sheet(rows, BRASS)
    form.pipe(THREAD, [point(0, t) for t in lin(8)], 1.29, 5, guide=Z)


def branch(cast):
    fruit = cast.pear.turn(cast.guest.fruit)
    def dimple(p, a, t):
        x, y, z = p
        r = 1+.036*sin(5*a+2*t)+.019*cos(7*a+.86*t)
        return r*x+3*sin(pi*t), y+1.7*cos(4*a)*sin(pi*t), r*z
    pigment = wax((181, 56, 35) if cast.seat.live else (133, 75, 40), .265, uneven=.31)
    chart = fruit.loft(pigment, [(-65, 0, 0), (-70, 16, 14), (-67, 28, 27), (-57, 43, 41),
                              (-43, 51, 48), (-22, 54, 51), (-4, 49, 47), (21, 34, 34),
                              (42, 23, 22), (60, 19, 17), (68, 11, 11), (70, 0, 0)],
                      24, warp=dimple, density=1.77)
    aged(chart, 86, density=2.3, strength=.64)
    for j in range(5):
        u = (j+.47)/5
        pts = [chart.xy(u+.029*sin(pi*t*1.8), t) for t in lin(12)]
        run(chart, pts, .0023, (215, 118, 54), depth=-.00047, opacity=.53, taper=.044)
    fruit.pipe(BRASS, [(0, 62, 0, 6), (-1, 76, 0, 5.4), (5, 89, 1, 4.8), (17, 97, 1, 4.2)], n=8, steps=8)
    leaf(fruit, (-1, 77, 0), (-58, 23, 8), 14)
    leaf(fruit, (0, 79, 1), (57, -2, 8), 12.8)
    leaf(fruit, (4, 86, 1), (23, 33, -7), 9.2)
    if cast.seat.live:
        dewdrop(cast.drop, cast.guest.tear)
