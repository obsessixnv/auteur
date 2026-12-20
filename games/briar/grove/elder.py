"""The wounded bole and the long weathered ridges on its oldest arms."""

from math import atan2, cos, exp, hypot, pi, sin, tau
from random import Random

from authoring.architecture.space import add, cross, length, mul, seed_for, sub, unit
from .carve import LAC, PIT, RAW, RIND, WOOD, Surface, lerp, stem
from .shell import face_angle


BOLE = Surface('grain', 4.37, relief=.013, detail=(.703, 442))
ARM = Surface('grain', 3.33, relief=.011, detail=(.77, 346))
BLEACHED = Surface('grain', 2.42, (1, .982, .95), relief=.007)
SERE = Surface('elder', 1.76, (.444, .375, .314), relief=.0046)

HEIGHT = 12.818
HALF = 1.413
WIDTH = .201
FACE = -.107


def warp(a):
    """Distorted outline of a broken, overgrown branch collar."""
    return (1 + .07*sin(a+.84) + .108*sin(2*a) + .041*cos(3*a)
            + .073*sin(5*a-.56) + .033*cos(9*a+.37) + .015*sin(17*a-.54))


def channel(station, theta):
    # Work in the cross-section, so the aperture follows the leaning trunk.
    # The darkest part of the hollow is nearly a metre below the rim.
    v = (station.p[1]-HEIGHT)/HALF
    u = ((theta/tau - face_angle(station)-FACE+.5) % 1 - .5) / WIDTH
    y = (v-.418*u) / 1.0418
    x = u + .10*y
    d = hypot(x, y) / warp(atan2(y, x))
    f = min(1., max(0., (1.01-d)*1.57))
    # Remains of the old fork pull the lip towards the west. Move the
    # whole sleeve together so lifted strips stay keyed to the same bark.
    h = station.p[1]
    fade = min(1., (h-9.17)/.84, (15.26-h)/.574)
    spread = exp(-(.814*v)**4-(.811*(u+.37))**4)*fade*fade*(3-2*fade)
    return .864*f*f*(3-2*f) + .183*exp(-d*d*6), spread


