"""Tailoring and salvage fittings for the wreck diver."""

from math import sin, cos, pi, tau, exp, sqrt
from cutter_shape import (CUT_X, CUT_Y, CUT_Z, CUT_FRONT, cut_mul,
                          cut_sum, cut_arc, cut_dir)


def cut_hood(s):
    """Oilcloth crown. The opening is cut out of the gores around the mask."""
    s.loft(("tar","tar","seal","seal","depth","depth","depth","tar"),
           [(-.036,.068,.07),(.027,.071,.072),(.067,.076,.073,0,-.013),
            (.084,.071,.079,0,-.022),(.143,.086,.093,0,-.021),
            (.204,.091,.102,0,-.017),(.256,.083,.086),(.282,.073,.075),
            (.301,.038,.045)],22)
    # Height, side and fore radius, aft displacement, half opening angle.
    cuts = [
        (-.031,.126,.118,.009,.74),(.006,.129,.125,.02,.69),
        (.05,.111,.111,.028,.758),(.08,.121,.121,.024,.866),
        (.138,.113,.132,.013,1.025),(.182,.117,.137,.007,1.056),
        (.234,.125,.142,-.001,1.017),(.253,.122,.146,-.01,.908),
        (.268,.115,.144,-.015,.775),(.286,.104,.138,-.012,.612),
        (.303,.088,.121,.001,.402),(.317,.071,.095,.016,.184),
        (.326,.059,.074,.028,.051),(.332,.034,.045,.042,.026),
        (.334,.012,.019,.047,.021),
    ]
    gores = []
    for j,(y,w,d,z,start) in enumerate(cuts):
        ring = []
        for i in range(41):
            u = i/40
            t = start+(tau-2*start)*u
            near = exp(-24*min(u,1-u))
            fold = (1-j/17)*(.006*sin(7*t+.76*y*9)+.004*sin(15*t-y*22)+
                             .009*cos(4*t+12*y))
            shift = .014*sin(j*.91+1.79*t)*max(0.,1-j/8)
            # Cloth touches the forehead and falls clear of the cheek frame.
            front = .054+.061*sin(min(1,j/6)*pi*.57)
            rim = near*(front if j<8 else .107*max(0,(14-j)/6))
            p = ((w+fold)*sin(t),y+shift-.009*near,
                 z-(d+fold)*cos(t)-rim*.65)
            ring.append(p)
        gores.append(ring)
    s.grid("storm",gores,both=True)
    s.end("seal",gores[-1],(.005,.335,.052),reverse=True)
    # Patch the slit over the crown. The lower overlap is left open.
    s.grid("storm",[[r[-1],r[0]] for r in gores[10:]],both=True)
    for i in (0,-1):
        outline = [r[i] for r in gores[:12]]
        s.cord("tar",outline,[.015,.016,.014,.013,.012,.012,.012,.011,.01,.009,.007,.004],8)
        s.cord("harness",[cut_sum(p,CUT_FRONT,.009) for p in outline],
               [.006]*8+[.004,.003,.002,.001],6)
    for i in (3,10,19,21,30,37):
        path = [r[i] for r in gores[:-2]]
        s.cord("seal",path,.0038,6)
    # The central seam was repaired in sail twine.
    seams = [cut_sum(r[20],CUT_Z,.004) for r in gores[:-3]]
    for i,(a,b) in enumerate(zip(seams,seams[1:])):
        for j in range(3):
            p = cut_sum(a,cut_sum(b,a,-1),j/3)
            s.cord("hemp" if i%4==0 else "tar",
                   [cut_sum(p,CUT_X,-.007),cut_sum(p,CUT_Y,.004),
                    cut_sum(cut_sum(p,CUT_X,.007),CUT_Y,.005)],.00125,4,caps=False)
    s.cord("seal",[p for p in gores[1]],.008,7)

    # The ear hinge bears on a leather washer, sewn into the hood
    # with doubled sail thread. A broken length is missing on the port side.
    for side in (-1,1):
        centre=(side*.115,.195,-.075)
        ring=[]
        for i in range(23):
            angle=tau*i/23
            ring.append((side*(.116+.003*cos(angle)),.195+.028*sin(angle),
                         -.075+.026*cos(angle)))
        s.cord("tar",ring,.004,7,turn=True,hint=CUT_X)
        s.hoop("harness",centre,(0,.021,0),(0,0,.022),.005,20,6)
        # A narrow, curved ear tab with a stop through the upper hole.
        band=[(side*x,y,z) for x,y,z in
              ((.111,.182,-.056),(.119,.165,-.044),(.124,.143,-.035),
               (.127,.111,-.037),(.123,.092,-.041),(.118,.086,-.043))]
        s.cord("tar",band,(.013,.0039),8,hint=CUT_Z)
        s.cord("harness",[cut_sum(x,CUT_X,.0031*side)for x in band],(.01,.0024),8,hint=CUT_Z)
        s.stud("tar",(side*.126,.103,-.039),(side,0,0),.0025,7)
        button=side*.128,.126,-.035
        s.stud("brass",button,(side,0,0),.0056,8)
        s.cord("gun",[(side*.126,.124,-.051),(side*.13,.134,-.047),
                      (side*.13,.134,-.022),(side*.126,.124,-.018)],.0021,5)
        for i in range(14):
            if side<0 and i in (0,1,13):
                continue
            t=tau*i/14
            thread=[(side*(.119+.003*cos(t)),.195+.028*sin(u),-.075+.026*cos(u))
                    for u in (t,t+.208)]
            s.cord("oak",thread,.00119,5)
    # Pick stitch along both edges of the peak, where the weather
    # is hardest on the oilcloth.
    for i,side in ((0,1),(-1,-1)):
        for j in range(2,10):
            a,b=gores[j][i],gores[j+1][i]
            count=3 if j in (3,4,5,8,9) else 2
            for k in range(count):
                if i==0 and (j,k) in ((6,1),(7,0)):
                    continue
                def point(t):
                    x,y,z=cut_sum(a,cut_sum(b,a,-1),t)
                    return x+.0035*side,y,z-(.0139 if j<9 else .0128)
                s.cord("oak" if j%3 or k else "hemp",
                       [point((k+.121)/count),point((k+.717)/count)],.00093,4)
    # Repaired tear on the windward temple. The little flap follows
    # the existing folds and is stitched only on three sides.
    pieces=[]
    for j in (5,6,7,8):
        row=[]
        for i in (5,6,7,8):
            x,y,z=gores[j][i]
            row.append((x+.0018,y+.0023*sin(7*j+5*i),
                        z+.0009*(i-7)+.0023*cos(j*2.7)))
        pieces.append(row)
    s.grid("seal",pieces,both=True,tex=(.21,.16,.51,.51))
    for outline in (pieces[0],pieces[-1],[r[0]for r in pieces]):
        s.cord("tar",outline,.0017,5)
        for a,b in zip(outline,outline[1:]):
            line=[cut_sum(cut_sum(a,cut_sum(b,a,-1),u),CUT_X,.00184)
                  for u in (.108,.324,.475,.686)]
            s.lacing("oak",line,.00091)
    for j in (0,1,2):
        a,b=pieces[j][1:3]
        p,q=pieces[j+1][1:3]
        s.cord("tar",[cut_sum(a,CUT_X,.001),cut_sum(q,CUT_X,.001)],.0012,5)
        s.cord("harness",[cut_sum(b,CUT_X,.002),cut_sum(p,CUT_X,.002)],.0011,5)


