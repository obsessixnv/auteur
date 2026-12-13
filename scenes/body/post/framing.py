"""Check First Lift from tick zero through 660 on the 640 by 360 logical screen.

Run python3 -B scenes/body/post/framing.py FILE.trace on an eng film
or run --trace file. These bounds test framing, not occlusion by objects.
"""
import csv
from itertools import product
from math import acos, hypot, isfinite, radians, tan
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LAST = 660
# Conservative boxes around the helmet, soles and right glove in the local
# coordinate systems of their moving bodies. See render/src/skin/suit.rs.
HELMET = list(product((-.185,.185), (-.125,.177), (-.17,.212)))
BOOT = list(product((-.076,.076), (-.045,.019), (-.14,.165)))
GLOVE = list(product((-.07,.07), (-.171,-.08), (-.076,.076)))


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def scale(a, k):
    return tuple(x*k for x in a)


def unit(a):
    return scale(a, 1/hypot(*a))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a[:3]
    u, v, w = b[:3]
    return (y*w-z*v, z*u-x*w, x*v-y*u)


def rotate(q, vector):
    t = scale(cross(q, vector), 2)
    return add(vector, add(scale(t, q[3]), cross(q, t)))


def camera(view):
    eye = view[1:4]
    forward = unit(add(view[4:7], scale(eye, -1)))
    right = unit(cross(forward, (0, 1, 0)))
    up = cross(right, forward)
    focal = 180/tan(radians(view[7]/2))

    def project(p):
        ray = add(p, scale(eye, -1))
        depth = dot(ray, forward)
        if depth <= 0:
            raise ValueError('Subject went behind the camera')
        return 320+dot(ray, right)*focal/depth, 180-dot(ray, up)*focal/depth

    return project


def numbers(field):
    values = list(map(float, field.split()))
    if not all(map(isfinite, values)):
        raise ValueError('Non-finite trace value')
    return values


def check(path):
    with open(path, newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    if len(rows) != LAST+1:
        raise ValueError(f'Expected {LAST+1} frames, got {len(rows)}')
    timeline = (HERE/'intro.timeline').read_text().splitlines()
    look, = [line.split() for line in timeline if line.startswith('look_at ')]
    aim = tuple(map(float, look[4:]))
    helmet, boots, glove, wrist, gaze = [], [], [], [], []

    for tick, row in enumerate(rows):
        if int(row['tick']) != tick:
            raise ValueError(f'Expected frame {tick}')
        view = numbers(row['view'])
        project = camera(view)
        parts = numbers(row['bodies'])
        bodies = {int(parts[i]): (parts[i+1:i+4], parts[i+4:i+8])
                  for i in range(0, len(parts), 8)}

        def point(body, local):
            position, rotation = bodies[body]
            return add(position, rotate(rotation, local))

        def margin(body, corners):
            # One line of dialogue occupies y=308..337. Require clearance
            # from that entire strip, even outside the text's actual width.
            floor = 308 if row['subtitle'] else 360
            pixels = (project(point(body, p)) for p in corners)
            return min(min(x, 640-x, y, floor-y) for x, y in pixels)

        helmet.append((margin(11, HELMET), tick))
        if view[0] in (91, 92, 93) and row['subtitle']:
            boots.append((min(margin(i, BOOT) for i in (22, 32)), tick))

        head, rotation = bodies[11]
        palm = point(34, (0, -.17, 0))
        if view[0] == 96 and palm[1] > head[1]:
            glove.append((margin(34, GLOVE), tick))
            wrist.append(project(palm)[0] - project(head)[0])

        # Allow two thirds of a second to lift the chin. Compare the
        # actual forward ray of the visor to the gondola in three axes.
        if int(look[1])+40 <= tick < int(look[2]):
            ray = unit(add(aim, scale(head, -1)))
            face = unit(rotate(rotation, (0, 0, 1)))
            gaze.append((acos(max(-1, min(1, dot(ray, face)))), tick))

    for name, readings, count, limit in [('helmet', helmet, LAST+1, 8),
                                         ('boots under dialogue', boots, 200, 5),
                                         ('raised glove', glove, 60, 10)]:
        if len(readings) < count:
            raise ValueError(f'Insufficient samples for {name}')
        gap, tick = min(readings)
        print(f'{name}   {gap:.2f} px minimum at tick {tick}, {len(readings)} samples')
        if gap < limit:
            raise ValueError(f'Need {limit} px for {name}')

    # Ignore the approach and withdrawal. Count strokes only between
    # actual reversals. Reaching up sweeps wider than the wave itself,
    # so measure the length of each stroke from its own turning point.
    span = max(wrist)-min(wrist)
    turns = [b for a, b, c in zip(wrist, wrist[1:], wrist[2:]) if (b-a)*(c-b) < 0]
    strokes = [abs(a-b) for a, b in zip(turns, turns[1:]) if abs(a-b) >= span/2]
    print(f'wrist   {span:.2f} px of lateral travel, {len(strokes)} full strokes')
    if span < 55 or len(strokes) < 4:
        raise ValueError('Need two waves with four strokes of at least half the total span')
    # Count completed crossings between the outer quarters. The motion
    # must come from the wrist relative to the head during the fixed shot.
    lo, hi = min(wrist), max(wrist)
    span = hi-lo
    strokes = []
    for x in wrist:
        edge = -1 if x < lo+.25*span else 1 if x > hi-.25*span else 0
        if edge and (not strokes or edge != strokes[-1]):
            strokes.append(edge)
    print(f'wrist   {span:.2f} px of lateral travel, {len(strokes)-1} crossings')
    if span < 55 or len(strokes)-1 < 4:
        raise ValueError('Need two complete waves with 55 px travel')
    if len(gaze) < 180:
        raise ValueError('Need at least three seconds of gaze')
    error, tick = max(gaze)
    print(f'gaze   {error:.5f} rad maximum error at tick {tick}, {len(gaze)} samples')
    if error > .05:
        raise ValueError('Gaze missed the cabin by over 0.05 radians')


if __name__ == '__main__':
    check(sys.argv[1])
