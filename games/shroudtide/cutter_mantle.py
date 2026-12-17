"""One torn signal sail cut into overlapping, hinged gores."""

from math import cos, sin, pi
from cutter_shape import CUT_Z, cut_sum


# Width and length of a course of each gore. The middle point survives
# nearly to the boot tops. The other two were cut away by a deck cable.
CUT_CLOTH = ((.176,.192),(.199,.237),(.118,.161))


def cut_yoke(s):
    """Pleats radiate from the neck across the wet left shoulder."""
    layers = []
    for j in range(13):
        t = j/12
        row = []
        for i in range(25):
            u = i/24
            ridge = .013*sin(u*19+.921*t)+.006*sin(33*u+3*t)+.004*cos(56*u-3*t)
            spread = .77+.23*sin(pi*t)
            x = -.185-.217*spread*(1-u)+.142*u+.062*(1-t)+.018*t*t
            x += .015*sin(pi*u)*sin(t*5)
            y = .529-.208*t*t-.076*(u-.5)**2-.022*u*t
            y += sin(t*3.1)*(.012+.048*u)+ridge*(1-t)
            z = -.007+.266*sin(t*1.41)-.052*(1-t)*u-.042*(1-u)
            z += ridge*t-.045*t*t+.029*sin(pi*u*1.3)*t
            row.append((x,y,z))
        layers.append(row)
    s.grid("madder",layers,both=True)
    s.cord("oxblood",layers[-1],.0051,6)
    for k in (0,-1):
        path = [r[k] for r in layers[4:]]
        s.cord("oxblood",path,[.001,.002,.003,.004,.004,.004,.004,.004,.003],6)
    # A bias-cut seam under the clasp, with two missing stitches.
    path = []
    for i,p in enumerate(layers[10]):
        if 4 < i < 8: continue
        path.append(cut_sum(p,CUT_Z,.003))
    s.lacing("hemp",path,.0014)


def cut_gore(s, panel, course):
    """Open and hem a cloth panel, with a different bite taken from each end."""
    width, length = CUT_CLOTH[panel]
    # The folds have the same phase on either side of each pivot.
    def cloth(u, t):
        along = (course + t)*.25
        taper = 1+.16*sin(pi*along)-.092*along
        x = (u-.5)*width*taper+.009*sin(8*along+panel)
        y = -length*t
        if course == 3:
            # Extra triangles at the bottom centre form tails, then threads.
            bite = (abs(u-(.34,.67,.22)[panel])*.177+
                    max(0.,.093-1.42*abs(u-.563)) +
                    .028*abs(sin(29*u+panel))-.044)
            bite += (.024,.093,.017)[panel]*max(0.,1-abs(u-.242)*8.)
            y += t*t*min(.144,bite)
        x += .0031*sin(along*29+u*5+panel*3)
        z = (.016*sin(9*u+3*along+3*panel)+.005*cos(16*u-3.1*along)
             +.005*sin(4*along+u*22+panel)+.01*sin(4.1*pi*along+3*u-.63*panel)
             +.003*cos(33*u+2*along+panel))
        return x,y,z
    # Carry every pleat and the weave straight across the hinge. A
    # narrow overlap hides the small opening that a sudden gust makes.
    stations = [-.025,.062,.157,.257,.397,.551,.686,.799,.901,.977,
                1 if course==3 else 1.024]
    rows = [[cloth(i/18,t)for i in range(19)]for t in stations]
    start = (.047,.08,.13)[panel]
    end = (.89,.97,.81)[panel]
    v0,v1 = course*.25,(course+1)*.25
    s.grid("madder",rows,tex=(start,v0,end,v1))
    s.grid("oxblood",[r[::-1] for r in rows],tex=(1-end,v0,1-start,v1))
    edge = 0 if panel==0 else 18
    if panel != 1:
        s.cord("oxblood",[r[edge] for r in rows],.0032,5,caps=False)
        s.lacing("harness",[cut_sum(r[1 if panel==0 else 17],CUT_Z,.0025) for r in rows],.001)
    if panel == 0:
        # The lead line was painted on a sail and slipped through the
        # captain's fingers for years. Only its woollen stitches survive.
        for j in range(4):
            if (j,course) in ((1,1),(3,2),(3,3)): continue
            t = .089+j*.248
            w = .094 if (j+course)%2 else .174
            path = [cut_sum(cloth(u,t+.031*sin(u*pi)),CUT_Z,.003)
                    for u in (.056,.101,.14,.08+w)]
            s.cord("hemp" if j==2 else "harness",path,[.0029,.0028,.0018,.0014],5,caps=False)
    if panel==1 and course==1:
        # A reef knot once split this panel. Hemp stitches bind a darker
        # patch over the unravelling edge on the windward face.
        patch = []
        for j in range(6):
            row = []
            for i in range(8):
                t = .157+.046*j+.021*i
                u = .299+i*.059-.013*j+.009*sin(i+j)
                row.append(cut_sum(cloth(u,t),CUT_Z,.0047))
            patch.append(row)
        s.grid("oxblood",patch,tex=(.37,.32,.72,.74))
        for band in (patch[0],patch[-1],[r[0]for r in patch],[r[-1]for r in patch]):
            s.lacing("harness",[cut_sum(p,CUT_Z,.0014) for p in band],.0015)
        for i in range(3):
            s.cord("hemp",[cut_sum(patch[i+1][i+2],CUT_Z,.002),
                           cut_sum(patch[i+2][i+4],CUT_Z,.002)],.0014,5,caps=False)
    if course == 3:
        for i in (0,1,3,5,7,9,10,12,14,15,17,18):
            p = rows[-1][i]
            thread = .012+.026*abs(sin(7*i+panel))
            s.cord("oxblood" if i%3 else "madder",
                   [p,cut_sum(p,(.002,-thread*.5,.002)),cut_sum(p,(.007,-thread,.005))],
                   [.0025,.0013,.00041],4,caps=False)