def cut_eyeline(side,t):
    """Tilt of the opening round the cheek, with a deeper outer corner."""
    a=2*t-1
    arch=max(0.,1-a*a)**.68
    return side*(.0358+.0158*a),.194+.0021*a,-.1456+.0028*a*a+.00157*a,arch


def cut_socket(s,side):
    s.oval("depth",(side*.044,.197,-.125),(.043,.039,.018),14,7)
    s.oval("harness",(side*.041,.196,-.13),(.027,.016,.009),16,7)
    s.oval("oak",(side*.038,.193,-.136),(.021,.011,.005),16,7)
    steps=[.012+.976*j/16 for j in range(17)]
    if side<0:
        steps.reverse()
    def skin(t,h):
        x,y,z,a=cut_eyeline(side,t)
        return x,y+.0052*h*a,z+.0009*h*h
    s.grid("bone",[[skin(t,h) for t in steps] for h in (-1,-.44,0,.47,1)],
           tex=(.31,.45,.52,.52))
    # A thin wet rim sits on the lower lid. A grime line follows the
    # cheek into the shadow under the riveted brow.
    rim=[]
    hollow=[]
    crease=[]
    for j in range(19):
        t=-.119+1.24*j/18
        x,y,z,a=cut_eyeline(side,t)
        rim.append((x,y-.0053*a,z-.0028*a))
        hollow.append((x,y-.0066*a-.0011,z-.0005))
        crease.append((x,y-.0072*a-.0025,z+.0022))
    if side<0:
        rim.reverse();hollow.reverse();crease.reverse()
    s.grid(("harness","oak"),[crease,hollow,rim])
    s.cord("tar",rim,[.0007]+[.0014]*17+[.0007],6)
    s.cord("harness",hollow,.0016,5)
    s.cord("tar",crease,.0011,5)
    # Wind-burn and a narrow crescent between the mask and the lid.
    def cheek(u,h):
        x,y,z,a=cut_eyeline(side,u)
        outside=max(0.,2*abs(.5-u)-1)
        return x, y+h, z+.0039+.0008*sin(u*3.1)+outside*.012
    steps=[-.21+1.68*i/24 for i in range(25)]
    if side<0:
        steps.reverse()
    s.grid(("tar","harness","tar","harness","tar"),
           [[cheek(u,h)for u in steps]for h in (-.014,-.011,-.006,.002,.006,.014)],
           tex=(.31,.27,.54,.42))
    for j in range(3):
        t=.19*j
        p=[(side*x,y-t*.02,z)for x,y,z in
           ((.049,.198,-.14),(.053,.197,-.14),(.058,.198,-.133),(.062,.202,-.126))]
        s.cord("tar" if j==1 else "harness",p,[.0012,.0014,.0011,.00052],5)
    bag=[(side*x,y,z)for x,y,z in
         ((.022,.186,-.145),(.031,.181,-.144),(.045,.182,-.14),
          (.053,.184,-.138),(.061,.191,-.135))]
    s.cord("harness",bag,[.002,.003,.003,.003,.001],6)


