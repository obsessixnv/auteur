"""Segmented carapace, whalebone corset and the reliquary over the salt heart."""
from math import cos as widCos, sin as widSin, pi as widPi
from random import Random as widRandom
from widow_carve import widCarving, widAdd, widAlong, widArc, widMix


def widHaunch():
    """The remains of a giant crab, still carrying the skirts of a woman."""
    m = widCarving()
    m.rod("hide",[(0,.018,-.53,.28,.20),(0,.045,-.38,.49,.282),
                  (0,.056,-.11,.671,.386),(0,.044,.27,.711,.392),
                  (0,-.021,.76,.553,.363),(0,.015,1.08,.352,.225),
                  (0,.118,1.31,.154,.115)],14)
    for i in range(5):
        z = -.16+i*.265
        w = .71-.026*i-.012*i*i
        c = .094-.016*i
        m.rod("shell",[(0,c,z-.215,w*.77,w*.41),(0,c,z-.11,w,w*.46),
                       (0,c-.021,z+.046,w*1.094,w*.53),
                       (0,c-.045,z+.133,w*1.071,w*.516),
                       (0,c-.076,z+.202,w*.96,w*.384)],12)
        m.rod("bone",[(0,c-.03,z+.094,w*1.101,w*.534),
                      (0,c-.042,z+.128,w*1.081,w*.529)],12,ends=False)
        for side in (-1,1):
            p = (side*w*.99,c-.067,z+.043)
            m.thorn("shell",p,widAdd(p,(side*.135,.031,.13)),
                    widAdd(p,(side*.130,.072,.363)),.086,6,ratio=.55)
    for side in (-1,1):
        for j in range(3):
            p = (side*(.56+.04*(j==1)),-.042,(-.35,.202,.64)[j])
            m.oval("shell",p,(.216,.224,.205),9,5)
            m.ring("iron",widAdd(p,(side*.103,0,0)),(side,0,0),.166,.021,10,4)
        for i in range(3):
            x = side*(.091+.12*i)
            p = (x,.011,-.23)
            m.thorn("hide",p,widAdd(p,(side*.115,-.26,-.148)),
                    widAdd(p,(side*.158,-.553,-.113)),.124,7,ratio=.57)
    m.rod("sail",[(0,-.214,0,.544,.44),(0,-.012,0,.59,.489),
                  (0,.211,.024,.611,.479),(0,.442,.059,.462,.32)],
          20,wave=.055,mod=8)
    return m


