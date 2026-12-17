"""Her train. Each rib is a scarred oak frame with a different broken end."""
from math import cos as widCos, sin as widSin, pi as widPi
from random import Random as widRandom
from widow_carve import widCarving, widAdd, widAlong, widArc, widMix, widMul, widSub, widUnit


def widKeel():
    m = widCarving()
    stations = [(0,-.212,.57,.239,.116),(0,.393,.477,.254,.177),
                (.041,1.132,.539,.199,.158),(.054,1.607,.764,.177,.169),
                (.073,1.894,1.074,.146,.138),(.241,2.127,1.659,.114,.117),
                (.338,2.417,2.202,.109,.106)]
    m.rod("oak",stations,8,smooth=False)
    for s in (-1,1):
        m.rod("iron",[(x+s*w*.87,y,z,w*.176,d*.64) for x,y,z,w,d in stations],
              6,smooth=False)
        for i in range(6):
            y = .173+.236*i
            p = (s*(.154-.017*i),y,.366+.032*i)
            q = (s*(.517+.037*i),y+.08,.513+.086*i)
            r = (s*(.326+.095*i),y+.204,1.066+.167*i)
            m.rod("oak" if i%2 else "shell",
                  [(*p,.083,.086),(*q,.094,.069),(*r,.061,.041)],6,smooth=False)
            m.thorn("bone" if i%3==1 else "shell",q,r,widAdd(r,(-s*.126,.203,.342)),.058,6)
    for j in range(5):
        p = stations[-1]
        q = widAdd(p,(.031*widSin(j*4),.117+.081*widCos(j),.13))
        r = widAdd(q,(.103*widCos(j),.184*widSin(j*4),.102+.186*widSin(j*2.7)))
        m.thorn("oak",p[:3],q,r,.053,5,ratio=.64)
    # Pinned vertebrae protrude through the waterlogged timber.
    for j in range(7):
        a,b = stations[j-1 if j else 0],stations[j]
        p = widMix(a,b,.64)
        p = widAdd(p,(0,.032,a[-1]*.83))
        m.limpet(p,(.016,.26,1),.072,8,"iron","bronze")
    return m


def widFrame(side,j,t):
    """Broken frames of a single, flaring hull, radiating away from her spine."""
    ends = (
        ((1.142,3.407,1.691),(1.763,3.586,1.773),(2.249,2.927,1.624),
         (2.502,2.647,1.413),(2.879,1.996,1.426)),
        ((1.307,3.662,1.391),(1.685,3.022,1.903),(2.137,3.126,1.843),
         (2.654,2.661,1.642),(2.428,2.082,1.288)),
    )[int(side>0)]
    x,y,z = ends[j]
    # The outer frames spring from lower vertebrae.
    root = (side*(.167+.037*j),1.389-.241*j,.411+.061*j)
    knee = (side*(.675+.229*j),1.612-.206*j,.765+.139*j)
    bend = (side*(x-.426+.114*j),y-.939+.153*j,z-.413)
    tip = (side*x,y,z)
    a = widMix(widMix(root,knee,t),widMix(knee,bend,t),t)
    b = widMix(widMix(knee,bend,t),widMix(bend,tip,t),t)
    return widMix(a,b,t)


def widHull(side):
    m = widCarving()
    rng = widRandom(70771+side)
    for j in range(5):
        path = [widFrame(side,j,i/9) for i in range(10)]
        radii = [(.128-.006*j)*(.98+.064*widSin(i*2.16)-.35*i/9)
                 for i in range(10)]
        m.rod("oak",[(*p,r,r*.767) for p,r in zip(path,radii)],
              8,smooth=False,guide=(0,0,1))
        m.wire("bone" if j%2==0 else "iron",
               [widAdd(p,(side*r*.28,0,-r*.91)) for p,r in zip(path,radii)],
               [.036-i*.0021 for i in range(10)],5,smooth=False)
        for i in (3,6,8):
            p = path[i]
            q = widMix(p,path[i+1],.22)
            r = radii[i]
            m.band("iron",p,q,(r*1.01,r*.81),8,guide=(0,0,1),smooth=False)
            m.oval("bronze",widAdd(widMix(p,q,.5),(0,0,-r*1.11)),.021,6,4)
        # A splintered, hollow cut with uneven lengths of surviving grain.
        p,q = path[-2:]
        d = widUnit(widSub(q,p))
        for i in range(6):
            t = i*widPi/3
            root = widAdd(widMix(p,q,.78),(.042*widCos(t),-.024,.053*widSin(t)))
            mid = widAlong(root,d,.104)
            top = widAlong(mid,d,rng.uniform(.076,.331))
            top = widAdd(top,(rng.uniform(-.041,.051),0,rng.uniform(-.024,.071)))
            m.thorn("oak" if i!=1 else "bone",root,mid,top,rng.uniform(.021,.048),5,ratio=.61)
        # Old rigging trails between the shattered tops.
        if j>0:
            a = widFrame(side,j-1,.814+.052*(j%3))
            b = widFrame(side,j,.916-.032*(j%2))
            c = widAdd(widMix(a,b,.5),(0,-.533-.062*j,.024))
            m.wire("hide",widArc(a,c,b,10),.011,4)
            if j in (1,3):
                q = widMix(a,b,.5)
                m.wire("bronze",widArc(a,widAdd(c,(.014,.178,.035)),b,10),.007,4)
                m.ring("iron",widMix(c,q,.5),(0,0,1),.081,.015,11,5)
    # Curved wale pieces run across the frames, tied on with old iron.
    for k in range(2):
        line = []
        for j in range(5):
            p = widFrame(side,j,.543+.177*k-.034*j)
            line.append(widAdd(p,(0,.015,.076)))
        m.rod("oak",[(*p,.076-.009*k,.041) for p in line],7,
              guide=(0,1,0),smooth=False)
        m.wire("iron",[widAdd(v,(0,.066,.006)) for v in line],.021,5)
    # Torn panels between some frames, tapered to leave open sky between the tips.
    for j in range(4):
        rows = []
        for i in range(9):
            v = i/8
            row = []
            for k in range(7):
                u = k/6
                rag = .086*widSin(k*2.01+j*2.41+side)+.035*widCos(k*2.78)
                high = .856-.081*(j%3)+rag-.118*widSin(u*widPi)
                t = .284+(high-.284)*v
                p = widMix(widFrame(side,j,t),widFrame(side,j+1,t),u)
                row.append(widAdd(p,(0,-.028*widSin(u*6+v*9),.041+.078*widSin(u*widPi))))
            rows.append(row)
        m.mesh("sail",rows,double=True,
               tear=lambda i,k: (i+2*k+j+side)%8==4 and k>3)
        m.wire("hide",rows[-1],.013,5)
    return m


