"""Secondary relief in the wood. Each curl and scar starts on its actual rind."""

from math import atan2, cos, pi, sin, tau

from authoring.architecture.space import add, cross, mul, sub, unit
from .carve import LAC, PIT, RAW, RIND, WOOD, orthogonal, radial, stem


def face_angle(ring):
    return atan2(ring.side[2], ring.axis[2]) / tau


def strips(yard, limb, rng, count, lo, hi, *, large=False, narrow=False):
    """Raise longitudinal strips. The thin lips pull away from the core."""
    width = rng.uniform(.016, .043)
    for k in range(count):
        a = rng.uniform(0, 1)
        start = rng.uniform(lo, hi-.14)
        end = min(hi, start + rng.uniform(.13, .52))
        angle = rng.uniform(-.041, .041)
        phase, phase_2 = rng.random(), rng.random()
        depth = rng.uniform(.048, .148) * (1 if large else .89)
        sections = max(5, int((end-start)*len(limb.skin)*.85))
        if narrow:
            sections = round(1.43*sections)
        fold = rng.uniform(.006, .018)
        mat = rng.choice((RIND, WOOD, WOOD))
        profile = ((-1,-.38), (-.36,.71), (.14,1), (.64,.47), (1,-.48))
        if narrow:
            profile = ((-1,-.38), (-.74,.36), (-.31,.84),
                       (.08,1.02), (.52,.66), (.79,.22), (1,-.48))
        grid, uv = [], []
        for i in range(sections+1):
            t = i/sections
            n = (start + (end-start)*t) * (len(limb.skin)-1)
            station = limb.stations[int(n)]
            wave = sin(phase*tau + t*8.01)
            s = (sin(t*pi) ** .68) * (.92 + .16 * wave)
            centre = a + t*angle + fold*wave
            turn = width * (.27+.82*s)
            if narrow:
                turn *= .384+.217*sin(phase*tau)**2+.108*cos(t*13.4+phase)
            row, coords = [], []
            for side, rise in profile:
                p = limb.offset(n, centre+turn*side,
                                station.radius * depth * (s*rise - (1-s)*.35))
                row.append(p)
                if narrow:
                    u = phase_2 + side*.081
                    v = phase - station.run/mat.span
                    v -= (n-int(n))*(limb.stations[int(n)+1].run-station.run)/mat.span
                else:
                    u, v = phase_2 + side*width * 2.8, phase - n/(3*mat.span)
                coords.append((u,v))
            grid.append(row)
            uv.append(coords)
        yard.patch(mat, grid, uv, 'lifted grain')


def scales(yard, limb, rng, count, lo, hi):
    """Detached tips reveal a narrow, darker bed of desiccated cambium."""
    for k in range(count):
        a, b = rng.random(), rng.uniform(lo, hi)
        i = b * (len(limb.skin)-1)
        ring = limb.stations[int(i)]
        rad = ring.radius
        reach = rng.uniform(.71, 2.77)
        width = rng.uniform(.004, .018)
        skew = rng.uniform(-.009, .009)
        phase = rng.random()
        mat = rng.choice((RIND, RIND, WOOD))
        # Near the top the pale outer layer turns back on itself, with
        # only a sharp corner still attached. Both ends of the bed sink.
        for under in (True, False):
            rows, coords = [], []
            spans = ((0,.19), (.36,.92), (.84,1), (1,.45)) if under else (
                (0,.26), (.23,.93), (.54,1), (.79,.72))
            for t, w in spans:
                row, uv = [], []
                for v in (-1, 0, 1):
                    edge = (t + .113*v*t)
                    h = .023 * sin(t*pi) - .009 if under else t*t*.14 + (1-abs(v))*.016 - .012
                    n = i + edge * reach
                    alpha = a + width*w*v + skew*t
                    row.append(limb.offset(n, alpha, h*rad))
                    uv.append((phase + .043*v, .53*phase - edge*.26))
                rows.append(row)
                coords.append(uv)
            yard.patch(RAW if under else mat, rows, coords, 'scale', both=not under)