def widBodice():
    m = widCarving()
    # Wet fluted bodice, high back and a dropped, forward neck.
    m.rod("sail",[(0,-.111,.087,.592,.461),(0,.09,.028,.656,.468),
                  (0,.264,.021,.573,.418),(0,.485,.018,.438,.319),
                  (0,.684,.029,.371,.282),(0,.916,.046,.389,.297),
                  (0,1.14,.047,.455,.342),(0,1.39,.033,.565,.388),
                  (0,1.667,.019,.634,.403),(0,1.841,.018,.704,.355),
                  (0,1.985,.030,.548,.316),(0,2.067,.026,.338,.276)],
          28,wave=.029,mod=11)
    m.rod("hide",[(0,1.921,.009,.336,.261),(0,2.12,-.033,.206,.179),
                  (0,2.284,-.11,.16,.152),(0,2.411,-.191,.144,.146),
                  (0,2.546,-.219,.15,.142)],16)
    for side in (-1,1):
        # The far end of each cable is buried behind the animated portrait.
        for j in range(5):
            x = .044+.042*j
            m.rod("bone" if j%2==0 else "shell",
                  [(side*(x+.112),1.98,-.169+.043*j,.045,.02),
                   (side*x,2.121,-.213+.027*j,.021,.017),
                   (side*x*.77,2.322,-.291+.028*j,.018,.015),
                   (side*x*.69,2.514,-.327+.022*j,.018,.018)],6)
        # Extruded corset stays continue right around the waist.
        for i in range(7):
            a = .20+i*.398
            path = []
            for y,w,d,z in ((.09,.635,.471,.03),(.41,.488,.357,.021),
                            (.704,.39,.295,.035),(.906,.406,.317,.052),
                            (1.113,.47,.353,.054),(1.344,.574,.399,.046)):
                path.append((side*(w+.012)*widSin(a),y,z-(d+.007)*widCos(a)))
            m.wire("shell" if i%2 else "hide",path,[.047,.034,.027,.030,.033,.045],7)
            if i<4:
                m.wire("bone" if i==0 else "iron",[widAdd(p,(0,0,-.024)) for p in path],
                       [.006,.009,.008,.009,.010,.008],5)
        for j in range(6):
            y = .32+.104*j
            p = (side*(.112-.009*j),y,-.385+.031*j)
            q = (-side*(.094-.006*j),y+.066,-.364+.029*j)
            m.wire("bronze",widArc(p,widAdd(widMix(p,q,.5),(0,-.008,-.049)),q,4),.007,5)
            m.oval("iron",p,.014,7,4)
        # A ship's breast hook over each collarbone.
        m.rod("shell",[(side*.146,1.887,-.266,.057,.05),
                       (side*.322,1.966,-.237,.104,.086),
                       (side*.594,1.967,-.092,.157,.157),
                       (side*.748,1.873,.011,.182,.194),
                       (side*.896,1.852,.124,.091,.077)],9,guide=(0,1,0))
        m.thorn("bone",(side*.461,1.937,-.131),(side*.749,2.091,-.063),
                (side*.973,2.237,.119),.077,7,ratio=.55)
        for j in range(4):
            p = (side*(.345+.103*j),1.924,-.267+.036*j)
            q = (side*(.268+.135*j),2.105,.056+.056*j)
            r = (side*(.274+.182*j),2.318-.049*j,.359+.104*j)
            m.thorn("shell" if j%2==1 else "bone",p,q,r,.075,6,ratio=.44)
        for i in range(5):
            p = (side*(.356+.067*i),1.240+.154*i,-.168)
            path = [p,(side*(.523+.057*i),1.12+.166*i,.012),
                    (side*(.510+.025*i),1.13+.174*i,.26),(side*.165,1.177+.168*i,.41)]
            m.rod("shell" if i%3 else "bone",[(*v,.061,.041) for v in path],7,guide=(0,1,0))
    for j in range(3):
        y = .516+.139*j
        m.band("lace" if j!=1 else "iron",(0,y,.031),(0,y+.076,.034),
               (.459-.016*j,.34-.008*j),18,flare=1.029)
    # A ribbed Elizabethan ruff behind the jaw.
    rows = []
    for i in range(5):
        t = i*.25
        row = []
        for j in range(51):
            a = (j/25-1)*1.99
            fold = widCos(33*a)*.059*t
            r = .268+.264*t+fold
            row.append((widSin(a)*r,1.965+t*(.389-.111*abs(a))+fold*.78,widCos(a)*r-.024))
        rows.append(row)
    m.mesh("lace",rows,double=True)
    m.wire("bone",rows[-1],.008,4)
    return m


def widNiche():
    """Dark recessed valves and wet tissue left behind when the shell opens."""
    m = widCarving()
    m.oval("jet",(0,1.46,-.337),(.488,.535,.103),18,11)
    m.oval("gill",(0,1.48,-.395),(.406,.493,.111),18,11)
    for side in (-1,1):
        for i in range(10):
            a = (i-4.5)*.303
            c,s = widCos(a),widSin(a)
            p = (side*.415*c,1.48+.515*s,-.376)
            q = (side*.331*c,1.48+.391*s,-.506)
            r = (side*.163*c,1.48+.234*s,-.469)
            m.rod("gill" if i%3!=1 else "hide",
                  [(*p,.055,.049),(*widMix(p,q,.51),.052,.049),
                   (*q,.041,.046),(*r,.014,.021)],7,guide=(0,1,0))
            if i%3==0:
                m.limpet(q,(side*.44,s*.4,-.78),.023,6)
            m.thorn("bone",widMix(p,q,.53),widAlong(q,(side*.24,s*.31,-.80),.056),
                    widAlong(r,(side*.2,s*.23,-1),.115),.018,5)
    return m