def widDrape(side):
    """Storm-torn sail hanging from the lower wale. One body on each side."""
    m = widCarving()
    rows = []
    rng = widRandom(623+side)
    lengths = [2.26+.284*widCos(1.7*i)+.191*widSin(i*2.1+side)
               +rng.uniform(-.176,.176) for i in range(27)]
    for j in range(14):
        t = j/13
        row = []
        for i in range(27):
            u = i/26
            x = side*(-.913+1.828*u+.574*t*widSin(2.91*u-.46))
            fold = widCos(u*32+4*t+side)
            hem = (lengths[i]-2.13)*t**4
            y = .204-.421*u-(2.128+.124*fold-.492*u)*t-hem
            z = .037-.138*u+.881*t+(.034+.106*t)*fold
            row.append((x,y,z))
        rows.append(row)
    def tear(i,j):
        return ((i+1)%7==0 and j>=7+(i%5) or
                i in (4,13,16,24) and j in (5,6,7) or
                i in (1,2,9,10,19,21) and j>=10+(i%2) or
                (i+j*3+side)%29==1 and j>4)
    m.mesh("sail",rows,double=True,tear=tear)
    for i in (0,26):
        line = [r[i] for r in rows]
        m.wire("lace",line,.027,6)
    for i in (1,3,7,12,17,23,25):
        a,b = rows[9][i],rows[-1][i]
        c = widAdd(b,(side*(.123+.145*widSin(i)),-.169-.227*widCos(i),.227))
        m.thorn("sail",a,b,c,.041,4,ratio=.21)
    # Brass deadeye on the torn outer edge with its surviving lanyard.
    p = rows[6][-1]
    m.ring("bronze",p,(0,0,-1),.099,.028,13,6)
    q = widAdd(p,(side*.254,-.74,.236))
    m.wire("hide",widArc(p,widAdd(p,(side*.027,-.281,-.091)),q,8),.013,5)
    m.ring("iron",q,(.11,0,1),.057,.011,10,5)
    return m


def widVeil(side):
    """Pinned behind the comb, hem cut through in ragged strands."""
    m = widCarving()
    rows = []
    for j in range(15):
        t = j/14
        row = []
        for i in range(18):
            u = i/17
            r = .11*t*widSin(2.17*t+u*5)+.07*widSin(28*u+.61*side)
            x = side*(.17*(u-.5)+(.55*u+.102+r)*t)
            y = .031*u-t*(1.454-.238*u)+t**7*(.124*widCos(i*2.07)+.043*widSin(1.17*i))
            z = .31*(.5-u)+1.143*t+.122*widSin(u*18+2.47*t)*t
            row.append((x,y,z))
        rows.append(row)
    m.mesh("sail",rows,double=True,
           tear=lambda i,j: ((4*i+5*j)%21==2 and j>6 or
                             i in (3,8,11,15) and j>7+i%5))
    for k in (0,17):
        line = [r[k] for r in rows]
        m.wire("hide",line,.009,5)
        for p in line[4:11:2]:
            m.oval("bone",p,.011,6,4)
    for i in (1,5,9,12,16):
        p = rows[-3][i]
        q = rows[-1][i]
        m.thorn("sail",p,q,widAdd(q,(.139,-.143,.181)),.033,4,ratio=.31)
    return m


def widSleeve():
    """A split mourning streamer suspended from either elbow."""
    m = widCarving()
    rows = []
    for j in range(9):
        t = j/8
        row = []
        for i in range(9):
            u = i/8-.5
            width = .183+.154*t
            x = u*width+.069*t*widSin(t*4.86)
            y = -.805*t+.162*t**4*widSin(2.19*i)
            z = .085+.316*t+(.026+.038*t)*widSin(13*u+2.8*t)
            row.append((x,y,z))
        rows.append(row)
    m.mesh("lace",rows,double=True,tear=lambda i,j: i in (2,6) and j>4)
    m.wire("hide",[row[-1] for row in rows],.01,4)
    return m
