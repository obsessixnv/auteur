"""The Sealer. Close-fitting green cloth under an apron in oiled yellow canvas.
Each half of the apron takes its weight from the nearest knee in a long step.
"""
from math import cos, pi, sin
from random import Random

from .cut import angles, lin, mix, pair, pulse, smooth
from .palette import GLOVE, MILK, WHEAT, dash, leaf, nail, stroke


MOSS = dict(name="cloth", colour=(39, 92, 76), weft=(32, 63, 54), weave="herringbone", fade=.19,
            wrinkle=.74, rough=.78, grime=.75, relief=.91, fuzz=.65,
            damp=dict(level=.59, depth=.34, amount=.67, sky=.26))
PINE = dict(MOSS, colour=(24, 55, 47), weft=(23, 43, 41), rough=.83)
JUTE = dict(MOSS, colour=(84, 112, 86), weft=(52, 91, 67), weave="twill", rough=.73)
QUILT = dict(PINE, name="quilt", thread=(104, 112, 78), channel=.031, puff=.0041)
TOBACCO = dict(name="leather", colour=(121, 77, 34), raw=(174, 124, 71), rough=.49, wear=.57)
CANVAS = dict(name="paint", ground=dict(MOSS, colour=(148, 107, 54), weft=(89, 65, 41), rough=.71),
              colour=(192, 131, 54), rough=.495, chip=.244, soil=.51, dirt=(62, 49, 31))
CUIR = dict(TOBACCO, colour=(65, 49, 31), raw=(117, 90, 54), rough=.54, crease=.72)
CERISE = dict(name="plain", colour=(156, 41, 21), rough=.34, metal=.08, vary=.33)
CORD = dict(name="plain", colour=(172, 159, 107), second=(104, 92, 48), twist=.0047, lay=.5)
THREAD = (212, 181, 108)
PATINA = dict(name="metal", tint=(176, 117, 51), rough=.44, wear=.67, film=.82,
              patina=dict(bloom=(74, 112, 92), deep=(56, 65, 48), amount=.56))


def sap(c, seed, amount=1., *, soot=True):
    """Warm wax spots in the cloth and finger-length smears by the handle."""
    r = Random(8823+seed*3)
    for k in range(round(480*c.w*c.h*amount)+1):
        radius = r.uniform(.00089, .0045)
        x, y = r.uniform(.05, .95)*c.w, r.uniform(.026, .96)*c.h
        tint = r.choice([(231, 194, 112), (185, 130, 49), (102, 56, 22), (242, 204, 120)])
        c.mark("blot", x=x, y=y, r=radius, run=r.uniform(.6, 2.1), colour=tint,
               opacity=r.uniform(.29, .83), h=.00053, rough=.37, metal=0)
        if k%4==0:
            c.mark("blot", x=x+.0022, y=y-.008, r=.00231, run=r.uniform(2, 5.1),
                   colour=tint, opacity=.71, h=.00043, rough=.315, metal=.07)
        if k%8==0 and soot:
            c.mark("blot", x=x+.006, y=y-.019, r=.0089, run=r.uniform(1, 2.3),
                   colour=(53, 35, 23), opacity=.47, hard=.23, rough=.7, metal=0)
    return c


def trunk(b):
    def weight(p):
        y = p[1]
        if y<194:
            return pair(0, 1, smooth(y, 42, 158))
        return pair(1, 2, smooth(y, 201, 333))
    body = b.seam(0, weight)
    profile = [(-84, 104, 89), (-59, 132, 103), (-26, 161, 116), (16, 169, 123),
             (53, 167, 119), (104, 146, 101), (161, 128, 95), (208, 129, 98),
             (257, 141, 104), (296, 152, 116), (338, 157, 129), (372, 162, 136),
             (408, 164, 132), (450, 170, 113), (485, 185, 101), (510, 177, 93),
             (531, 147, 81), (544, 94, 71)]
    def cut(p, a, t):
        x, y, z = p
        v = .023*sin(15*a+1.6*t)+.014*cos(8*a+7*t)
        pocket = pulse(y, 256, 322, 369, 425)*max(0, cos(a))**2
        back = 12*pulse(y, 281, 390, 447, 492)*max(0, -cos(a))**2
        return x*(1+v), y+5.4*sin(4*a+5*t), z*(1+v)-7.7*pocket+back
    blouse = body.loft(MOSS, profile, 32, warp=cut, caps="lh", density=1.09)
    blouse.zone(QUILT, v0=.725, v1=1)
    for a in [.19, .33, .406, .594, .67, .81]:
        stroke(blouse, [(a, .11), (a-.023, .46), (a, .71), (a+.019, .97)], 2.1,
               (87, 100, 67), smooth=15, depth=.00068)
    neck = b.seam(2, lambda p:pair(2, 3, smooth(p[1], 146, 295)))
    neck.loft(PINE, [(73, 99, 77), (137, 85, 81), (193, 74, 73), (211, 67, 72, 0, -8),
                    (227, 72, 74, 0, -9), (267, 74, 73, 0, -12), (305, 70, 72, 0, -12)],
              18, density=1.16)
    return body


