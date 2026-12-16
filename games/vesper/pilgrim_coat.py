"""The house of the closed sun. A bound coat, mantlet and portable shrine."""
from math import cos, exp, pi, sin, sqrt, tau

from pilgrim_mesh import Piece, X, Y, Z, add, arc, lerp, mul, oval, polar, sample

CHEST=[
    (25,164,108,0,1),(57,172,111,0,0),(95,161,111,0,-1),
    (116,156,106,0,-2),(131,163,111,0,1),(141,160,108,0,3),
    (162,163,113,0,1),(188,158,109,0,4),(207,162,112,0,1),
    (249,169,116,0,0),(286,177,120,0,-2),(318,188,127,0,-5),
    (367,204,137,0,-8),(398,211,137,0,-8),(438,207,132,0,-6),
    (484,202,116,0,-1),(504,196,104,0,2),(530,166,92,0,4),
    (556,106,86,0,3),(580,76,71,0,4),(597,70,69,0,6)
]


def dress(x,y,bias=0,side=-1):
    for (lo,w1,d1,_,z1),(hi,w2,d2,_,z2) in zip(CHEST,CHEST[1:]):
        if y<=hi:
            w,d,z=lerp((w1,d1,z1),(w2,d2,z2),(y-lo)/(hi-lo))
            return x,y,z+side*(d*sqrt(max(.001,1-(x/w)**2))+bias)
    raise ValueError(y)


def fastener(g,p,scale=1,side=-1):
    def at(z=0):return add(p,(0,0,z*side*scale))
    g.gem(at(),23*scale,29*scale,4*scale,"bronze",side)
    g.gem(at(4),18*scale,24*scale,5*scale,"gold",side)
    g.gem(at(9),11*scale,15*scale,4*scale,"gem",side)
    g.gem(at(13),3*scale,9*scale,1*scale,"opal",side,6)


def body():
    g=Piece()
    def gathered(p,t,j):
        a,b,c=p
        d=4*sin(11*t+.24*j)+1.5*sin(19*t-.16*j)
        d*=.32+.68*abs(sin(t))
        return (a+d*sin(t),b+4*sin(4*t+.3*j)*sin(j*.32),c-d*cos(t))
    g.loft(CHEST,"brocade",40,warp=gathered)
    levels=[110,130,146,164,190,210,239,271,310,345,376,410,435,458,491,514]
    def panel(x,y,h):
        w=34+(y-90)*.14
        return dress(x*w,y,h)
    g.grid([[panel(x/4,y,6)for x in range(-4,5)] for y in levels],"chain",flip=True)
    for s in (-1,1):
        g.grid([[panel(s*x,y,9)for x in (.88,1.04,1.25)]for y in levels],"hem",flip=s==1)
        g.line([panel(s*1.23,y,9.7)for y in levels],1.6,"brass",6)
        g.line([panel(s*.88,y,10.2)for y in levels],1.15,"thread",5)
        for k in range(2):
            pts=[dress(s*(103+k*24+40*(y/530)**2),y,6)for y in levels[:-2]]
            g.line(pts,1.8,"leather",5)
    for j in range(6):
        y=160+49*j
        w=45+j*6.2
        g.line(sample(10,lambda t:dress((2*t-1)*w,y-8*sin(pi*t),12)),2.8,"bronze",6)
        for s in (-1,1):
            g.gem(dress(s*w,y,13),5,7,3,"brass",-1,6)
        g.gem(dress(0,y-8,14),5,10,3,"gold",-1,6)
    # A saddle-stitched shoulder belt. The return passes under the shrine.
    def belt(t,u):
        y=92+401*t+9*u
        x=126-261*t+17*u
        return dress(x,y,21)
    g.grid([[belt(j/26,i/3)for i in range(-3,4)] for j in range(27)],"stitch",flip=True)
    for u in (-1,1):
        g.line(sample(24,lambda t:belt(t,u)),1.6,"welt",5)
    for k in (.09,.21,.56,.67,.87):
        p=belt(k,0)
        g.gem(p,5.5,5.5,2,"brass",-1,8)
    q=belt(.445,0)
    g.box(q,(49,49,10),"bronze",radius=5,bevel=2)
    fastener(g,add(q,(0,0,-5)),.87)
    for s in (-1,1):
        pts=sample(16,lambda t:dress(s*(48+80*t),300-42*sin(pi*t)+64*t,18))
        g.line(pts,1.9,"gold",5)
        for p in pts[::2]:
            g.bead(p,3.8,"brass",6,4)
    g.save("coat","Fitted oxblood brocade doublet with lattice insert and shoulder belt")