def cut_gaze(s):
    """Paired irises, set slightly inwards, under the storm hood."""
    for side in (-1,1):
        x=side*.0351
        s.oval("depth",(x,0,.0001),(.0064,.006,.0011),16,6)
        s.oval("patina",(x,0,-.00052),(.0056,.00537,.00126),16,6)
        s.oval("depth",(x,0,-.00142),(.003,.003,.00093),12,6)
        s.stud("bone",(x-.00171,.00156,-.00228),CUT_FRONT,.00089,7)


def cut_lids(s):
    """The paired upper lids roll over the eyes about a transverse axis."""
    for side in (-1,1):
        def arc(t,sweep):
            x,y,z,arch=cut_eyeline(side,t)
            h=y-.194+.0057*arch
            d=z+.12-.0035*arch
            return x,h*cos(sweep)-d*sin(sweep),d*cos(sweep)+h*sin(sweep)
        steps=[-.076+1.14*j/16 for j in range(17)]
        if side<0:
            steps.reverse()
        rows=[[arc(t,sweep)for t in steps]for sweep in (0.,.056,.167,.293,.471,.713,.88)]
        s.grid(("tar","harness","harness","harness","tar","depth"),rows,
               tex=(.42,.51,.61,.58))
        s.cord("depth",rows[0][2:-2],[.00059,.0012]+[.00142]*9+[.0012,.00059],6)
        s.cord("oak",rows[2][1:-1],.00067,5)


