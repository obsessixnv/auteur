"""Mara, a packer on the mountain railway. Run this file to remake the glTF."""
from math import copysign, cos, sin, tau
from pathlib import Path
from loom import Cloth, origin

ROOT = Path(__file__).resolve().parent

# UV rectangles reserve a gutter around each panel. In the first seven
# rectangles, horizontal is azimuth and vertical is height in metres.
ATLAS = {
    "face": (0, 0, 600, 188, 1.497, 1.711),
    "hat": (0, 188, 600, 344, 1.711, 1.933),
    "shell": (0, 344, 600, 654, .94, 1.47),
    "arm": (0, 654, 300, 1024, .754, 1.450),
    "leg": (300, 654, 600, 1024, 0, .94),
    "scarf": (600, 356, 1024, 448, 1.47, 1.537),
    "web": (600, 448, 1024, 586, 0., 1.),
    "bag": (600, 0, 1024, 356, 0., 1.),
    "sole": (600, 586, 760, 706, 0., 1.),
    "mitt": (760, 586, 888, 706, 0., 1.),
    "pom": (888, 586, 1024, 706, 0., 1.),
}
SIZE = 1024
PAD = 7


def uv(panel, u, h):
    x, y, w, t, lo, hi = ATLAS[panel]
    assert 0 <= u <= 1 and lo <= h <= hi, (panel, u, h)
    return ((x+PAD+u*(w-x-2*PAD))/SIZE,
            (y+PAD+(hi-h)/(hi-lo)*(t-y-2*PAD))/SIZE)


def curve(value, exponent):
    return copysign(abs(value)**exponent, value)


def rounded(i, count, exponent):
    a = tau*i/count
    return curve(sin(a), exponent), curve(cos(a), exponent)