def mantle():
    g=Piece()
    def cape(a,t,pad=0):
        c,s=cos(a),sin(a)
        fold=(9*sin(a*13+t)+6*sin(a*7-t*.7)+3*sin(a*22-.5*t))*t
        reach=1-(1-t)**3
        w=106+166*reach+fold+pad
        d=98+69*reach+fold+pad
        y=553-35*t-(124+38*max(0,-c)-18*max(0,c))*t*t
        y+=20*t*t*cos(4*a+.24)-57*t*t*max(0,-c)**10
        y-=22*t*t*abs(s)**6
        return (s*w,y,-c*d+8)
    def row(t,pad=0):
        gap=.13+.39*t*t
        return [cape(gap+(tau-2*gap)*i/84,t,pad)for i in range(85)]
    g.grid([row(j/10)for j in range(11)],"garnet",back="flock")
    g.grid([row(t,2)for t in (.865,.888,.914,.94,.96,.976)],"hem",st=lambda u,v:(v,u))
    for t,r,m in [(1,3.1,"welt"),(.974,1.4,"gold"),(.865,1.7,"brass")]:
        g.line(row(t,3),r,m,6)
    for i in [0,-1]:
        g.line([row(t/16,2)[i]for t in range(17)],3.8,"brass",6)
    for s in (-1,1):
        for j in range(5):
            a=s*(.76+j*.31)
            pts=[cape(a,t/13,4)for t in range(4,12)]
            g.line(pts,1.35,"bronze",5)
            g.bead(cape(a,.91,4),4.6,"gold",6,4)
        g.line(arc((102*s,410,-158),(s*58,355,-197),(s*4,349,-168),9),2.7,"brass",6)
        fastener(g,(108*s,411,-159),.85)
    g.save("mantle","Scalloped shoulder mantle embroidered in dark gold")


def cowl():
    g=Piece()
    # Successive rolls run diagonally around the collar.
    g.loft([(474,122,133),(497,160,164),(540,147,160),(584,126,133),(602,111,125)],
           "silk",40)
    for j,(y,w,d,m) in enumerate([(506,162,168,"silk"),(528,161,173,"scarf"),
                                  (548,157,166,"blood"),(567,148,160,"scarf"),
                                  (584,133,145,"silk")]):
        def loop(a,b):
            r=10*cos(b)+4*sin(5*a+j)+1.5*sin(13*a+.3*j)
            return ((w+r)*sin(a),y+14*sin(b)-17*cos(a-.48*j)-8*sin(a*2+.81*j),
                    -(d+r)*cos(a)+3)
        rows=[[loop(i*tau/44,k*tau/8)for i in range(44)]for k in range(9)]
        g.grid(rows,m,closed=True,flip=True,loop=True)
        if j in (0,3):
            g.line([loop(i*tau/44,.23)for i in range(44)],1.2,"thread",5,True)
    g.bead((-118,548,140),(53,44,55),"scarf",16,9)
    g.line(arc((-160,552,160),(-132,517,231),(-93,571,173)),5,"silk",8)
    g.line(arc((-160,559,158),(-132,526,231),(-98,577,172)),2,"piping",5)
    # A broad diagonal fold tips and gathers under the pin. Its loose
    # point falls separately from the tight coils of the wrapped silk.
    def drape(u,t):
        x=2*u-1
        a=.94*x*(1-.76*t)+.21*t
        crest=sin(14*u+1.6*t)+.46*cos(21*u-1.6*t)
        y=542-106*t+14*x-11*cos(a)+32*x*x*t+7*crest*(1-t)
        r=184+7*crest+3*sin(24*u-6*t)-9*t+18*sin(pi*t)
        return r*sin(a),y,-r*cos(a)
    g.grid([[drape(i/26,k/10)for i in range(27)]for k in range(11)],
           "blood",back="silk")
    for s in (0,1):
        g.line(sample(12,lambda t:drape(s,t)),2.4,"silk",6)
        g.line(sample(12,lambda t:drape(abs(s-.05),t)),1.2,"piping",5)
    g.line(sample(24,lambda u:drape(u,1)),2.2,"thread",5)
    fastener(g,(28,469,-205),1.06)
    g.save("cowl","Wrapped crimson silk cowl with ridged folds and a garnet pin")