def cut_visor(s):
    """A slotted beak under a short, riveted storm peak. Front is minus Z."""
    def face(y, span, nose, sweep):
        # Nine bends on each side. The two middle panels form the nasal keel.
        return [(u*span, y+abs(u)*sweep,
                 -nose+.031*abs(u)+.034*abs(u)**3)
                for u in (-1,-.923,-.817,-.69,-.523,-.361,-.241,-.158,-.073,
                          0,.073,.158,.241,.361,.523,.69,.817,.923,1)]
    stations = [(.064,.046,.128,.017),(.071,.061,.14,.012),
                (.085,.076,.157,.008),(.1,.081,.166,.008),
                (.15,.093,.173,.006),(.163,.096,.167,.006),
                (.17,.093,.163,.006)]
    visor = [face(*v) for v in stations]
    visor[-1] = [(x,y+.015*abs(x/.093)**3+.009*exp(-(x/.021)**2),z) for x,y,z in visor[-1]]
    s.grid(("brass","gun","iron"),visor[:4],smooth=False)
    s.grid(("iron","gun"),visor[4:],smooth=False)
    # Inset breathing chamber. Only its recess shows through the grille.
    low, high = visor[3],visor[4]
    cavity = [[cut_sum(p,CUT_Z,.009) for p in r] for r in (low,high)]
    s.grid("depth",cavity)
    for k in (0,1,2,3,5,7,9,10,12,14,15,16,17):
        s.grid("gun" if k in (1,5,7,10,12,16) else "iron",
               [r[k:k+2] for r in (low,high)],smooth=False)
    for k in (4,6,8,11,13):
        for j in (k,k+1):
            s.grid("brass" if k in (4,13) else "gun",
                   [[r[j],cut_sum(r[j],CUT_Z,.009)] for r in (low,high)],both=True)
        s.cord("gun",[low[k],low[k+1]],.0026,5)
        s.cord("iron",[high[k],high[k+1]],.002,5)
    for j,mat,d in ((0,"harness",.005),(1,"brass",.003),(6,"iron",.0039)):
        s.cord(mat,visor[j],d,6)
    # Dark nose bridge and shallow raised cheeks.
    for side in (-1,1):
        s.shield("gun",(side*.009,.161,-.169),(-side,.0,-.24),CUT_Y,
                 [(-.012,-.002),(.006,-.019),(.009,.037),(-.003,.048),(-.01,.025)],
                 .003,.18,"iron")
        j = -1 if side>0 else 0
        trim = [r[j] for r in visor]
        s.cord("brass",trim,.004,6)
        for k in (1,3,5):
            p = visor[k][j]
            s.stud("lip",p,(side,0,-1),.0053,7)
        cut_socket(s,side)
        s.cord("tar",[(side*.007,.213,-.155),(side*.021,.208,-.151),
                      (side*.037,.211,-.146),(side*.061,.218,-.141),
                      (side*.077,.223,-.13)],[.005,.009,.009,.008,.003],7)
        s.cord("iron",[(side*.01,.174,-.16),(side*.037,.18,-.147),
                       (side*.071,.184,-.119),(side*.094,.198,-.088)],
               [.003,.005,.006,.003],6)
        # Hinge bolts in their own worn bands.
        s.cord(("tar","brass","gun"),[(side*x,.195,-.075) for x in (.083,.099,.106,.114)],
               [.038,.034,.029,.026],14,smooth=False)
        s.hoop("iron",(side*.113,.195,-.075),(0,.021,0),(0,0,.021),.0025,14,5)
        s.stud("brass",(side*.115,.195,-.075),(side,0,0),.011)
    # Unequal seawater valves. One keeps the sliding cover.
    for side in (-1,1):
        axis = cut_dir((side*.67,0,-.73))
        centre = (side*.073,.128,-.126)
        plank = (.729,0,side*.67)
        stem = [cut_sum(centre,axis,h) for h in (-.009,.003,.007,.014,.017)]
        s.cord(("tar","gun","brass","iron"),stem,
               [.027,.028,.027,.024,.022],16,smooth=False)
        s.cord("depth",[stem[-1],cut_sum(stem[-1],axis,.0007)],.0195,14)
        s.hoop("brass",stem[-1],cut_mul(plank,.018),cut_mul(CUT_Y,.018),.002,16,5)
        if side < 0:
            s.stud("patina",stem[-1],axis,.0125)
            s.stud("gun",cut_sum(stem[-1],axis,.0045),axis,.007)
        for i in range(5 if side>0 else 2):
            dy = (i-2)*.006 if side>0 else (i-.5)*.021
            radius = sqrt(.018**2-dy*dy)
            origin = cut_sum(cut_sum(stem[-1],CUT_Y,dy),axis,.003)
            s.cord("iron",[cut_sum(origin,plank,rx*radius) for rx in (-1,1)],.0016,5)
    def brim(p,t,j):
        x,y,z = p
        near = max(0,cos(t))
        return x, y+.014*sin(t)**2-.013*exp(-(t/.17)**2), z-.008*near
    peak = s.loft(("brass","iron","gun","gun","brass","gun"),
                  [(.214,.121,.15,0,-.012),(.22,.122,.152,0,-.012),
                   (.227,.12,.143,0,-.012),(.235,.116,.127,0,-.012),
                   (.251,.113,.119,0,-.012),(.254,.108,.118,0,-.012),
                   (.257,.104,.115,0,-.011)],27,cut=brim,angle=(-1.27,1.27),
                  both=True,smooth=False)
    s.cord("gun",peak[0],.003,6)
    for i in (2,6,10,13,17,21,25):
        s.stud("brass",peak[3][i],(peak[3][i][0]*8,.7,-.81),.0044,6)
    s.cord("iron",[(0,.158,-.176),(0,.181,-.174),(0,.205,-.17),
                   (0,.219,-.153),(0,.257,-.134)], [.004,.005,.007,.008,.003],7)


