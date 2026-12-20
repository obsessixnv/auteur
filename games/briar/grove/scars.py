"""Old grafts reopened by the weight of the fruiting wood."""

from bisect import bisect_right
from math import cos, exp, pi, sin, tau
from random import Random

from authoring.architecture.space import add, mul, seed_for
from .carve import PIT, RAW, RIND, WOOD, stem
from .elder import ARM, BLEACHED, SERE
from .shell import face_angle


# Runs measured from the foot of the branch. Each scar winds from one
# face to the next. The deepest splits occur where the arm turns up.
CUTS = {
    'heart': ((9.78, 13.79, .019, .123, .369),
              (14.84, 18.21, -.154, -.026, .337),
              (16.15, 20.86, .427, .603, .245),
              (9.94, 15.36, .494, .437, .431)),
    'stair': ((2.67, 6.24, .132, -.041, .319),
              (4.043, 7.409, -.127, -.043, .193),
              (9.973, 14.781, .051, -.09, .201)),
    'crook': ((1.85, 5.93, -.144, .059, .231),),
    'reach': ((2.45, 5.841, -.128, .06, .147),),
}


def scars(yard, limb, name, seed):
    rings = limb.stations
    runs = [r.run for r in rings]

    def skin(run, turn, width, height):
        i = bisect_right(runs, run)-1
        h = (run-runs[i])/(runs[i+1]-runs[i])
        a = face_angle(rings[i])
        b = (face_angle(rings[i+1])-a+.5)%1-.5
        radius = rings[i].radius*(1-h)+rings[i+1].radius*h
        return limb.offset(i+h, a+b*h+turn+width/(tau*radius), height)

    for k, (lo, hi, a, b, breadth) in enumerate(CUTS.get(name, ())):
        rng = Random(seed_for(seed, f'split {k} {name}'))
        phase = rng.random()*tau
        wide = rng.uniform(.26,.65)
        tilt = rng.choice((-1,1))
        def place(t, x, rise):
            run = lo+(hi-lo)*t
            w = phase+run*2.1132
            # Old growth rolls in from both sides, tightly pinched at the
            # broken tip and swelling round a dead pocket a little below.
            belly = exp(-66*(t-wide)**2)
            grip = sin(pi*t)**.54
            curve = .013*sin(w)+.0038*sin(2.84*w)+.0009*cos(7.14*w)
            turn = a+(b-a)*t+curve
            width = (.367+.821*belly+.151*cos(w*2.19)+.059*sin(w*4.391))
            offset = x*breadth*(.128+grip*width)
            spring = .896+.231*sin(w+.47*x)+.116*cos(3.43*w-.095*x)
            height = breadth*(rise*grip*spring-.41*(1-grip))
            return skin(run, turn, offset, height)

        steps = round((hi-lo)*(4.21 if yard.draft else 7.85))
        cuts = [
            (SERE, ((-1.42,-.271),(-1,.227),(-.49,.182),(.296,.272),(.917,.33),(1.43,-.291))),
            (PIT, ((-.471,.081),(-.24,.314),(-.061,.274),(.1,.384),(.304,.108))),
            (WOOD if k%2 else BLEACHED,
             ((-1.73,-.37),(-1.27,.383),(-.81,.736),(-.706,.834),(-.541,.617),(-.46,.136))),
            (WOOD, ((.237,.148),(.341,.646),(.62,.885),(.83,.94), (1.176,.224),(1.516,-.293))),
        ]
        if not yard.draft:
            cuts.extend([
                (RAW, ((-.697,.323),(-.561,.763),(-.393,.492),(-.344,.134))),
                (RIND, ((.81,.658),(.973,.817),(1.27,.478),(1.316,-.136))),
            ])
        for mat, section in cuts:
            rows, coords = [], []
            if tilt == -1:
                section = [(-x, y) for x,y in reversed(section)]
            for i in range(steps+1):
                t = i/steps
                rows.append([place(t,x,rise) for x,rise in section])
                drift = .028*sin(6.141*t+phase)
                coords.append([(phase+.117*x+drift,-t*(hi-lo)/mat.span)
                               for x,rise in section])
            # A length of sprung timber bridges the small corrugations
            # beneath it. Keep the two torn tips firmly under the bark.
            for _ in range(1 if yard.draft else 3):
                inner = [[add(mul(p,.52),mul(add(a,b),.24))
                          for a,p,b in zip(prev,row,nxt)]
                         for prev,row,nxt in zip(rows,rows[1:],rows[2:])]
                rows = [rows[0],*inner,rows[-1]]
            yard.patch(mat,rows,coords,'canker')
        # A few fibres are still attached to only one bank of the cut.
        for j in range(4 if yard.draft else 9):
            t = rng.uniform(.129,.701)
            part = rng.uniform(.072,.129)
            x = tilt*rng.choice((-.63,.47,.61))
            width = breadth*rng.uniform(.031,.102)
            path = []
            for u, h, v in ((0,.012,.782),(.32,.709,1),(.61,1.08,.88),
                            (.77,1.144,.56),(1,1.264,.092)):
                p = place(t+u*part,x*(1-.66*u),h)
                path.append((*p,width*v))
            stem(yard,path,4 if yard.draft else 6,
                 RAW if j%3 else RIND,'torn fibres',phase=phase,flutes=1.27)


def shoulder(yard):
    """Broken tip of a former fork. The outside has peeled back in strips."""
    wood = [(.413,15.887,1.854,.216),(.727,16.316,2.284,.259),
            (.991,16.588,2.38,.231),(1.304,16.849,2.36,.158),
            (1.197,17.176,2.278,.14),(1.21,17.483,2.302,.104),
            (1.374,17.707,2.39,.082)]
    stem(yard,wood,8 if yard.draft else 13,ARM,'old spur',
         step=.159,flutes=1.718,twist=.744,phase=.342,cap=True)
    for j in range(6):
        a = tau*j/6
        tip = .103+.217*sin(1.71*a)**2
        d = (.086*cos(a),-.029*cos(a),.089*sin(a))
        p = add(wood[-3],mul(d,.73))
        q = add(wood[-2],mul(d,1.03))
        r = add(wood[-1],mul(d,.76))
        t = add(r, (.083+.022*cos(a),tip,.029+.043*sin(a)))
        stem(yard,[(*p,.036),(*q,.046),(*r,.031),(*t,.003)],
             5,WOOD if j%3 else RAW,'torn fibres',phase=.529*j,flutes=1.14)
    chip = [(1.025,16.481,2.379,.087),(1.119,16.568,2.566,.113),
            (1.464,16.735,2.562,.083),(1.431,17.092,2.437,.067),
            (1.597,17.382,2.365,.028),(1.549,17.621,2.416,.004)]
    stem(yard,chip,6,WOOD,'torn fibres',step=.141,flutes=1.237,phase=.771)