def shrine():
    g=Piece()
    centre=(0,366,187)
    def at(x=0,y=0,z=0):return add(centre,(x,y,z))
    for s in (-1,1):
        chain=arc(at(s*69,-11,-13),at(s*166,-184,-9),at(s*173,-64,-72),16)
        g.line(chain,1.8,"bronze",6)
        for p in chain[1::2]:g.bead(p,3.8,"brass",6,4)
        g.line([at(s*116,111,-65),at(s*83,68,-31),at(s*68,33,-6)],6,"welt",7)
    # A rose window folded into the back of a little travelling tabernacle.
    g.gem(at(z=-20),104,123,15,"leather",1,12)
    g.gem(at(z=-11),96,108,11,"bronze",1,16)
    g.gem(at(z=-5),89,96,7,"enamel",1,24)
    for r,z,t,m in [(94,-4,4.7,"bronze"),(88,2,2.1,"gold"),(78,2,2.8,"brass"),
                    (48,4,2.8,"gold"),(39,7,3,"bronze"),(29,9,2.5,"gold")]:
        g.ellipse(at(z=z),r,r,t,m,36,6)
    for k in range(12):
        a=tau*k/12
        def spoke(u,v,z):
            return at(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a),z)
        g.line([spoke(u,0,z)for u,z in [(32,10),(47,7),(70,5),(92,0)]],2.1,"brass",5)
        for s in [-1,1]:
            g.line(arc(spoke(42,0,6),spoke(63,19*s,7),spoke(76,0,4),6),
                   1.6,"gold",5)
        g.bead(spoke(84,0,5),4.6,"opal" if k%3==0 else "brass",7,4)
        g.line([spoke(49,0,6),spoke(61,0,7),spoke(69,0,6)],[1.6,4.8,1.4],
               "ember" if k%2==0 else "gem",6)
    for s in (-1,1):
        for r in (0,1):
            pts=arc(at(s*(57+12*r),-61,-10),at(s*70,-147,-2),
                    at(s*(12+13*r),-190+13*r,-23),12)
            g.line(pts,2.0,"brass",5)
            for p in pts[1::3]:g.bead(p,4,"copper",6,4)
    for j in range(3):
        y=-118-j*36
        g.gem(at(y=y,z=-14),19-j*2,28,8,"brass",1)
        g.gem(at(y=y,z=-5),9-j*1.2,17,4,"gem" if j==2 else "iron",1)
    g.gem(at(z=8),29,37,11,"amber",1,12)
    g.gem(at(z=17),18,25,9,"glint",1,8)
    g.ellipse(at(z=22),17,24,2.4,"gold",18,6)
    for k in range(6):
        a=k*tau/6
        g.line([at(r*cos(a),1.25*r*sin(a),d)for r,d in [(24,10),(18,20),(11,32),(8,36)]],
               [2.4,2.1,1.9,1.45],"brass",5)
    g.save("relic","Portable brass reliquary with twelve stained glass lancets and linked plaques")