def widHeart():
    """The harpoon socket moves with this entire piece, including the tether."""
    m = widCarving()
    rng = widRandom(386)
    m.rod("glass",[(0,-.297,.043,.012,.014),(0,-.194,-.004,.111,.095),
                   (0,-.087,-.024,.183,.156),(0,.049,-.054,.211,.159),
                   (0,.166,-.044,.156,.118),(0,.229,-.01,.094,.084),
                   (0,.276,.012,.011,.009)],11,smooth=False,twist=.42)
    # An offset central cleave and the shorter crystals behind it.
    for i in range(11):
        a = i*2*widPi/11
        x,y = widCos(a),widSin(a)
        r = rng.uniform(.026,.057)
        m.rod("glass",[(x*.092,y*.129,.123,r*.52,r*.58),
                       (x*.151,y*.175,.049,r,r),
                       (x*.18,y*.247,-.063,r*.94,r*.82),
                       (x*.208,y*.282,-.095,r*.18,r*.16)],
              5,smooth=False)
    m.rod("glass",[(0,-.246,-.11,.011,.009),(-.04,-.083,-.151,.062,.047),
                   (-.018,.069,-.186,.071,.053),(.01,.173,-.142,.022,.03),
                   (.035,.213,-.097,.004,.004)],5,smooth=False)
    # The iron eye is the physical end of the chain.
    m.ring("iron",(0,.001,-.242),(0,0,-1),.099,.019,20,7)
    for s in (-1,1):
        m.band("iron",(s*.109,.007,-.229),(s*.166,.009,-.111),.023,8)
    for j in range(6):
        a = j*1.047
        x,y = widCos(a),widSin(a)
        m.rod("gill" if j%2==0 else "shell",
              [(x*.09,y*.15,.021,.044,.038),(x*.112,y*.134,.156,.056,.046),
               (x*.143,y*.107+.081,.421,.032,.022),(x*.149,y*.093+.151,.59,.017,.017)],7)
    return m


def widLatch(side):
    """One of two opposed valves. Its hinge runs up the side of the chest."""
    m = widCarving()
    def point(a,t):
        # Each radial slat begins at the heart, turns back, and ends
        # on a curve around the side seam.
        h = widSin(a)
        w = widCos(a)
        x = .009+.199*w+t*(.399*w+.025)
        y = 1.482+(.307+.232*t)*h
        z = -.627+.287*t*t-.054*h*h*(1-t)
        return side*x,y,z
    grids = []
    for j in range(12):
        t = j/11
        row = []
        for i in range(37):
            a = (i/18-1)*1.539
            x,y,z = point(a,t)
            row.append((x,y,z+.016*widCos(a*21)))
        grids.append(row)
    m.mesh("shell",grids,double=True)
    rim = [point((i/18-1)*1.536,0) for i in range(37)]
    m.wire("bone",rim,.033,7)
    m.wire("bronze",[widAdd(p,(side*.006,0,-.031)) for p in rim],.009,5)
    for i in range(11):
        a = (i/5-1)*1.435
        path = [point(a,j/6) for j in range(7)]
        path[0] = widAdd(path[0],(side*.006,.01*widCos(i),-.006))
        m.rod("bone" if i%2==0 else "shell",[
            (*widAdd(p,(0,0,-.016)),r,r*.61) for p,r in zip(path,(.021,.041,.044,.041,.038,.033,.016))],
            n=6,guide=(0,1,0))
        if i%2==1:
            p = widAdd(path[4],(0,0,-.049))
            m.limpet(p,(side*.61,0,-.64),.034,7,"iron","bronze")
    # Narrow fingers over the heart peel back to uncover the blue facets.
    for i in range(-3,4):
        t = i/3
        a = t*1.231
        root = point(a,.203)
        ring = point(a,0)
        shoulder = (side*(.184-.099*t*t),1.481+.223*t,-.684+.038*t*t)
        tip = (side*(.136-.112*t*t),1.481+.184*t,-.726+.040*t*t)
        m.rod("shell" if i%2 else "bone",[(*root,.035,.024),(*ring,.037,.026),
              (*shoulder,.028,.022),(*tip,.008,.009)],6,guide=(0,1,0))
    # Hinged fittings at the shoulder and lower ribs.
    for h in (1.212,1.792):
        m.band("iron",(side*.488,h-.103,-.211),(side*.488,h+.094,-.211),.083,10)
        m.oval("bronze",(side*.488,h-.108,-.211),.071,9,5)
    return m