def limb(b, side):
    upper = 4 if side<0 else 7
    thigh = 10 if side<0 else 13
    def weighting(p):
        x, y, z = p
        if y>-144:
            return pair(upper, 2, smooth(y, -79, 64)*(.18+.45*smooth(x*side, 10, -49)))
        if y<-556:
            return pair(upper+1, upper+2, .36*smooth(y, -578, -662))
        return pair(upper, upper+1, smooth(y, -267, -371))
    sleeve = b.seam(upper, weighting)
    shape = [(-650, 25, 26), (-607, 35, 31), (-578, 36, 35), (-542, 37, 36), (-496, 43, 39),
           (-464, 47, 44), (-417, 52, 48), (-389, 55, 52), (-361, 57, 51), (-341, 57, 53),
           (-326, 53, 51), (-310, 54, 49), (-294, 57, 51), (-262, 59, 57), (-243, 65, 67),
           (-220, 72, 75), (-178, 79, 86), (-122, 82, 89), (-70, 83, 86), (-34, 79, 81),
           (-4, 71, 71), (22, 68, 66), (49, 47, 54, -11*side), (63, 21, 34, -23*side)]
    def crease(p, a, t):
        x, y, z = p
        d = (.016+.039*pulse(t, .43, .69, .88, 1.))*sin(8*a+3.1*t)
        return x*(1+d), y+6.1*cos(3*a+9*t), z*(1+d)
    wool = sleeve.loft(MOSS, shape, 22, warp=crease, caps="lh", density=1.05)
    wool.zone(QUILT, v0=0, v1=wool.vs[8], h=.00089)
    wool.zone(JUTE, v0=wool.vs[14], v1=wool.vs[20], h=.00038)
    for a in wool.vs[14:16]:
        stroke(wool, [(0, a), (1, a)], 2.4, THREAD, dash=.006)
    def legs(p):
        x, y, z = p
        if y>-236:
            return pair(thigh, 0, smooth(y, -225, 74))
        if y<-712:
            return pair(thigh+1, thigh+2, smooth(y, -789, -911))
        return pair(thigh, thigh+1, smooth(y, -386, -493))
    leg = b.seam(thigh, legs)
    tube = [(-911, 44, 55, 0, -13), (-889, 47, 57, 0, -7), (-846, 44, 47),
          (-811, 43, 46), (-752, 42, 45), (-684, 49, 49), (-624, 53, 57, 0, 9),
          (-591, 56, 62, 0, 12), (-559, 58, 62, 0, 13), (-531, 56, 60, 0, 8),
          (-491, 55, 55), (-472, 57, 56), (-439, 63, 62), (-412, 61, 61), (-381, 63, 65),
          (-333, 68, 71), (-275, 74, 76), (-224, 74, 78), (-167, 65, 68), (-107, 70, 72),
          (-69, 74, 76), (-9, 76, 83), (27, 72, 89)]
    hose = leg.loft(PINE, tube, 19, caps="lh", density=.81)
    hose.zone(QUILT, v0=.392, v1=.617, h=.0011)
    # The heel of the palm bears against a slightly compressible pad.
    # Its centre remains with the hand through a long roll of the shaft.
    def pad(p):
        return pair(upper+2, 17 if side<0 else 16, .094*smooth(p[0], -47, -21))
    palm = b.seam(upper+2, pad)
    palm.loft(GLOVE, [(-37, 16, 19, -22), (-26, 19, 23, -23), (1, 20, 24, -24),
                     (28, 19, 24, -22), (39, 15, 16, -21)], 12, caps="lh", density=.77)