def belt():
    g=Piece()
    g.loft([(-40,125,94),(-18,171,117),(10,184,126),(45,183,124),
            (68,177,119),(100,168,113),(113,164,109)],"wrap",28)
    for y,h,w,d,m in [(44,46,192,137,"hide"),(85,33,181,125,"stitch"),
                      (105,14,174,119,"leather")]:
        def buckle(p,a):return add(p,(0,10*sin(a+.7),0))
        g.oval_band((0,y,0),w,d,h,m,36,warp=buckle)
        for s in (-1,1):
            g.line([buckle(oval((0,y+h*s*.5,0),w,d,tau*i/36),tau*i/36)for i in range(36)],
                   1.8,"welt",5,True)
    for j in range(14):
        t=tau*j/14
        g.bead(oval((0,47+8*sin(t),0),193,139,t),4.5,"brass",6,4)
    g.box((0,59,-148),(102,71,18),"bronze",radius=11,bevel=3)
    g.box((0,59,-157),(89,59,15),"iron",radius=9,bevel=2)
    g.buckle((0,59,-166),80,54,5,"brass",radius=8)
    fastener(g,(0,59,-168),1.04)
    for s in (-1,1):
        p=(183*s,24,18)
        g.box(p,(62,115,91),"leather",radius=12,bevel=9)
        g.box(add(p,(9*s,19,-41)),(61,61,24),"welt",radius=10,bevel=6)
        g.gem(add(p,(9*s,7,-54)),8,12,4,"brass",-1)
        g.box((191*s,57,9),(65,19,104),"hide",radius=7,bevel=4)
        g.ellipse((185*s,-42,-31),17,19,3.5,"brass",14)
    # Polished black beads and a small devotional locket.
    chain=arc((-177,54,-75),(-206,-283,-200),(-49,53,-161),30)
    g.line(chain,1.6,"gold",5)
    for j,p in enumerate(chain):
        g.bead(p,5.2 if j%5 else 6.7,"enamel" if j%5 else "gold",7,4)
    q=chain[15]
    g.ellipse(add(q,(0,-19,0)),10,14,2.8,"gold",14)
    fastener(g,add(q,(0,-53,0)),.86)
    g.save("belt","Double girdle with saddle pouches, punched buckle and a black bead chaplet")



def tails(side):
    g=Piece()
    def sample_coat(u,t,pad=0):
        # A long folded back seam and high cutaway in front. The facing
        # and undercoat share a radius at the waist, then part in motion.
        flare=max(0,min(1,(t-.13)/.37))
        start=.36+.55*t**.95+.49*flare*flare*(3-2*flare)
        end=pi+.065-.18*t
        a=start+(end-start)*u
        fold=(sin(12*a+1.6*t)+.47*sin(21*a-t)+.3*sin(30*a+t*3))*t
        sweep=23*t*t*sin(6*a+side)
        bias=(1-exp(-11*t))*exp(-1.85*t)
        w=185+111*t**.8+35*bias+17*fold+sweep+pad
        d=130+126*t**1.3+105*bias+18*fold+sweep+pad
        drop=422+248*u+42*sin(4*pi*u-.64)+32*sin(2*pi*u)
        drop+=35*u**2+22*sin(u*8+side)+7*cos(13*pi*u)
        y=36-t*drop-26*t*t*sin(5*a+side*.4)-58*t**3*abs(sin(pi*u))**2
        y+=5*t**5*(sin(41*a)+cos(23*a+3*side))
        return (side*w*sin(a),y,-d*cos(a)+124*t**1.52-6)
    def row(t,pad=0):return sample(38,lambda u:sample_coat(u,t,pad))
    rings=[row(i/16)for i in range(17)]
    g.grid(rings,"brocade",flip=side<0,back="flock")
    # The frayed wine-red facing sits above the first layer.
    under=[]
    for i in range(10):
        t=i/9
        under.append([add(sample_coat(j/38,t,-13*t-4),
                     (0,-t**3*(24+31*cos(j*.57+side)+7*sin(j*2.7)),13*t))
                     for j in range(39)])
    g.grid(under,"blood",flip=side<0,back="satin")
    g.line(under[-1],1.9,"silk",5)
    for edge in (0,1):
        for offset,mat,r in [(.002,"welt",3),(.019,"brass",1.9),(.057,"thread",1.3)]:
            u=abs(edge-offset)
            g.line(sample(20,lambda t:sample_coat(u,t,4)),r,mat,6)
        g.grid([[sample_coat(abs(edge-.005-i*.012),t/20,3.8)for i in range(5)]for t in range(21)],
               "hem",flip=(side<0)!=(edge==1))
    g.grid([row(.921+i*.013,4)for i in range(6)],"hem",flip=side<0,st=lambda u,v:(v,u))
    for t,r,m in [(.915,1.3,"brass"),(.984,1.8,"brass"),(1,2.4,"welt")]:
        g.line(row(t,4),r,m,6)
    # A row of pressed-in pleats and a small hanging finial at each cut.
    for u in (.15,.38,.63,.84):
        g.line(sample(16,lambda t:sample_coat(u,.025+.85*t,2)),1.6,"garnet",5)
    for u in (.025,.37,.64,.975):
        p=sample_coat(u,.95,6)
        g.bead(p,4.2,"gold",7,4)
        g.line([p,add(p,(side*4,-30,3)),add(p,(side*8,-48,8))],[1,1.8,4],"copper",6)
    g.save("tail_"+("l" if side<0 else "r"),"Split and pleated oxblood coat with a second scalloped lining")