def seam(s, panel, lo, low, hi, high, skip=()):
    # Azimuth starts at the centre front. The UV cut is down the back.
    n = len(lo)
    assert len(hi) in (n, 2*n)
    for i in range(-n//2, n//2):
        if i % n in skip:
            continue
        a, b = .5+i/n, .5+(i+1)/n
        t0, t1, t2, t3 = uv(panel, a, low), uv(panel, b, low), uv(panel, b, high), uv(panel, a, high)
        l, r = lo[i], lo[i+1]
        if len(hi) == n:
            s.patch((l, r, hi[i+1], hi[i]), (t0, t1, t2, t3))
        else:
            c, d, e = hi[2*i], hi[2*i+1], hi[2*i+2]
            mid = uv(panel, (a+b)/2, high)
            s.patch((l, r, d), (t0, t1, mid))
            s.patch((r, e, d), (t1, t2, mid))
            s.patch((l, d, c), (t0, mid, t3))


def cap(s, panel, ring, top, blend):
    n = len(ring)
    centre = s.stitch(tuple(sum(p)/n for p in zip(*(s.points[i] for i in ring))), blend)
    def tex(i):
        x, z = rounded(i, n, 1)
        return uv(panel, .5+.49*x, .5+.49*z)
    for k in range(n):
        i, j = k, (k+1)%n
        if not top:
            i, j = j, i
        s.patch((ring[i], ring[j], centre), (tex(i), tex(j), uv(panel, .5, .5)))


def boot(s, leg, prev):
    x = origin(leg)[0]
    h = .94
    shin, foot = leg+1, leg+2
    for y, z, w, r, weight in [
            (.871, .000, .092, .106, (2, leg, .71)),
            (.830, .000, .094, .107, (2, leg, .89)),
            (.780, .000, .090, .102, leg),
            (.636, .004, .073, .082, leg),
            (.608, .009, .075, .088, leg),
            (.583, .009, .073, .086, (leg, shin, .06)),
            (.543, .012, .075, .091, (leg, shin, .17)),
            (.490, .014, .077, .089, (leg, shin, .49)),
            (.441, .009, .074, .089, (leg, shin, .81)),
            (.386, .001, .071, .079, shin),
            (.321,-.004, .073, .079, shin),
            (.264,-.003, .064, .074, shin),
            (.239, .000, .069, .077, shin),
            (.222, .000, .061, .070, shin),
            (.205, .000, .073, .086, shin),
            (.170, .000, .073, .087, shin),
            (.155, .000, .068, .081, (shin, foot, .07)),
            (.116, .003, .069, .090, (shin, foot, .31)),
            (.091, .009, .073, .105, (shin, foot, .61)),
            (.074, .022, .073, .135, (shin, foot, .93)),
            (.052, .017, .077, .150, foot),
            (.032, .012, .077, .151, foot),
            (.024, .012, .078, .152, foot),
            (.016, .012, .078, .152, foot),
            (.000, .009, .072, .143, foot)]:
        row = []
        for i in range(16):
            u, v = rounded(i, 16, .64 if y <= .074 else .88)
            # Round off the toe with a slight rise through the laces.
            toe = .018*max(v, 0)**2 if y in (.074,.091) else 0
            row.append(s.stitch((x+u*w, y-toe, z+v*r), weight))
        seam(s, 'leg', row, y, prev, h)
        prev, h = row, y
    cap(s, 'sole', prev, False, foot)


def arm(s, arm_bone, hole):
    # The upper ring is a diagonal section of the shoulder cap. Each
    # successive loop swings to horizontal on its way to the elbow.
    x = origin(arm_bone)[0]
    sign = copysign(1, x)
    prev, h = hole, 1.45
    a, b = arm_bone, arm_bone+1
    for y, dx, w, r, tilt, weight in [
            (1.336, -.051, .038, .103, .106, (0,a,.32)),
            (1.331, -.031, .057, .108, .084, (0,a,.56)),
            (1.315, -.010, .077, .105, .063, (0,a,.79)),
            (1.300, -.003, .083, .098, .043, (0,a,.95)),
            (1.281, .000, .087, .094, .017, a),
            (1.263, .000, .084, .092, .000, a),
            (1.239, .002, .086, .095, .000, a),
            (1.178, .004, .081, .090, .000, (a,b,.05)),
            (1.153, .004, .079, .083, .000, (a,b,.11)),
            (1.105, .004, .075, .081, .000, (a,b,.53)),
            (1.047, .004, .081, .086, .000, (a,b,.88)),
            (1.014, .004, .076, .081, .000, b),
            (.945, .002, .069, .079, .000, b),
            (.930, .002, .075, .082, .000, b),
            (.912, .002, .068, .076, .000, b),
            (.897, .000, .060, .065, .000, b),
            (.883, .000, .064, .067, .000, b),
            (.866, .000, .069, .071, .000, b),
            (.846, .001, .072, .077, .000, b),
            (.829, .001, .074, .081, .000, b),
            (.812, .001, .073, .081, .000, b),
            (.794, .000, .066, .078, .000, b),
            (.768, -.003, .055, .061, .000, b),
            (.754, -.004, .029, .035, .000, b)]:
        row = []
        for i in range(16):
            u, v = rounded(i, 16, .89)
            thumb = max(0, 1-((y-.839)/.038)**2)*max(0,v-.60)*.072
            row.append(s.stitch((x+sign*dx+u*w, y+sign*u*tilt, v*r+thumb), weight))
        seam(s, 'arm', row, y, prev, h)
        prev, h = row, y
    cap(s, 'mitt', prev, False, b)


def pack(s, edge):
    # Wrap the daypack around the rear cutout. At each depth the first
    # six spans run along the lower edge from positive to negative X.
    corners = [(3-i,-3) for i in range(6)] + [(-3,i-3) for i in range(6)]
    corners += [(i-3,3) for i in range(6)] + [(3,3-i) for i in range(6)]
    prev, depth = edge, 0.
    for z, width, half, t in [
            (-.163, .155, .159, .20),
            (-.192, .173, .183, .29),
            (-.222, .174, .185, .36),
            (-.260, .170, .184, .51),
            (-.278, .175, .189, .55),
            (-.295, .174, .189, .61),
            (-.317, .158, .175, .68),
            (-.321, .149, .162, .73),
            (-.344, .145, .153, .85),
            (-.355, .134, .142, 1.)]:
        rim = []
        for i, j in corners:
            # At the lid the top protrudes a little further than the base.
            mul = .902 if abs(i*j)==9 else 1.
            rim.append(s.stitch((mul*width*i/3,1.281+mul*half*j/3,z-.007*j/3),0))
        seam(s,'web',prev,depth,rim,t)
        prev, depth = rim, t
    matrix = dict(zip(corners,prev))
    for j in range(-2,3):
        for i in range(-2,3):
            p = (.134*i/3, 1.281+.142*j/3, -.362-.007*j/3)
            matrix[i,j] = s.stitch(p,0)
    for j in range(-3,3):
        for i in range(3,-3,-1):
            ids = [(i,j),(i-1,j),(i-1,j+1),(i,j+1)]
            s.patch([matrix[p] for p in ids], [uv('bag',.5-u/6,.5+v/6) for u, v in ids])


def head(s, prev):
    # A roll of wool, then cheeks and an inset eye line under the goggle
    # rim. Increase ring resolution at the bridge of the nose.
    panel, h = 'scarf', 1.47
    for y, z, w, r, weight in [
            (1.480,  .000, .163, .155, (0,1,.20)),
            (1.498,  .000, .169, .157, (0,1,.34)),
            (1.507,  .000, .154, .143, (0,1,.48)),
            (1.520,  .000, .159, .150, (0,1,.62)),
            (1.537,  .000, .144, .136, (0,1,.80)),
            (1.542,  .002, .113, .125, (0,1,.93)),
            (1.555,  .012, .126, .141, 1),
            (1.576,  .012, .148, .155, 1),
            (1.591,  .012, .155, .159, 1),
            (1.602,  .012, .158, .162, 1),
            (1.612,  .011, .160, .163, 1),
            (1.620,  .011, .171, .180, 1),
            (1.632,  .011, .173, .184, 1),
            (1.659,  .008, .176, .188, 1),
            (1.687,  .006, .174, .184, 1),
            (1.695,  .004, .170, .169, 1),
            (1.711,  .002, .165, .165, 1)]:
        n = 48 if y >= 1.542 else 24
        row = []
        for i in range(n):
            u,v = rounded(i,n,.91)
            a = tau*min(i,n-i)/n
            nose = max(0., 1-abs(y-1.602)/.022)*max(0.,1-a/.257)
            lens = max(0.,1-abs(y-1.616)/.026)*max(0.,1-a/.317)
            ears = max(0.,1-abs(y-1.620)/.05)*max(0.,1-abs(a-tau/4)/.28)
            row.append(s.stitch((u*(w+.025*ears),y+.016*lens,z+r*v+.032*nose), weight))
        seam(s,panel,prev,h,row,y)
        prev,h = row,y
        if y == 1.537:
            panel = 'face'
    for y, w, r, lean in [
            (1.720,.186,.188, .000), (1.731,.192,.192, .000),
            (1.775,.190,.191, .000), (1.786,.182,.180,-.001),
            (1.790,.170,.165,-.004), (1.807,.167,.162,-.010),
            (1.833,.149,.143,-.019), (1.852,.123,.119,-.027),
            (1.867,.082,.080,-.035), (1.874,.024,.024,-.041),
            (1.882,.045,.045,-.045), (1.902,.051,.049,-.045),
            (1.921,.040,.038,-.045), (1.933,.021,.022,-.045)]:
        row=[]
        for i in range(48):
            u,v = rounded(i,48,1.)
            fuzz = 1+.08*sin(i*7.5+y*452) if y>1.874 else 1
            row.append(s.stitch((w*fuzz*u-lean*.55,y,r*fuzz*v+lean),1))
        seam(s,'hat',prev,h,row,y)
        prev,h = row,y
    cap(s,'pom',prev,True,1)


def tailor():
    s = Cloth()
    chest = []
    levels = [
        (.940,.195,.122,2),
        (.985,.221,.130,2),
        (1.029,.217,.138,(2,0,.17)),
        (1.082,.226,.143,(2,0,.72)),
        (1.115,.230,.149,(2,0,.90)),
        (1.203,.230,.150,0),
        (1.267,.237,.157,0),
        (1.339,.243,.158,0),
        (1.404,.244,.154,0),
        (1.445,.228,.135,0),
        (1.470,.157,.147,0),
    ]
    for j,(y,w,r,t) in enumerate(levels):
        loop = []
        for i in range(24):
            u,v = rounded(i,24,.82)
            arm_hole = 5<j<9 and (4<i<8 or 16<i<20)
            back_hole = 3<j<9 and 9<i<15
            loop.append(None if arm_hole or back_hole else s.stitch((u*w,y,v*r), t))
        if j:
            skip = set()
            if 5<j<=9:
                skip.update([4,5,6,7,16,17,18,19])
            if 3<j<=9:
                skip.update(range(9,15))
            seam(s,'shell',chest[-1],levels[j-1][0],loop,y,skip)
        chest.append(loop)
    # Share a gusset between legs. Each arm shares sixteen shoulder stitches.
    hips = chest[0]
    gusset = [s.stitch((0,.893,z),2) for z in (.063,0,-.063)]
    left = [hips[0],*gusset,*hips[12:]]
    right = [*hips[:13],*reversed(gusset)]
    boot(s,3,left[-2:]+left[:-2])
    boot(s,8,right[2:]+right[:2])
    l,m,n,p,r = chest[5:10]
    arm(s,6,[n[20],m[20],*l[20:15:-1],m[16],n[16],p[16],*r[16:21],p[20]])
    arm(s,11,[n[4],p[4],*r[4:9],p[8],n[8],m[8],*l[8:3:-1],m[4]])
    edge = chest[3][9:15] + [row[15] for row in chest[3:9]]
    edge += chest[9][15:9:-1] + [row[9] for row in chest[9:3:-1]]
    pack(s, edge)
    head(s,chest[-1])
    return s


if __name__ == "__main__":
    from pigment import paint
    tailor().export(ROOT)
    paint(ROOT,ATLAS,SIZE,PAD)