def cut_bodice(s):
    """Waxed sea jacket, breastbone ridge and lapped iron plates."""
    def wrinkles(p,t,j):
        x,y,z = p
        d = .0042*cos(7*t+1.67*j) + .0027*sin(13*t-.7*j)
        return x+d*sin(t),y+.008*sin(3*t+.57*j),z-d*cos(t)
    s.loft(("tar","harness","seal","seal","storm","seal","storm","seal",
            "storm","storm","storm","seal","seal","tar","seal","seal"),
           [(-.129,.151,.117),(-.097,.161,.12),(-.036,.164,.122),
            (.021,.158,.113),(.056,.172,.12),(.08,.168,.113),(.121,.173,.119),
            (.144,.177,.123),(.177,.18,.124),(.252,.197,.133),
            (.312,.203,.142),(.387,.215,.139),(.426,.214,.127),
            (.462,.201,.117),(.481,.174,.102),(.494,.133,.094),(.511,.088,.082)],
           28,cut=wrinkles,power=.91)
    # A shallow V lets the wearer double over the low belly.
    for j in range(3):
        y = .078+j*.051
        def lamina(p,t,k):
            x,h,z = p
            return x, h-.04*max(0.,cos(t))**3-.004*sin(t*7+j), z
        f = .185+.009*j
        r = .127+.008*j
        edge = s.loft(("brass","gun","gun","iron"),
                      [(y,f-.004,r-.003),(y+.006,f,r+.003),
                       (y+.019,f,r), (y+.066,f+.005,r+.003),
                       (y+.073,f-.002,r+.004)],
                      22,cut=lamina,angle=(-1.51,1.51),both=True)
        for k in (3,19):
            s.stud("brass",edge[2][k],(sin(k*.137-1.51),0,-cos(k*.137-1.51)),.0056,6)
    # The cuirass has a projecting central rib and recessed side plates.
    def breast(p,t,j):
        x,h,z = p
        centre = max(0,cos(t))**7
        return (x,h-centre*(.074-.013*j),
                z-(.044-.004*j)*exp(-abs(t)*5)-.0037*cos(9*t))
    chest = s.loft(("lip","gun","gun","gun","gun","gun","brass"),
                   [(.214,.201,.152),(.222,.209,.154),(.24,.21,.157),
                    (.291,.214,.164),(.356,.219,.164),(.399,.216,.147),
                    (.418,.205,.135),(.426,.201,.134)],
                   32,cut=breast,angle=(-1.39,1.39),both=True)
    for k in (4,10,16,22,28):
        s.cord("iron" if k==16 else "gun",[r[k] for r in chest],.005,6)
    for side in (-1,1):
        for j in (0,1,2):
            a = side*(.24+j*.086)
            path = []
            for i in range(9):
                t = i/8
                angle = a+side*(.56+.07*j)*t
                y = .208+.021*j+.121*t-.023*cos(angle)
                z = cut_arc(y,.215,.165,angle)
                path.append((z[0],z[1],z[2]-.008))
            s.cord("brass" if j==0 else "iron",path,
                   [.001,.003,.003,.004,.004,.004,.004,.004,.001],5)
        for j in (1,3,5):
            n = 16+side*(12 if j==3 else 14)
            s.stud("brass",chest[j][n],(side*.73,.04,-.66),.006)
        # Loose courses of twill in the gaps below each arm.
        for j in range(4):
            path = [cut_arc(.162+.043*j+.009*cos(t*4),.192+.006*j,.136+.005*j,side*t)
                    for t in (1.35,1.51,1.72,1.88,2.13,2.27)]
            s.cord("tar",path,.007,7)
    # Back frame of a diver's line reel. It stays behind the leather.
    s.shield("tar",(.073,.283,.129),CUT_X,CUT_Y,
             [(-.138,-.109),(.027,-.133),(.107,-.048),(.099,.099),
              (.025,.136),(-.079,.089)],.018,.16,"gun")
    for x in (-.033,.136):
        s.cord("brass",[(x,.149,.112),(x,.213,.147),(x,.355,.143),(x,.419,.101)],
               [.008,.011,.011,.009],8)
    for j in range(4):
        y = .193+.041*j
        s.cord("seal",[(-.159,y,.084),(-.099,y+.018,.136),(.063,y+.018,.147),
                       (.14,y,.095)],.009,6)