def tabard(back):
    g=Piece()
    sign=1 if back else -1
    def point(u,t,h=0):
        x=(u-.5)*2
        w=(72-13*t) if not back else (85-17*t)
        d=130+(233 if back else 94)*t**1.27+12*sin(pi*t)
        if back:d+=8+143*(1-exp(-11*t))*exp(-1.85*t)
        d+=9*t*sin(7*u+t)-4*abs(x)+h
        drop=(480 if back else 358)+(86 if back else 61)*(1-abs(x))**1.35
        return (w*x+14*t*t,44-drop*t,sign*d)
    g.grid([[point(i/12,j/16)for i in range(13)]for j in range(17)],"damask" if back else "garnet",
           flip=back,back="flock")
    def medallion(u,t):return point(u,t,7)
    for edge in (0,1):
        g.grid([[point(abs(edge-u*.035),j/16,2)for u in range(4)]for j in range(17)],
               "band",flip=(edge==1)!=back)
        g.line(sample(16,lambda t:point(edge,t,3.4)),2.3,"brass",6)
        g.line(sample(16,lambda t:point(abs(edge-.115),t,3.4)),1.25,"thread",5)
    g.line(sample(16,lambda u:point(u,1,1.5)),2.6,"welt",5)
    for s in (-1,1):
        g.line(sample(13,lambda u:medallion(.5+s*.22*sin(pi*u),.47+.31*u)),1.65,"brass",6)
        g.line(sample(12,lambda u:medallion(.5+s*(.1+.185*u),.57+.09*sin(pi*u))),1.35,"thread",5)
    g.line([medallion(.5,.32+i*.035)for i in range(15)],1.8,"brass",6)
    for t in (.42,.62,.84):
        g.bead(medallion(.5,t),5,"opal",8,5)
    g.save("stole_"+("b" if back else "f"),"Narrow embroidered hanging stole with a pointed end")


STREAMERS=[(210,104,90),(210,90,81),(258,81,68),
           (186,74,63),(244,63,50)]


def streamer(index):
    length,start,end=STREAMERS[index]
    g=Piece()
    torn=index in (2,4)
    def point(u,t,h=0):
        f=2*u-1
        width=(start+(end-start)*t)*(.5+.045*sin(t*5+index))
        x=f*width+6*sin(4*t+index)*sin(pi*t)
        y=9-t*(length+18)
        if torn:
            y+=t**2.3*(56*(1-abs(f))+19*sin(14*u)+9*cos(37*u)-13*f)
        z=7*sin(t*5+index)*sin(pi*t)+sin(8*u+.67*t)*7+cos(21*u-2*t)*2.1+h
        return x,y,z
    g.grid([[point(i/14,j/15) for i in range(15)]for j in range(16)],
           "scarf" if index<3 else "figured",flip=True,back="silk")
    for e in (0,1):
        g.line(sample(15,lambda t:point(e,t)),1.5,"piping",5)
        g.line(sample(15,lambda t:point(abs(e-.087),t,1)),.86,"thread",4)
    if torn:
        for i in (0,2,5,9,13,14):
            a=point(i/14,1)
            g.line([a,add(a,(-2,-12,1)),add(a,(4,-33+9*sin(i),4))],[1.8,1.1,.4],"silk",5)
        g.grid([[point(i/14,.684+j*.019,1.1)for i in range(15)]for j in range(5)],
               "hem",flip=True,st=lambda u,v:(v,u))
    g.save(f"silk{index}","Scalloped scarlet scarf with gold running stitch and frayed silk")