def hollow(yard, limb, seed):
    """A shelf of broken bark around exposed, streaked heartwood."""
    rng = Random(seed_for(seed, 'shedding'))
    rings = limb.stations
    def station(h):
        i = next(i for i, ring in enumerate(rings) if ring.p[1] >= h)
        lo = rings[i-1].p[1]
        return (i-1) + (h-lo)/(rings[i].p[1]-lo)
    def curve(a, width, lift):
        x, y = width*warp(a)*cos(a), width*warp(a)*sin(a)
        s = station(HEIGHT + HALF*(y+.418*x))
        i = int(s)
        centre = lerp(rings[i].p, rings[i+1].p, s-i)
        face = face_angle(rings[i])
        delta = (face_angle(rings[i+1])-face+.5) % 1 - .5
        u = face + delta*(s-i) + FACE + WIDTH*(x-.10*y)
        p = limb.rind(s, u)
        motion = 1.03 + min(1.,width*1.771)*(
            .691*sin(a-.31) + .203*sin(a*3+1.23) + .142*cos(a*7-.81)
            + .071*sin(a*13-.31) + .036*cos(a*24+.77))
        return add(p, mul(unit(sub(p, centre)), lift*max(.31, motion)))

    def shell(a, width, lift):
        # Scars outlive the individual flakes. Ease the lip around the
        # broader bends while retaining the deep grain of the inner wall.
        p = curve(a,width,lift)
        q = add(curve(a-.073,width,lift),curve(a+.073,width,lift))
        r = add(curve(a-.143,width,lift),curve(a+.143,width,lift))
        return add(mul(p,.362),add(mul(q,.221),mul(r,.098)))

    sides = 59 if yard.draft else 96
    def ring(mat, profile):
        rows = [[shell(tau*j/sides,u,depth) for j in range(sides)]
                for u,depth in profile]
        # Run the fibres round the actual perimeter of the scar, including
        # its return beneath the brow. Square projection stretches the lip.
        rim = rows[len(rows)//2]
        arcs = [0]
        for a,b in zip(rim,rim[1:]+rim[:1]):
            arcs.append(arcs[-1]+length(sub(b,a)))
        laps = max(1,round(arcs[-1]/mat.span))
        along = [laps*(.36*j/sides+.64*s/arcs[-1]) for j,s in enumerate(arcs)]
        coords = []
        run = [.116]*sides
        for i,row in enumerate(rows):
            if i:
                for j, p in enumerate(row):
                    run[j] += length(sub(p,rows[i-1][j]))/mat.span
            mean = sum(run)/sides
            coords.append([(.72*run[j%sides]+.28*mean,.76+along[j]) for j in range(sides+1)])
        yard.patch(mat, rows, coords, 'branch collar', wrap=True)
    ring(BLEACHED, [(1.276,-.115), (1.174,.015), (1.102,.109), (1.023,.197),
                    (.964,.176), (.91,.269), (.871,.312), (.844,.296), (.811,.399)])
    ring(RIND, [(.811,.399), (.773,.466), (.741,.411), (.718,.364)])
    ring(SERE, [(.718,.364), (.689,.294), (.66,.224), (.617,.161)])
    ring(RAW, [(.617,.161), (.605,.151), (.589,.132), (.568,.11)])
    ring(RAW, [(.568,.11), (.523,.136), (.474,.15), (.439,.159)])
    rows, coords = [], []
    for r, depth in ((.439,.159),(.323,.128),(.207,.111),(.095,.096),(.024,.091)):
        rows.append([shell(tau*j/sides, r, depth) for j in range(sides)])
        coords.append([(2.17*r*cos(tau*j/sides), -1.41*r*sin(tau*j/sides)) for j in range(sides+1)])
    yard.patch(PIT, rows, coords, 'hollow', wrap=True)
    p = yard.point(shell(0,0,.09))
    for j in range(sides):
        a, b = [yard.point(rows[-1][k%sides]) for k in (j,j+1)]
        n = unit(cross(sub(a,p),sub(b,p)))
        yard.face(PIT, (p,a,b), (n,)*3, ((0,0), coords[-1][j], coords[-1][j+1]), 'hollow')

    # Long split ridges turn about the eaves. Where a plate falls away the
    # cross-grain remains dark for a generation.
    for j in range(13 if yard.draft else 23):
        a = rng.uniform(-pi*.71,pi*1.41)
        b = a + rng.uniform(.26,1.64)
        r, lift = rng.choice(((.872,.319),(.77,.44),(.971,.12),(.65,.308)))
        width = rng.uniform(.017,.044)
        phase = rng.uniform(0,tau)
        mat = rng.choice((BLEACHED, WOOD, RIND, SERE))
        if r < .71:
            mat, width, lift = RAW, width*.61, .234
        grid, uv = [], []
        steps = max(6, round(1.256*(b-a)*sides/tau))
        for k in range(steps+1):
            t = k/steps
            angle = a + (b-a)*t
            grow = sin(t*pi)**.74
            radius = r + .024*sin(t*7.26+phase)
            row, tex = [], []
            for d, h in ((-1,-.121),(-.41,.039),(.184,.088),(.67,.043),(1,-.108)):
                rise = lift + h*grow - .178*(1-grow)
                w = width*(.36+.61*grow+.19*sin(phase+2.78*angle))
                row.append(shell(angle, radius+d*w, rise))
                tex.append((.5+.048*d+.014*sin(angle*5.96),phase-t*(b-a)*.74))
            grid.append(row)
            uv.append(tex)
        yard.patch(mat, grid, uv, 'shelf')
    # Splinters cross the opening. The bent one has held the weight of
    # the broken branch until it split along the line of the sap.
    for j, a in enumerate((.33,1.26,1.68,1.82,2.24,2.31,2.56,2.87,3.8,4.29,4.85,5.63)):
        p = shell(a, .626, .124)
        q = shell(a+.041, .593, .232)
        axis = unit((rng.uniform(-.27,.41), -1 if a<pi else 1, rng.uniform(-.76,.04)))
        run = rng.uniform(.16,.51) if j != 2 else .861
        r = rng.uniform(.014,.047) if j != 2 else .096
        tangent = add(axis,(.24,0,.06))
        tip = add(q,mul(axis,run))
        path = [(*p,r*.63),(*q,r), (*add(q,mul(tangent,run*.38)),r*.72),
                (*add(q,mul(axis,run*.79)),r*.37),(*tip,r*.043)]
        stem(yard,path,6,RAW if j%3 else SERE,'splinters',flutes=1.37,phase=rng.random())
        if j in (2,4,5):
            p = path[2][:3]
            q = add(p,(-.031,-.084,.018))
            r = add(q,(.012,-rng.uniform(.14,.37),.012))
            stem(yard,[(*p,.017),(*q,.016),(*r,.006),
                       (*add(r,(0,-.021,0)),.016), (*add(r,(.001,-.053,0)),.003)],
                 6,LAC,'clotted sap')
    middle = station(HEIGHT)
    fray(yard, shell, seed)
    shed(yard, shell)
    rupture(yard, shell)
    limb.wounds.append((middle, face_angle(rings[int(middle)])+FACE,
                        station(HEIGHT+HALF)-middle, WIDTH))
    return shell


def overgrowth(yard, shell):
    """Two swollen ridges bear the surviving arm. At their broadest
    they grow over the splintered edge of the old fork."""
    wood = [
        (*shell(2.193,.867,.18),.132),
        (-3.187,14.186,1.076,.251),(-2.976,14.362,1.503,.298),
        (-2.694,14.526,1.763,.331),(-2.336,14.611,1.916,.363),
        (-2.081,14.671,2.118,.278),(-1.699,14.611,2.337,.307),
        (-1.298,14.53,2.423,.346),(-1.048,14.368,2.581,.393),
        (-.682,14.047,2.63,.461),(-.414,13.841,2.706,.482),
        (-.074,13.43,2.562,.416),(.164,13.157,2.361,.479),
        (.324,12.727,2.026,.482),(.29,12.304,1.696,.417),
        (.162,12.052,1.158,.281)]
    skin = [
        (*shell(1.623,.966,.075),.091),
        (-2.37,14.852,1.495,.151),(-2.129,14.918,1.729,.252),
        (-1.821,15.113,1.648,.266),(-1.541,15.093,1.822,.234),
        (-1.236,14.914,2.098,.361),(-.989,14.834,2.187,.314),
        (-.627,14.628,2.422,.297),(-.185,14.309,2.714,.318),
        (-.047,13.997,2.632,.284),(.131,13.673,2.347,.243),
        (*shell(-.162,.987,.199),.181)]
    cleft = [
        (*shell(2.008,.862,.287),.041),(-3.153,14.101,1.289,.133),
        (-2.858,14.288,1.809,.103),(-2.593,14.311,2.003,.128),
        (-2.25,14.369,2.189,.161),(-1.997,14.473,2.321,.111),
        (-1.641,14.488,2.598,.061),(-1.435,14.389,2.519,.024)]
    end = [
        (*shell(1.873,.806,.263),.011),(-2.871,14.311,1.867,.064),
        (-2.702,14.296,1.963,.054),(-2.536,14.307,2.143,.081),
        (-2.379,14.383,2.239,.058),(-2.219,14.414,2.328,.064),
        (-2.126,14.421,2.334,.039),(-1.971,14.524,2.403,.048),
        (-1.792,14.517,2.471,.017),(-1.703,14.441,2.541,.006)]
    # In draft keep the new growth with the rest of the pale collar.
    pale = BLEACHED if yard.draft else ARM
    for path, mat, sides, step, twist in (
            (wood,pale,15,.103,-.741), (skin,pale,11,.112,.581),
            (cleft,SERE,8,.112,-.741), (end,pale,7,.081,-.522)):
        if yard.draft:
            step *= 1.641
            sides = max(5,sides-4)
        limb = stem(yard,path,sides,mat,'callus',step=step,twist=twist,
                    flutes=1.149,phase=.563*twist,cap=True)
        if path is wood:
            cracks(yard,limb,pale)


def cracks(yard, limb, pale):
    """A drooping scale curls along each edge of the old fork."""
    m = len(limb.stations)-1
    for k,(lo,hi,bias,direction) in enumerate((
            (.136,.512,-.089,.197),(.482,.948,.133,-.182))):
        steps = int((hi-lo)*m*1.22)
        for mat,outline in (
                (SERE,((-1.317,-.251),(-.813,.173),(.119,.111),(.916,-.236))),
                (pale, ((-.967,-.191),(-.413,.173),(.163,.386),(.516,.288),(.911,.052),(1.282,-.141)))):
            rows, coords = [], []
            for j in range(steps+1):
                t = j/steps
                s = m*(lo+(hi-lo)*t)
                i = int(s)
                a,b = limb.stations[i:i+2]
                face = face_angle(a)
                delta = (face_angle(b)-face+.5)%1-.5
                turn = face+delta*(s-i)+bias+direction*t+.028*sin(11*t-k)+.009*cos(29*t+k)
                strength = sin(pi*t)**.672
                w = (.011+.047*strength)*(.827+.338*sin(13.13*t+k))
                run = a.run+(b.run-a.run)*(s-i)
                rows.append([limb.offset(s,turn+w*x,a.radius*(h*strength-.247*(1-strength)))
                             for x,h in outline])
                coords.append([(.31*k+.062*x,-run/mat.span) for x,_ in outline])
            yard.patch(mat,rows,coords,'rolled edge')


def rupture(yard, shell):
    """Interrupted strands in the collar of the lost bough.

    The pale face on each lifted strip runs into the rind above. A rind
    curls away from the darker split and ends in a few exposed fibres.
    """
    for k,(angle,drift,reach,width,side,pull) in enumerate((
            (.885,.144,.364,.141,-1,.69), (1.487,.195,.386,.092,1,.36),
            (1.536,-.143,.634,.118,-1,.484), (1.613,-.062,.38,.085,-1,.24),
            (2.233,-.132,.271,.075,1,1.3), (2.307,-.137,.161,.103,1,1.66))):
        foot = shell(angle+drift,.865,.202)
        edge = shell(angle,.758,.44)
        nick = shell(angle-.023*side,.694,.376)
        fibre = [
            (*foot,.061),(*lerp(foot,edge,.57),width*.91),
            (*edge,width),(*nick,width*.841)]
        for r,x,z,w in ((.172,.092,.032,.771),(.442,.101,.061,.651),
                        (.594,.346,.057,.42),(.838,.34,.029,.194),(1,.718,.022,.037)):
            free = reach*side*(pull*r+.39*x-.271*sin(3.43*r))
            q = add(nick,(free,-reach*r,z+.106*side*r+.047*cos(k+r*5.96)))
            fibre.append((*q,width*w))
        stem(yard,fibre,5 if yard.draft else 8,ARM if k==2 else RIND,'broken collar',
             phase=.344*k,twist=.582,flutes=1.39)
        # A dark remnant pulls away beside the pale face.
        chip = []
        for i in range(2,7):
            s = (i-2)/4
            x,y,z,r = fibre[i]
            chip.append((x+side*width*(.247+s*.767),y+.025*s,
                         z+(.831-s*.54)*r,width*(.582-.559*s)))
        stem(yard,chip,5,SERE,'broken collar',phase=.64*k,flutes=.931)
        if k in (1,2,4):
            start = fibre[-4]
            end = fibre[-2]
            tip = add(end,(.061*side,-.144,.049))
            needle = [(*start[:3],width*.138),(*lerp(start,tip,.38),width*.121),
                      (*add(lerp(start,tip,.66),(.017,-.027,-.01)),width*.087),
                      (*tip,.004)]
            stem(yard,needle,4,RIND,'broken collar')


def shed(yard, shell):
    """Rain has split the oldest lip along its upper, overhanging edge.

    The curled plates run obliquely to the broken collar. Each peters out
    in a narrow dark channel and a lighter, irregular ridge above it.
    """
    for k,(lo,hi,radius,width,rise,travel) in enumerate((
            (.338,1.437,.94,.128,.34,-.27), (.936,1.933,.736,.083,.194,.147),
            (1.186,2.351,.949,.128,.371,-.217), (1.554,2.715,.787,.095,.283,.164),
            (2.144,2.637,.676,.048,.155,.113), (2.261,3.376,.891,.049,.229,.148),
            (2.933,3.883,.812,.087,.194,-.087), (3.495,4.267,.871,.056,.153,.161),
            (4.208,4.918,.781,.057,.127,-.112))):
        steps = round((hi-lo)*(11 if yard.draft else 21))
        phase = .317 + 2.273*k
        layers = [
            (SERE, ((-1.583,-.168),(-1.11,.261),(-.53,.47),(.01,.519),(.51,-.127))),
            (RIND if k in (6,8) else ARM,
             ((-.67,-.116),(-.413,.639),(-.211,.956),(.351,.834),(.81,.321),(1.05,-.149))),
        ]
        if not yard.draft:
            layers.append((RAW,((-.991,-.16),(-.665,.497),(-.517,.673),(-.205,.162))))
        for mat,outline in layers:
            rows, coords = [], []
            for i in range(steps+1):
                t = i/steps
                a = lo+(hi-lo)*t
                w = phase+8.171*t
                weight = sin(t*pi)**.731
                drift = .033*sin(a*4.74+phase)+.016*sin(2.07*w)
                centre = radius+drift+travel*(t-.51)
                wide = width*(.36+.72*weight)*(.78+.18*sin(w)+.28*cos(1.63*w))
                tip = rise*weight*(.942+.218*sin(w*.836)+.207*cos(w*1.904))
                row, uv = [], []
                for d,h in outline:
                    u = centre+d*wide
                    base = max(-.046,.479-1.534*abs(u-.772))
                    lift = base+tip*h-.159*(1-weight)
                    row.append(shell(a,u,lift))
                    uv.append((phase+.093*d,-a*2.731/mat.span))
                rows.append(row)
                coords.append(uv)
            yard.patch(mat,rows,coords,'torn rim')


def fray(yard, shell, seed):
    """The broken collar is packed with dark ragged splinters on one side."""
    rng = Random(seed_for(seed,'frayed edge'))
    for j in range(13 if yard.draft else 23):
        a = rng.choice((.517,2.139,2.43,2.611,3.546,5.225))
        a += rng.uniform(-.234,.29)
        root = shell(a, .647, .103)
        bend = shell(a+.041, .611, .261)
        tip = shell(a+rng.uniform(-.16,.33),rng.uniform(.307,.496),rng.uniform(.244,.429))
        tip = add(tip,(.057,-rng.uniform(.023,.16),.011))
        main = unit(sub(tip,bend))
        width = rng.uniform(.013,.052)
        row = [(root,width*.96), (bend,width*1.14),
               (add(lerp(bend,tip,.23),(.017,-.022,.031)),width),
               (add(lerp(bend,tip,.72),(.025,-.007,.014)),width*.48),
               (tip,width*.21)]
        stem(yard,[(*p,w) for p,w in row],5,SERE if j%3 else RAW,
             'splinters',phase=rng.random(),flutes=1.21)
        if width>.031:
            back = row[2][0]
            free = rng.uniform(.33,.86)*length(sub(bend,tip))
            v = add(mul(main,free),(-.069,.018,.024))
            stem(yard,[(*back,width*.63),(*add(back,mul(v,.43)),width*.47),
                       (*add(back,v),width*.13)],4,RAW,'splinters',flutes=1.43)
        if j in (0,3,7,10):
            p = row[3][0]
            drop = rng.uniform(.054,.327)
            stem(yard,[(*p,.017),(*add(p,(.007,-.035,.007)),.013),
                       (*add(p,(.014,-drop,.009)),.008),
                       (*add(p,(.014,-drop-.021,.011)),.019),
                       (*add(p,(.014,-drop-.043,.011)),.004)],6,LAC,'clotted sap')


def sapwood(p, ring, theta, t):
    """A bent bough thickens in pockets under the weight it carries.
    The iron cinch compresses the loose fibres against the inner wood."""
    span = min(1.,t*7,(1-t)*4,max(0.,(ring.radius-.374)*3.49))
    strap = min(1., max(0., (abs(ring.run-8.77)-.633)*2.1))
    h = ring.run
    phase = theta+.066*sin(5.41*h)+.23*sin(1.43*h)
    step = .127*cos(4*phase-h*.951)+.078*sin(7*phase+2.271*h)
    flake = .056*cos(2*phase+h*5.641)+.044*sin(6*phase+6.983*h)
    groove = max(0.,cos(3*theta+1.62*h))**4
    depth = step+flake-.097*groove
    drift = sub(p,ring.p)
    normal = ring.spoke(theta)
    fibre = sub(mul(normal,ring.radius),drift)
    delta = add(mul(normal,depth*strap*ring.radius),mul(fibre,.302))
    shell = add(p,mul(delta,span))
    # The long load-bearing fibres run around a series of pockets.
    # Preserve the iron bearing, the graft and both old ends of the arm.
    weight = max(0., min(1., (h-1.11)*.87, (16.728-h)*.79,
                         (abs(h-9.074)-.603)*1.733, (abs(h-6.079)-.37)*1.73))
    if weight:
        bend = theta+.341*sin(.785*h)+.145*cos(2*theta+.87*h)
        edge = 2*bend-.436*h + .176*sin(2.42*h+theta)
        flare = .174*cos(edge)+.098*sin(3*bend+.692*h)+.071*cos(5*theta+1.286*h)
        split = .164*max(0.,cos(3*theta+.965*h+.351*sin(2.17*h)))**4
        fresh = add(ring.p,mul(normal,ring.radius*(1+flare-split)))
        shell = lerp(shell,fresh,.728*weight*weight*(3-2*weight))
    # Beyond the last heavy fork, the living bark rolls around a much
    # slimmer branch. Small swellings mark successive seasons of growth.
    if h>18.49:
        grip = min(1.,(h-18.49)*.934)
        bud = .216*cos(4.654*h+theta)+.268*max(0.,cos(5.493*h+.32))**3
        curl = .112*sin(3*theta+3.786*h)+.093*cos(2*theta-2.214*h)
        sprig = add(ring.p,mul(normal,ring.radius*(.89+bud+curl)))
        shell = lerp(shell,sprig,.683*grip)
    return shell


def flaws(yard, limb, name):
    """The oldest timbers have sprung along the grain under their load.

    Below a denuded lip, the dead sapwood has a nearly black cast. The
    grain splits in two at the swollen sections, rejoining under the straps.
    """
    seams = {
        'stair': ((.046,.282,.094,.084,.269),(.14,.43,.021,.076,.323),
                  (.23,.49,-.148,.091,.294),(.33,.69,.198,.064,.273),
                  (.374,.724,.045,.089,.367),(.519,.917,-.19,.079,.297)),
        'crook': ((.07,.62,.129,.072,.237),(.26,.64,-.024,.071,.32),
                  (.31,.79,-.193,.061,.284)),
        'upper': ((.05,.496,-.166,.081,.294),(.13,.684,.081,.059,.258)),
    }
    rings = limb.stations
    span = len(rings)-1
    for k,(lo,hi,turn,width,lift) in enumerate(seams[name]):
        steps = max(8,round((hi-lo)*span*1.15))
        phase = k*1.87 + lo*18
        layers = [
            (SERE, ((-.971,-.06),(-.511,.043),(-.14,.058),(.33,.041),(.78,-.108))),
            (BLEACHED, ((-1.128,-.053),(-.79,.139),(-.491,.14),(-.19,-.041))),
            (BLEACHED if k%2 else WOOD,
             ((-.146,-.081),(.159,.141),(.516,lift),(.71,.203),(1.2,-.091))),
        ]
        for mat,outline in layers:
            rows, coords = [], []
            for i in range(steps+1):
                t = i/steps
                s = (lo+(hi-lo)*t)*span
                j = int(s)
                ring = rings[j]
                run = ring.run + (rings[j+1].run-ring.run)*(s-j)
                a = face_angle(ring)
                b = (face_angle(rings[j+1])-a+.5)%1-.5
                w = phase+8.134*t
                weight = sin(t*pi)**.63
                # The wood between two shakes is thicker on the inside
                # of a bend. Old fibres turn back along just one bank.
                inside = cos(run*.874+turn*tau)
                swell = exp(-49*(t-.458-.173*sin(phase))**2)
                lean = .048*sin(.463*w)+.017*cos(w)+.006*sin(2.41*w)
                centre = a+b*(s-j)+turn+lean+.026*swell*inside
                half = width*(.071+.39*weight)*(.764+.21*inside+.613*swell+.14*sin(2.736*w))
                weight *= .707+.211*sin(w)+.181*cos(w*2.713)+.377*swell
                row, uv = [], []
                for x,y in outline:
                    old = (.849+.18*inside*x+.234*cos(w*1.137-x))*weight*y-.115*(1-weight)
                    turnoff = half*x*(1+.242*cos(w+x))
                    row.append(limb.offset(s,centre+turnoff,ring.radius*old))
                    uv.append((phase+.142*x+.027*swell,-run/mat.span))
                rows.append(row)
                coords.append(uv)
            yard.patch(mat,rows,coords,'riven bark')


def ridges(yard, limb, rng, count, *, bole=False, rough=False):
    """Split, rolled fibres with a bed of weathered wood to one side."""
    m = len(limb.skin)-1
    first = rng.random()
    for k in range(count):
        a = first + (k+rng.uniform(-.41,.4))/count
        start = rng.uniform(.097 if bole else .04, .72)
        end = min(.961, start + rng.uniform(.095,.41 if bole else .53))
        steps = max(6, int(m*(end-start)))
        if rough:
            # The peeled strands stop in the old wood at the fork.
            end = min(end,.737+.076*cos(k*2.761)**2)
        drift = rng.uniform(-.057,.06)
        phase = rng.random()*tau
        sweep = rng.uniform(.006,.026)
        depth = rng.uniform(.09,.263)
        breadth = rng.uniform(.013,.032)
        # Weathered strips on the bole have shed the dark outer layer.
        # A younger limb keeps a line of grey rind against its pale seam.
        bank = (BLEACHED if k%3 == 0 else WOOD) if bole else RIND
        bright = rng.choice((bank, BLEACHED if bole or k%2 else ARM, WOOD))
        rows, coords = [], []
        under, dark = [], []
        for i in range(steps+1):
            t = i/steps
            s = (start+(end-start)*t)*m
            node, next_node = limb.stations[int(s):int(s)+2]
            frac = s-int(s)
            run = node.run + frac*(next_node.run-node.run)
            w = phase+8*t
            centre = a + drift*t + sweep*sin(w) + .0031*sin(w*3.1)
            strength = sin(t*pi)**.57
            width = breadth*(.34+strength)*(.83+.19*cos(w*2.7))
            lift = depth * strength*(.91+.26*sin(2.51*w))
            radius = node.radius
            # Long pieces of dead cambium have slipped with the weight of
            # the wet wood. Their exposed banks disappear and emerge again,
            # in groups following the same turn in the grain.
            shift = recess = lean = 0.
            if bole or rough:
                height = node.p[1] + frac*(next_node.p[1]-node.p[1])
                growth = min(1., max(0., (height-8.39)*.83))
                growth *= min(1.,max(0.,(node.radius-.281)*3.1))
                radius += growth*frac*(next_node.radius-node.radius)
                pressure = tau*a*3 + run*.674 + .62*sin(run*1.017)
                knot = phase + 1.916*run + .649*sin(run*3.313+phase)
                bend = .027*sin(pressure) + .014*sin(pressure*1.774-.411*run)
                centre += growth*(bend+.0054*cos(knot)+.0021*sin(knot*2.174))
                spring = max(0.,cos(knot*.661+t*3.36))**2
                fork = max(0.,sin(pressure*.82+phase+run*.736))**2
                slip = max(0.,cos(phase+2.67*k))
                width *= 1+growth*(-.461+.328*spring+.281*fork+.217*cos(knot)-.143*slip)
                lift *= 1+growth*(-.396+.247*cos(knot*.857)+.401*spring-.143*fork-.261*slip)
                shift = growth*(.123*sin(knot)+.229*cos(pressure*.877))
                lean = growth*(.176*cos(knot*1.761)+.294*sin(phase+2.896*t))
                recess = growth*(.766-.65*spring+.097*sin(knot))
            row, uv = [], []
            for x, y in ((-1,-.54),(-.52,.88),(.08,1),(.67,.57),(1,-.41)):
                turn = centre+width*(x+shift*(1-x*x))
                offset = radius*(lift*(y+lean*x) - .132*(1-strength))
                row.append(limb.offset(s,turn,offset))
                uv.append((phase+.12*x+.037*shift, -run/bright.span))
            rows.append(row)
            coords.append(uv)
            row, uv = [], []
            for x, y in ((-1.42,-.061),(-.98,.034),(-.3,.011),(.13,-.056)):
                turn = centre+width*(x-recess*(x+.977))
                row.append(limb.offset(s,turn,radius*(y-.084*(1-strength))))
                uv.append((phase+.14*x, -run/SERE.span))
            under.append(row)
            dark.append(uv)
        yard.patch(bright, rows, coords, 'rolled grain')
        yard.patch(SERE, under, dark, 'delamination')