def cut_sling(s):
    """Hand-stitched shoulder belt, an eye for the chain and coils of sun-bleached line."""
    # The strap returns over the shoulder and runs to the opposite hip.
    route = [(-.153,-.039,-.089),(-.144,.052,-.099),(-.111,.131,-.139),
             (-.078,.174,-.166),(-.031,.235,-.202),(.012,.281,-.215),
             (.056,.336,-.181),(.103,.391,-.157),(.126,.441,-.106),
             (.158,.477,-.068),(.157,.49,-.011),(.161,.477,.059),
             (.143,.431,.11),(.116,.392,.145),(.067,.321,.159),
             (.014,.248,.157),(-.055,.178,.14),(-.097,.104,.116),
             (-.142,.022,.087),(-.153,-.034,.052)]
    cross = []
    for j,p in enumerate(route):
        if j<9:
            axis = cut_dir((.77,-.555,-.19+.051*j))
        elif j>11:
            axis = cut_dir((.88,-.548,-.077))
        else:
            axis = cut_dir((1,-.15,0))
        cross.append([cut_sum(p,axis,z) for z in (-.034,-.03,-.022,.022,.029,.034)])
    for k,material in enumerate(("tar","oak","harness","oak","tar")):
        s.grid(material,[r[k:k+2] for r in cross],both=True)
    for k in (0,5):
        edge = [r[k] for r in cross]
        s.cord("tar",edge,.0047,6)
        for j,(a,b) in enumerate(zip(edge,edge[1:])):
            if j in (8,9,10,11): continue
            shift = (-.005 if k else .005,-.003 if not k else .003,
                     .003 if j>11 else -.003)
            s.lacing("hemp",[cut_sum(cut_sum(a,cut_sum(b,a,-1),i/6),shift)
                             for i in range(6)],.001)
    # D-shaped buckle with a centre pin through the leather.
    strap = (.038,.312,-.204)
    x,y = (.029,-.021,.001),(.016,.022,.008)
    ends = [cut_sum(cut_sum(strap,x,i),y,j) for i,j in
            ((-1,-1),(1,-1),(1,.72),(.79,1),(-.79,1),(-1,.72))]
    s.cord("brass",ends,.0058,7,turn=True)
    s.cord("iron",[cut_sum(strap,x,-1),cut_sum(strap,x,1)],.0037)
    s.cord("lip",[strap,cut_sum(strap,y,1.17)],.0039)
    for j in (1,2,3,6,7,12,16,17):
        s.stud("brass",route[j],CUT_FRONT if j<9 else CUT_Z,.0062)
    # Four closed bights. The leading strand comes up under a pair
    # of leather ties and returns to a working ferrule on the hip side.
    for loop in range(4):
        w = .076+.011*loop
        points = []
        count = 88+loop*4
        for j in range(count):
            t = tau*j/count
            x = .158+w*.54*sin(t)+.004*sin(2*t+loop)
            y = .382+.101*cos(t)-.019*loop
            z = -.141+w*.79*sin(t)-.019*cos(t)-.004*loop
            points.append((x,y,z))
        s.hawser(points,.0093,10+loop,(.82,.08,-.57))
    for k in range(2):
        t = .015*k
        path = [(.124+t,.477,-.128+t),(.126+t,.491,-.157+t),
                (.134+t,.479,-.194+t),(.139+t,.438,-.218+t),
                (.142+t,.409,-.211+t),(.142+t,.391,-.186+t),
                (.141+t,.395,-.132+t)]
        s.cord("tar" if k else "harness",path,(.0089,.004),7,hint=(1,0,.62))
    s.stud("brass",(.154,.437,-.208),CUT_FRONT,.0064)
    s.hoop("iron",(.148,.417,-.209),(.017,0,.011),(0,.009,.001),.003,10,5)
    tail = [(.106,.262,-.194),(.123,.229,-.174),(.147,.223,-.168),(.162,.221,-.165)]
    s.cord(("hemp","hemp","gun"),tail,[.009,.008,.01,.009],8)
    s.hoop("brass",(.162,.221,-.165),(.004,0,.011),(0,.012,0),.0025,11,5)