def widSabot(side):
    """Outer shell plates rip at the heart and hang from the lower stays."""
    m = widCarving()
    for i in range(5):
        x = side*(.314+.051*i)
        y = 1.274+.14*i
        p = (side*(.253+.068*i),.742+.036*i,-.216+.083*i)
        q = (side*(.36+.077*i),.966+.037*i,-.347+.101*i)
        middle = (side*(.418+.061*i),1.096+.051*i,-.426+.092*i)
        r = (x,y,-.523+.073*i)
        m.rod("shell",[
            (*p,.043,.045),(*q,.068,.049),(*middle,.094,.044),
            (*widMix(middle,r,.67),.076,.041),(*r,.009,.008)],8,
            smooth=False,guide=(1,0,0))
        m.wire("bone",[widAdd(p,(0,0,-.038)),widAdd(q,(0,0,-.048)),
                       widAdd(middle,(0,0,-.043)),widAdd(r,(0,0,-.004))],
               [.009,.014,.016,.004],5)
    return m


def widApron(hem=False):
    """A narrow train of torn velvet below the clasp, mounted at the hips."""
    m = widCarving()
    for layer in (-1,0,1):
        rows = []
        for j in (range(6,12) if hem else range(7)):
            t = j/11
            row = []
            for i in range(17):
                u = i/8-1
                width = .289+.109*t
                fray = .087*widCos(i*1.1+layer)+.116*widCos(i*3.23)
                drop = 1.652-.204*abs(layer)-.138*u*u+t**9*fray
                x = u*width+layer*(.307+.164*t)+.087*t*widSin(t*4.4+.41*layer)
                y = .074*u*u-t*drop
                z = (.094*abs(layer)+.12*u*u-.163*widSin(2.94*t)
                     +(.034+.04*t)*widSin(11*u+1.3*t+layer)-.153*t*t)
                # A continuous warp line for the moving hem. Fold the upper
                # layer over the joint, leaving no rigid cut across the cloth.
                if j==6:
                    y = -.894 if hem else -.972-.049*widCos(i*1.117+layer)-.041*widCos(3.21*i)
                    z = -.111 if hem else -.175+.034*widSin(1.248*i)+.053*layer*layer
                if hem:
                    y += .894
                    z += .111
                row.append((x,y,z))
            rows.append(row)
        uv = [[(i/16,(j+(6 if hem else 0))/11) for i in range(17)] for j in range(len(rows))]
        m.mesh("sail" if layer else "lace",rows,double=True,uv=uv)
        for edge in (0,-1):
            path = [r[edge] for r in rows]
            m.wire("hide" if layer else "bone",path,.009 if layer else .007,4)
        if not hem:
            m.wire("hide",rows[-1],.011,5)
            for i in (0,3,7,10,14):
                p = rows[-2][i]
                q = rows[-1][i]
                rivet = widAdd(q,(0,.039,-.012))
                m.oval("bronze",rivet,.012,6,4)
                m.thorn("sail",p,q,widAdd(q,(.03,-.092-.034*widCos(i*.78),-.049)),.033,4,ratio=.38)
            continue
        for i in (0,4,9,15):
            p = rows[-2][i]
            q = rows[-1][i]
            r = widAdd(q,(.056,-.114-.068*widCos(i),.046))
            m.thorn("sail",p,q,r,.025,4,ratio=.22)
    if hem:
        return m
    m.rod("iron",[(0,-.161,-.102,.003,.008),(0,-.053,-.073,.086,.029),
                  (0,.007,-.013,.115,.038),(0,.083,.012,.054,.042)],8,smooth=False)
    return m