def graft(yard, limb, height, angle, width, reach, *, along=False):
    """A hollow scion socket. Locate by height on the bole, or by run on
    a bent limb. A new shoot can start just inside the dark cut surface."""
    rings = limb.stations
    def station(k):
        return rings[k].run if along else rings[k].p[1]
    i = min(range(len(rings)), key=lambda k: abs(station(k)-height))
    base = face_angle(rings[i]) + angle
    r = rings[i].radius
    span = 2*reach/(station(i+1)-station(i-1))
    sides = 26 if yard.draft else 42
    def wall(mat, profile):
        rows, coords = [], []
        for scale, depth in profile:
            row, uv = [], []
            for j in range(sides):
                a = tau*j/sides
                w = 1 + .048*cos(3*a) + .062*sin(5*a) + .041*sin(13*a) + .026*cos(16*a)
                t = i + span*scale*(sin(a) - .18*cos(a)) * w
                u = base + width*scale*cos(a)*w - .017*scale*sin(a)
                d = depth*r*(.84 + .31*sin(a) + .12*cos(5*a) + .08*sin(11*a))
                row.append(limb.offset(t, u, d))
                if mat == PIT:
                    # Preserve the grain through the blind end of the socket.
                    uv.append((scale*cos(a), -scale*sin(a)))
                else:
                    uv.append((.19 + j*2/sides, .46*scale))
            uv.append(uv[0] if mat == PIT else (uv[0][0]+2, uv[0][1]))
            rows.append(row)
            coords.append(uv)
        yard.patch(mat, rows, coords, 'graft wound', wrap=True)
        if mat == PIT:
            p = yard.point(limb.offset(i,base,.084*r))
            for j in range(sides):
                a, b = [yard.point(row[k%sides]) for k in (j,j+1)]
                normal = unit(cross(sub(a,p),sub(b,p)))
                tex = ((0,0), uv[j], uv[j+1])
                yard.face(mat, (p,a,b), (normal,)*3, tex, 'graft wound')
    wall(WOOD, [(1.31,-.132), (1.13,.052), (1.04,.086), (.92,.071),
                (.827,.173), (.753,.195), (.67,.169), (.615,.132)])
    wall(RAW, [(.615,.132), (.576,.109), (.529,.099)])
    wall(PIT, [(.529,.099), (.39,.091), (.27,.085), (.19,.08), (.086,.079)])
    seat = limb.offset(i,base,.033*r)
    limb.wounds.append((i, base, span, width))
    return seat, rings[i].spoke(tau*base)


def wax(yard, limb, rng, height, angle, scale=1):
    """Thin coats of red sealing wax with a few round-ended rivulets."""
    rings = limb.stations
    t = min(range(len(rings)), key=lambda k: abs(rings[k].p[1]-height))
    centre = face_angle(rings[t]) + angle
    pitch = rings[t].p[1]-rings[t-1].p[1]
    for j in range(8):
        offset = rng.uniform(-.028,.028)*scale
        length = rng.uniform(.095, .63) * scale
        width = rng.uniform(.008, .034)*scale
        path = []
        for s, w in [(0,.38), (.144,1.1), (.44,.79), (.78,.41), (.92,.69), (1,.076)]:
            n = t - length*s/pitch
            u = centre + offset + .0013 * sin(7*s+j)
            p = limb.offset(n, u, width * (-.45 if s==0 else .44))
            path.append((*p, width*w))
        stem(yard, path, 6, LAC, 'wax', phase=rng.random(), cap=True)


def splinter(yard, limb, rng, u, theta, reach):
    """A snapped bough. Thin spears of lighter wood surround the exposed core."""
    ring = limb.stations[round(u*(len(limb.stations)-1))]
    a = ring.spoke(theta)
    b = unit(add(a, mul(ring.tangent, rng.uniform(.22, 1.31))))
    p = add(ring.p, mul(a, .55*ring.radius))
    q = add(ring.p, mul(a, ring.radius))
    end = add(q, mul(b, reach))
    radius = min(ring.radius*.35, .39*reach)
    r = add(q, mul(b, reach*.76))
    stem(yard, [(*p,radius*.62), (*q,radius*1.16),
                (*r,radius*.71),(*end,radius*.47)], 9, RIND,
         'break', phase=rng.random(), flutes=1.6, cap=True)
    axis = orthogonal(b)
    for j in range(5):
        d = radial(axis, cross(b,axis), j*tau/5)
        root = add(r, mul(d, radius*.32))
        knee = add(end, mul(d, radius*.56))
        tip = add(knee, mul(add(b,mul(d,.26)), rng.uniform(.19,.62)*reach))
        stem(yard, [(*root, radius*.38), (*knee, radius*.23),(*tip,radius*.038)],
             4, RAW if j%2 else WOOD, 'splinter', phase=rng.random())