def cut_cowl(s):
    """High collar, tide-stained red scarf and the bronze mantle clasp."""
    s.loft(("seal","gun","brass","gun","gun","brass"),
           [(.448,.148,.133),(.471,.156,.14),(.48,.16,.14),
            (.487,.153,.136),(.497,.149,.136),(.508,.143,.13),
            (.515,.139,.129)],24)
    # The loose end was cinched low on the left. Fabric bunches at
    # the clasp and fans out behind the hood, in four unequal wraps.
    def folds(p,t,j):
        x,y,z = p
        w = j/24
        front = max(0.,cos(t))
        sweep = sin(t-.46)
        throat = .027*sweep-.025*front*(1-w)-.009*cos(t*2+.3)
        curl = .007*sin(t*4+5*w)+.003*cos(t*10-8*w)
        gather = .0032*cos(9*t-6*w)+.005*sin(4*t+12*w)
        gather += .0031*sin(t*17+2.8*w)+.0023*cos(31*t+7*w)
        d = .91+.39*sin(t+.7)
        return (x+gather*sin(t),y+throat+curl*d,
                z-.014*front-gather*cos(t))
    wraps = s.loft(("oxblood","madder","madder","madder","oxblood","oxblood",
                    "oxblood","madder","madder","madder","oxblood","oxblood",
                    "oxblood","madder","madder","madder","madder","oxblood",
                    "oxblood","oxblood","madder","madder","madder","oxblood"),
                   [(.453,.149,.136),(.461,.16,.144),(.468,.169,.149),
                    (.476,.171,.151),(.482,.17,.148),(.484,.165,.144),
                    (.486,.16,.141),(.494,.172,.148),(.498,.177,.153),
                    (.505,.18,.154),(.51,.177,.151),(.514,.171,.146),
                    (.516,.167,.141),(.519,.169,.145),(.522,.174,.149),
                    (.53,.171,.148),(.538,.168,.146),(.544,.166,.144),
                    (.547,.161,.14),(.549,.156,.136),(.56,.158,.142),
                    (.564,.16,.144),(.569,.155,.143),(.574,.148,.139),
                    (.578,.135,.129)],72,cut=folds,caps=False)
    s.cord("oxblood",wraps[-1],.004,6,turn=True,hint=CUT_Y)
    # A bias-cut end wraps diagonally into the bronze pin. There is
    # daylight between the hem and the dark underscarf at the throat.
    knot = []
    for j in range(8):
        v = j/7
        row = []
        for i in range(46):
            u = i/45
            a = -.992+3.712*u
            b = .008*cos(5.17*a+2.57*v)+.004*sin(11*a-6*v)
            d = .017*sin(4.44*v)+.006*sin(13.71*v+a)
            p = cut_arc(.459+.104*u+.048*v+.014*sin(a+.33)+b,
                        .176+d*.59,.156+d,a,0,-.013)
            row.append(p)
        knot.append(row)
    s.grid(("oxblood","madder","madder","madder","madder","oxblood","oxblood")[::-1],
           [r[::-1]for r in knot],both=True)
    s.cord("oxblood",knot[0],.0024,6)
    s.lacing("madder",[cut_sum(p,CUT_FRONT,.0027) for p in knot[1]],.0012)
    fan = []
    for j in range(17):
        u = j/16
        row = []
        for i in range(29):
            t = i/28
            crease = cos(17*t+1.84*u+sin(u*5.4+t))
            ruffle = cos(31*t-3.1*u)
            p = (-.028-.131*t-u*(.078+.018*t)+.0047*ruffle,
                 .503-.171*u-.047*sin(t*pi)+.052*t+.016*cos(3*u+9*t)+
                 .0047*ruffle+.0054*sin(27*t+1.4*u),
                 -.172+.079*t*t-.014*crease-.016*sin(pi*u)-.007*ruffle)
            row.append(p)
        fan.append(row)
    s.grid("madder",fan,both=True)
    s.cord("oxblood",[r[-1] for r in fan],.006,6)
    s.cord("oxblood",fan[-1],.004,6)
    s.lacing("harness",[cut_sum(p,CUT_FRONT,.0023)for p in fan[-2]],.0014)
    p = (-.151,.411,-.167)
    s.cord(("tar","gun","brass"),[cut_sum(p,CUT_FRONT,z) for z in (-.023,.002,.013,.017)],
           [.041,.046,.039,.037],16)
    s.hoop("lip",cut_sum(p,CUT_FRONT,.019),(.035,0,0),(0,.035,0),.0032,16,6)
    s.shield("patina",cut_sum(p,CUT_FRONT,.022),(-1,0,0),CUT_Y,
             [(0,-.029),(.021,.002),(.016,.025),(0,.016),(-.016,.025),(-.021,.002)],
             .003,.13,"iron")
    s.cord("bone",[(-.158,.445,-.193),(-.151,.425,-.201),(-.144,.377,-.193)],
           [.006,.004,.0014],7)


