"""Wheel-worn paving and the old casting pit in the Widow's Ward."""
from math import atan, ceil, cos, hypot, pi, sin, tau
from random import Random

from keep_districts import fixture
from keep_houses import Joiner
from stone import Mapped


class Wash(Mapped):
    """Reuse the cobbles beneath each wheel. Only tint and wetness change."""

    def __init__(self):
        super().__init__('pave')

    def stain(self, site, pts, h, ox, oz):
        x,z = (sum(row)/len(row) for row in zip(*pts))
        for a,b,c,d,lo,hi in site.ground:
            if a<=x<=c and b<=z<=d:
                # Match the local UV origin of each 64 m slab in Plan.floor.
                grade = hypot(d-b,hi-lo)/(d-b)
                width = (c-a)/ceil((c-a)/64)
                depth = (d-b)/ceil(grade*(d-b)/64)
                u = a+width*((x-a)//width+.5)
                v = b+depth*((z-b)//depth+.5)
                coords = [((a-u)/self.scale+.5,(b-v)*grade/self.scale+.5) for a,b in pts]
                self.mesh.face([(a-ox,site.elevation(a,b)+h,b-oz) for a,b in pts],uv=coords)
                return
        raise ValueError(f'No paving at {x},{z}')

    def export(self, name, desc):
        self.save('keep_'+name,desc)


class Street:
    """Place inlays directly on the same ruled planes as the walkable slabs."""

    def __init__(self, district):
        self.site = district
        self.rng = Random(26061)
        self.parts = {}
        self.wet = {}

    def face(self, mat, h, pts):
        (x,z),(u,v),(a,b) = pts[:3]
        if (u-x)*(b-z) > (v-z)*(a-x):
            pts = pts[::-1]
        key = round(x/36), round(z/36)
        if mat=='wet':
            if key not in self.wet:
                self.wet[key] = Wash()
            self.wet[key].stain(self.site,pts,h,36*key[0],36*key[1])
            return
        if key not in self.parts:
            self.parts[key] = Joiner()
            self.parts[key].offset = -36*key[0],0,-36*key[1]
        self.parts[key].face([(x,self.site.elevation(x,z)+h,z) for x,z in pts],mat)

    def tile(self, mat, h, x, z, width, length, angle=0):
        u,v = width*.5, length*.5
        c,s = cos(angle),sin(angle)
        self.face(mat,h,[(x+a*c-b*s,z+a*s+b*c) for a,b in
                         ((-u,-v),(u,-v),(u,v),(-u,v))])

    def line(self, mat, h, start, end, width):
        x,z = start
        u,v = end
        k = width*.5/hypot(v-z,u-x)
        a,b = (v-z)*k,(x-u)*k
        self.face(mat,h,[(x-a,z-b),(u-a,v-b),(u+a,v+b),(x+a,z+b)])

    def build(self):
        from causeway import DEPTH
        for (i,j),m in sorted(self.wet.items()):
            k = fixture(self.site,f'paving_damp_{i}_{j}',lambda:m,36*i,0,36*j)
            self.site.lines += [f'{k}.colour .617 .581 .514',f'{k}.roughness .401',
                                f'{k}.relief {DEPTH}']
        for (i,j),m in sorted(self.parts.items()):
            fixture(self.site,f'paving_{i}_{j}',lambda:m,36*i,0,36*j)


def route():
    """Two cartways part around the bell house and climb towards their watch."""
    for i in range(25):
        yield 3.38,132.016-i*.709,0
    for i in range(1,37):
        a = i*pi/72
        yield 3.38+14*(1-cos(a)),115-14*sin(a),a
    yield 19,101,pi/2
    for i in range(1,14):
        a = (13-i)*pi/26
        yield 24-5*(1-cos(a)),96+5*sin(a),a
    for i in range(1,33):
        yield 24,96-i*.625,0
    for i in range(1,16):
        a = i*pi/30
        yield 24+5.8*(1-cos(a)),76-5.8*sin(a),a
    for i in range(1,22):
        yield 29.8+i*13/21,70.2,pi/2
    for i in range(1,17):
        a = (16-i)*pi/32
        yield 49-6.2*(1-cos(a)),64+6.2*sin(a),a
    for i in range(1,61):
        yield 49,64-.586*i,0


def ruts(street,sign):
    rng = street.rng
    for wheel in (-1,1):
        previous = None
        for i,(x,z,t) in enumerate(route()):
            def spot(d):
                return sign*(x+d*cos(t)), z+d*sin(t)
            phase = .255*i+1.173*sign
            centre = wheel*.871+.147*sin(.4*phase)+.053*sin(phase)+rng.uniform(-.041,.041)
            w = rng.uniform(.72,1.173)
            # Pale mortar breaks up along the lip. The saturated centre is
            # polished by iron wheels and vanishes where the road was relaid.
            row = spot(centre-.149*w),spot(centre+.169*w)
            fade = max(0,(6-i)*.122,(i-193)*.063)
            if previous and rng.random()>.082+fade:
                def edge(j,side):
                    a,b = previous[j],row[j]
                    points = [a]
                    for k in range(1,5):
                        u = k*.2
                        q = rng.uniform(-.069,.107)*side
                        points.append((a[0]+u*(b[0]-a[0])+q*sign*cos(t),
                                       a[1]+u*(b[1]-a[1])+q*sin(t)))
                    return points+[b]
                right,left = edge(1,1),edge(0,-1)
                for k in range(5):
                    a,b = left[k:k+2]
                    d,c = right[k:k+2]
                    street.face('wet',.006,[a,b,c,d])
                    if rng.random()<.426:
                        u,v = (a,b) if rng.random()<.5 else (d,c)
                        mat = rng.choice(('ashlar','grey','ashlar','lead','stone'))
                        street.line(mat,.010,u,v,rng.uniform(.012,.065))
            previous = row


def runoff(street,x,z,turn,width,length):
    """A low pocket of wet stones with a feathery edge."""
    def p(i):
        a = tau*i/31
        r = 1+.17*sin(a*5+turn)+.11*sin(a*8)+.16*sin(a*13)
        u,v = width*r*cos(a),length*r*sin(a)
        return x+u*cos(turn)-v*sin(turn),z+u*sin(turn)+v*cos(turn)
    for i in range(31):
        street.face('wet',.003,[(x,z),p(i),p(i+1)])


def drain(street,x,z,width):
    rng = street.rng
    count = round(width/1.76)
    step = width/count
    for i in range(count):
        c = x-width*.5+(i+.5)*step
        street.tile('black',.014,c,z,step,.637)
        for k in (-1,1):
            street.tile('lead',.017,c,z+k*.284,step-.018,.056)
            street.tile(rng.choice(('ashlar','stone','grey')),.015,c,z+k*.425,step-.026,.171)
        for j in range(14):
            if rng.random() < .84 or j%7 == 0:
                u=c+step*((j+.5)/14-.5)
                street.tile('iron' if j%7 else 'rust',.018,u,z,.063,.527)
        for k in (-1,1):
            street.tile('lead',.020,c+k*step*.343,z,.073,.521)


def mould(street):
    """The flared outline of a bell cast into a riveted cover."""
    rng = street.rng
    for i in range(-2,3):
        for j in range(-4,5):
            mat = rng.choice(('iron','iron','soot','lead','iron'))
            outer = abs(i)==2 or abs(j)==4
            if outer:
                if (abs(i)==2 and abs(j)==4) or (i,j) in ((1,4),(-2,-2),(0,-4)):
                    continue
                mat = rng.choice(('ashlar','grey','ashlar','stone'))
            street.tile(mat,.009,i*.86,113+j*.88,.843,.86)
            if outer:
                street.tile('soot',.011,i*.86,113+j*.88,.731,.749)
                for k in (-1,1):
                    street.line('lead',.013,(i*.86+k*.03,113+j*.88-.274),
                                (i*.86+k*.182,113+j*.88+.123),.054)
                    street.line('rust',.013,(i*.86+k*.182,113+j*.88+.123),
                                (i*.86+k*.014,113+j*.88+.244),.078)

    def bow(x,z,rx,rz,a,b,width,h,mat,n=12):
        def p(j):
            t=a+(b-a)*j/n
            return x+rx*cos(t),z+rz*sin(t)
        for i in range(n):
            street.line(mat,h,p(i),p(i+1),width)

    for sign in (-1,1):
        for i in range(-3,4):
            street.tile('black',.012,sign*1.496,113+i*.88,.264,.865)
            street.tile('rust',.014,sign*1.418,113+i*.88,.053,.843)
            for k in (-1,1):
                street.tile('lead',.015,sign*1.538,113+i*.88+.237*k,.077,.077)
        street.tile('black',.012,0,113+sign*3.094,3.257,.236)
        street.tile('rust',.014,0,113+sign*3.029,3.198,.061)
        # Crown, shoulder, waist and flared sound bow.
        edge = [(0,-1.89),(.367,-1.843),(.636,-1.638),(.72,-1.282),(.752,-.636),
                (.831,.123),(.932,.583),(1.043,.934),(1.275,1.41),(1.286,1.561),(0,1.561)]
        for (u,v),(a,b) in zip(edge,edge[1:]):
            street.line('rust',.016,(u*sign,113+v),(a*sign,113+b),.15)
            street.line('gold',.018,(u*sign,113+v),(a*sign,113+b),.053)
            if b>-.95 and u and a:
                street.line('lead',.018,((u-.146)*sign,113+v),((a-.146)*sign,113+b),.037)
        bow(sign*.233,111.078,sign*.212,-.592,0,pi,.077,.018,'gold')
        bow(sign*.404,111.123,sign*.315,-.388,0,pi*.566,.064,.017,'lead')
        # An engraved laurel branch splays above each shoulder.
        for i in range(12):
            t = i*.171
            x = sign*(1.189-.197*sin(t))
            z = 111.273+t
            street.line('rust',.015,(x,z-.023),(x,z+.187),.04)
            for k in (-1,1):
                u = x+.15*k*sign
                street.face('lead' if k==-1 else 'gold',.017,
                        [(x,z),(u,z-.164),(u-.12*k*sign,z-.111)])
        for k in range(3):
            x = sign*(.463+.322*k)
            street.line('lead',.017,(x,114.793),(x+sign*.118,115.349),.035)
            bow(x,115.279,.127,.211,0,pi,.042,.017,'gold',8)
        street.line('gold',.018,(0,112.061),(sign*.427,112.852),.053)
        street.line('gold',.018,(sign*.427,112.852),(0,113.644),.053)
        street.face('rust',.017,[(0,112.178),(sign*.318,112.852),(0,113.535)])
        street.line('lead',.02,(0,112.297),(sign*.137,112.792),.054)
        street.line('lead',.02,(sign*.137,112.792),(0,113.372),.054)
    for x,z,w in ((.703,111.698,.144),(.761,111.966,.066),
                  (1.018,113.913,.08),(1.13,114.123,.042)):
        street.tile('lead',.019,0,z,2*x,w)
        street.tile('gold',.02,0,z-w*.36,2*x,w*.27)
    for i in range(12):
        a,b = tau*i/12,tau*(i+1)/12
        street.face('rust',.019,[(.271*sin(a),115.195+.343*cos(a)),(0,115.195),
                                 (.271*sin(b),115.195+.343*cos(b))])
    bow(0,115.195,.272,.344,0,tau,.044,.020,'gold',20)
    street.tile('lead',.017,0,114.844,.119,.538)


def litter(street, x, z, angle, count):
    """Small drifts blown into narrow tails. Keep the highest tip below the rim cues."""
    rng = street.rng
    for i in range(count):
        u = rng.uniform(-.73,2.14)
        v = rng.uniform(-.98,.98)*(.728-.16*u)
        a,b = x+u*cos(angle)-v*sin(angle), z+u*sin(angle)+v*cos(angle)
        d = rng.uniform(.059,.168)
        w = rng.uniform(.31,.59)*d
        t = rng.uniform(-1.76,1.76)+angle
        def p(j,k):
            return a+d*j*cos(t)-w*k*sin(t),b+d*j*sin(t)+w*k*cos(t)
        h = rng.uniform(.021,.027)
        mat = rng.choice(('ochre','cinnabar','ash','ochre','lime'))
        street.face(mat,h,[p(-1,0),p(.125,-1),p(1,0),p(-.322,.213)])
        street.face(rng.choice((mat,'ochre','gold')),h,
                    [p(-.322,.213),p(1,0),p(-.136,1)])


def watch(street,side):
    """The guild mark at each bell matches the signs over its approach."""
    x,z = 49*side,26
    for i in (-1,0,1):
        for j in (-1,0,1):
            street.tile('iron',.01,x+1.23*i,z+1.27*j,1.199,1.24)
    for k in (-1,1):
        street.tile('lead',.012,x+1.66*k,z,.185,3.719)
        street.tile('rust',.012,x,z+1.693*k,3.084,.156)
        for j in (-1,1):
            street.line('gold',.014,(x+.919*k,z+1.684*j),(x+1.662*k,z+.942*j),.052)
            street.tile('lead',.014,x+1.343*k,z+1.382*j,.193,.193,pi/4)
    if side<0:
        for i in range(20):
            def eye(k,a):
                t = tau*a/20
                return x+.521*cos(t),z+.586*k+.829*sin(t)
            for k in (-1,1):
                street.line('lead',.016,eye(k,i),eye(k,i+1),.213)
                street.line('ivory',.018,eye(k,i),eye(k,i+1),.074)
        street.tile('gold',.019,x,z,.171,1.057)
    else:
        street.tile('lead',.015,x-.216,z-.406,1.956,.646)
        street.face('ivory',.016,[(x+.731,z-.729),(x+1.509,z-.748),(x+.733,z-.126)])
        street.tile('lead',.015,x-.079,z+.332,.711,.947)
        for k in (-1,1):
            street.line('ivory',.016,(x-.079,z+.294),(x-.079+k*.69,z+.896),.154)
        for u,v,w in ((-.216,-.62,1.947),(-.079,.934,2.117)):
            street.tile('ivory',.017,x+u,z+v,w,.156)
        street.tile('gold',.017,x-.079,z+.112,.243,.674)

    # A stone race across the court runs back to the grille. Leave the
    # crossing open at each end where the barrows have chipped out a row.
    for i in range(46):
        if i in (0,1,7,23,24,39,42):
            continue
        u,v = side*(4.68+.906*i),z+.037*sin(i*3)
        street.tile('ashlar',.009,u,v,.877,.493)
        street.tile('iron',.011,u,v,.793,.281)
        street.tile('lead' if i%6 else 'rust',.013,u,v,.834,.053)
        if i%5==1:
            street.tile('gold',.014,u,v,.183,.183,pi/4)


def ward(s):
    street = Street(s)
    for sign in (-1,1):
        ruts(street,sign)
        watch(street,sign)
        for x,z,width in ((24,96.86,7.543),(49,63,5.319),(49,31,6.85)):
            drain(street,x*sign,z,width)
    drain(street,0,98.33,10.44)
    drain(street,0,119.85,4.21)
    for sign in (-1,1):
        for i in range(10):
            x = sign*(1.71+.473*i)
            z = 102.44+i*.329
            mat = ('grey','lead','ashlar','stone')[i%4]
            angle = atan(sign*.329/.473)
            street.tile(mat,.012,x,z,.558,.496,angle)
            street.tile('black',.014,x,z,.493,.425,angle)
            for k in (-1,0,1):
                street.tile('lead' if k==-1 else 'iron',.016,
                            x+.152*k*cos(angle),z+.152*k*sin(angle),.051,.381,angle)

    drain(street,0,5.741,8.85)
    mould(street)
    for patch in ((-4.9,121.66,1.1,1.52,2.1),(2.746,116.22,.74,.863,1.825),
                  (-1.89,110.91,.512,.874,1.113),(-.406,99.167,1.649,1.362,4.647),
                  (-10.377,100,-.234,3.722,1.546),(11.09,100.105,.171,3.141,1.806),
                  (9.74,107.91,.615,.852,1.374),(-22.518,99.315,.787,1.22,2.653),
                  (21.743,100.819,-.321,3.36,.988),(-22.973,86.446,.184,1.022,4.663),
                  (26.644,80.42,.144,1.211,3.072),(-29,70.938,-.384,4.115,1.79),
                  (46.687,59.173,-.418,1.21,3.933),(-49.952,57.816,.39,1.466,3.714),
                  (34.604,45.68,.46,3.426,1.852),(-25.317,48.316,.177,3.111,1.879),
                  (1.11,49,.538,3.114,1.231),(-4.132,26.171,.482,1.787,4.121),
                  (3.916,11.132,.486,1.459,2.832),(-25.8,24.762,-.203,3.802,1.394),
                  (-41.76,25.492,-.305,2.27,1.83),(44.266,26.192,.463,2.393,2.847),
                  (26.367,25.766,.317,4.104,.933),(14.253,46.116,.114,2.41,1.206),
                  (-.716,35.134,.937,1.733,3.451),(-1.674,15.419,.612,1.677,2.841)):
        runoff(street,*patch)
    for x,z,angle in ((-3.9,122,.68),(2.184,115.4,.571),(-1.9,110.3,-1.28),
                      (-1.84,117.55,.719),(2.07,119.76,-.614),(3.1,110.111,-.918),
                      (-6.22,105.33,-.513),(7.552,108,-1.443),(-15.053,102.044,-.373),
                      (7.2,103,.328),(-10,99,.431),(-1.6,98.543,.176),(4.5,98.69,.211),
                      (12.7,99,1.176),(-18.889,100,.697),(20.42,97.612,-.532),
                      (24.91,85,.84),(-26.48,84,.672),(-25.73,68,.817),
                      (32.91,73,-.84),(-48.1,70,-.34),(45.52,64,.179),
                      (-51.2,58,1.497),(46.986,42,.618),(52,38,1.618),
                      (-45.52,28,-1.359),(48,24.78,1.3),(-35.8,43,.937),
                      (-20,50,.887),(29,44,.48),(17.821,29.338,-.658),
                      (3.842,51,1.1),(2,30,-1.306),(-6.326,13,.44),(-2,7,-.41)):
        litter(street,x,z,angle,street.rng.randrange(28,78))
    street.build()