def bib(body):
    # The apron clears the breathing room at the breast. The dark reverse
    # follows the same weighted chart to keep the rolled edges closed.
    rows = []
    for y, r, d, w in [(72, 174, 128, .83), (132, 149, 116, .79), (192, 145, 111, .73),
                    (249, 154, 121, .67), (297, 166, 135, .67), (338, 173, 149, .72),
                    (370, 178, 155, .73), (405, 178, 151, .71), (443, 185, 135, .63),
                    (465, 185, 128, .59)]:
        row = []
        for t in lin(23):
            a = mix(-w, w, t)
            wave = 2.2*sin(17*a+.017*y)+2.71*cos(8*a-.013*y)
            row.append((r*sin(a), y+6*cos(pi*t*2), -d*cos(a)-wave-3))
        rows.append(row)
    plate = body.sheet(rows, CANVAS, flip=True, free="u0 u1 v1", density=1.38)
    body.lining(plate, CUIR)
    dash(plate, "u", 4.1, pitch=5.1)
    dash(plate, "v", 5.2, pitch=5.7)
    sap(plate, 24, 1.26)
    for v in [.22, .88]:
        stroke(plate, [(0, v), (1, v)], 4.3, (122, 77, 38), depth=-.00034, opacity=.73)
        stroke(plate, [(0, v+.016), (1, v+.016)], 1.26, MILK, dash=.0058)
    for side in (-1, 1):
        x = .104 if side<0 else .896
        nail(plate, x, .81, r=5.8)
        nail(plate, x, .95, r=7.1)
    # A press mark repeated from the iron punch on her belt.
    contour = [plate.xy(.5+.257*sin(a), .619+.161*cos(a)) for a in angles(31)]
    plate.mark("line", pts=contour, width=.0048, colour=(73, 53, 27), depth=-.00126)
    plate.mark("line", pts=contour, width=.0014, colour=(219, 166, 82), depth=.00028)
    for side in (-1, 1):
        x = .12*side
        border, _ = leaf(plate.xy(.5, .546), plate.xy(.5+x, .697), .032)
        plate.mark("poly", pts=border, colour=(74, 67, 43), rough=.55, metal=.19, opacity=.87)
    stroke(plate, [(.5, .51), (.5, .697)], 3.8, (82, 56, 26), depth=-.0016)
    return plate


def panels(b, side):
    thigh = 10 if side<0 else 13
    def hold(p):
        x, y, z = p
        t = smooth(y, 71, -301)*(.86+.14*smooth(abs(x), 7, 56))
        roll = (.61 if front else .21)*smooth(y, -243, -451)
        return [(0, 1-t), (thigh, t*(1-roll)), (thigh+1, t*roll)]
    f = b.seam(0, hold)
    radius = [(-428, 214, 129), (-416, 213, 128), (-391, 212, 129), (-354, 212, 131),
            (-299, 211, 137), (-245, 209, 143), (-182, 209, 151), (-119, 204, 154),
            (-68, 198, 150), (-29, 192, 146), (27, 183, 139), (65, 165, 116), (89, 150, 108)]
    back = [(-368, 226, 137), (-354, 224, 137), (-313, 222, 138), (-266, 219, 142),
          (-212, 213, 157), (-143, 205, 149), (-84, 198, 147), (-45, 189, 144),
          (2, 183, 138), (47, 171, 126), (88, 143, 108)]
    for front, table in [(False, back), (True, radius)]:
        rows = []
        for y, w, d in table:
            row = []
            for g in lin(22):
                t = g if side>0 else 1-g
                hanging = smooth(y, 32, -410)
                if front:
                    a = mix(.018+.096*hanging, 1.151+.029*sin(.011*y+side), t)*side
                else:
                    a = mix(1.015, pi-.16*hanging, t)*side
                wave = (6+12*hanging)*(.42*sin(a*12+.004*y)+.35*sin(a*19+.007*y)+.18*cos(9*a-.021*y))
                ease = pulse(y, -380, -207, 0, 119)
                x = (w+wave+ease*24)*sin(a)
                z = -(d+wave+ease*8)*cos(a)
                if front:
                    z-=10+8*hanging+6*cos(3.1*t)*hanging+9*ease*smooth(t, .31, .89)
                y0 = y+hanging*(18*sin(a*3+side)+13*cos(a*7)+16*side)
                row.append((x, y0, z))
            rows.append(row)
        apron = f.sheet(rows, CANVAS if front else MOSS, flip=True, free="v0 u0 u1",
                      density=1.43 if front else 1.15)
        f.lining(apron, CUIR if front else PINE, density=.64)
        apron.zone(CUIR if front else JUTE, v1=.066, h=.0018)
        for u in [.016, .984]:
            stroke(apron, [(u, 0), (u, 1)], 3.2, (64, 49, 32), depth=.00065)
            stroke(apron, [(u+.011, 0), (u+.011, 1)], 1.6, THREAD, dash=.0061)
        for v in (.024, .053, .088):
            stroke(apron, [(0, v), (1, v)], 1.6, THREAD, dash=.0057, proud=.00039)
        if front:
            sap(apron, 33+side, 1.28)
            for k in range(24):
                u = (k+.5)/24
                h = .06+.031*sin(k*7.82)
                apron.mark("blot", x=u*apron.w, y=h*apron.h, r=.014,
                           colour=(60, 42, 31), opacity=.53, run=3.12)
            for k in range(4):
                nail(apron, (.147+.18*k) if side>0 else (.853-.18*k), .119, 4.15, colour=WHEAT)


def sewing(b):
    body = trunk(b)
    bib(body)
    for side in (-1, 1):
        limb(b, side)
        panels(b, side)


def ensemble(b):
    from . import apiary, bill, seals
    sewing(b)
    apiary.crown(b)
    seals.harness(b)
    for side in (-1, 1):
        seals.sleeves(b, side)
        seals.gloves(b, side)
        seals.gaiters(b, side)
    bill.cutter(b)