def cut_reel(s):
    """Back-mounted winch. Local Z is the revolving drum spindle."""
    s.cord(("gun","brass","gun","tar","gun","brass","gun"),
           [(0,0,z) for z in (-.025,-.012,-.005,.006,.051,.056,.063,.071)],
           [.037,.088,.102,.069,.069,.094,.1,.049],24)
    for i in range(5):
        z = .008+i*.009
        path = [(.079*cos(tau*j/24),.079*sin(tau*j/24),z+.001*sin(4*tau*j/24))
                for j in range(24)]
        s.cord("hemp" if i%2 else "harness",path,.007,6,turn=True)
    s.hoop("gun",(0,0,.07),(.097,0,0),(0,.097,0),.008,23,6)
    s.hoop("brass",(0,0,.076),(.082,0,0),(0,.082,0),.004,22,5)
    for i in range(8):
        t = i*tau/8
        u,v = (cos(t),sin(t),0),(-sin(t),cos(t),0)
        points = [(a*cos(t),a*sin(t),z) for a,z in
                  ((.019,.091),(.049,.084),(.084,.078),(.096,.071))]
        s.cord("brass" if not i%2 else "gun",points,
               [(.012,.009),(.008,.006),(.008,.005),(.012,.006)],6,hint=v)
        s.stud("iron",points[-1],CUT_Z,.0048)
    s.cord(("gun","brass","patina"),[(0,0,z) for z in (.055,.089,.092,.102)],
           [.039,.033,.031,.023],14,smooth=False)
    s.stud("iron",(0,0,.1),CUT_Z,.014,7)
    s.cord("tar",[(0,.009,.101),(.009,.051,.104),(.006,.069,.113),
                  (.006,.069,.129)], [.008,.007,.012,.009],7)
