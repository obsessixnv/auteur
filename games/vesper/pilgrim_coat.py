"""The house of the closed sun. A bound coat, mantlet and portable shrine."""
from math import cos, exp, pi, sin, sqrt, tau

from pilgrim_mesh import Garment, X, Y, Z, add, arc, lerp, mul, oval, polar, sample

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


def fastener(g,p,scale=1,side=-1,*,ruby=False):
    """A low oval setting, riveted in eight places to a pierced back plate."""
    def at(x=0,y=0,z=0):return add(p,(x*scale,y*scale,z*side*scale))
    g.gem(at(),22*scale,29*scale,4*scale,"bronze",side,16)
    g.gem(at(z=4),17*scale,24*scale,3*scale,"enamel",side,14)
    g.ellipse(at(z=6),19*scale,25*scale,1.9*scale,"brass",20,5)
    g.ellipse(at(z=8),11*scale,16*scale,1.47*scale,"gold",18,5)
    g.gem(at(z=8),10*scale,14*scale,4*scale,"gem" if ruby else "iron",side,12)
    if ruby:
        g.line([at(x,8-.6*x,12)for x in (-5,-2,2)],[.4,1.21,.38],"silver",5)
    else:
        g.line([at(0,y,12)for y in (-10,-4,4,10)],[.65,2.77,2.43,.67],"brass",6)
    for k in range(8):
        a=tau*k/8
        g.bead(at(14.5*cos(a),20*sin(a),7),2.02*scale,"brass",6,4)

def body():
    g=Garment()
    def gathered(p,t,j):
        a,b,c=p
        d=4*sin(11*t+.24*j)+1.5*sin(19*t-.16*j)
        d*=.32+.68*abs(sin(t))
        return (a+d*sin(t),b+4*sin(4*t+.3*j)*sin(j*.32),c-d*cos(t))
    g.loft(CHEST,"brocade",40,warp=gathered,repeat=(2,1))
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
    g=Garment()
    # A shoulder-weighted riding mantle. On the left the lappet is
    # gathered up under the chain, leaving the casting arm free.
    def cape(a,t,pad=0):
        c,s=cos(a),sin(a)
        hang=max(0,-s)
        pull=max(0,cos(a-4.1))
        pleat=9*sin(13*a+t)+5*sin(7*a-1.6*t)+3.6*sin(27*a+1.9*t)
        pleat+=6*sin(20*a+t+sin(4*a))+4*sin(8*a-3*t)
        reach=1-(1-t)**3.5
        w=99+(192+36*hang)*reach+pleat*t+pad
        d=95+(72+24*hang)*reach+pleat*t+pad
        y=556-26*t-(119+12*max(0,-c)-32*max(0,c))*t*t
        y+=20*t*t*cos(4*a+.24)-46*t*t*max(0,-c)**10
        y+=22*(s*s)**3*sin(pi*t)**1.37
        y-=19*max(0,c)**2*sin(pi*t)
        y-=t*t*(128*hang**4+64*pull**5-22*s)
        y+=t*t*(8*cos(a*14)+3*sin(a*22))
        return (s*w,y,-c*d+7+27*t*t*hang)
    def row(t,pad=0):
        gap=.12+.48*t*t
        return [cape(gap+(tau-2*gap)*i/112,t,pad)for i in range(113)]
    g.grid([row(j/15)for j in range(16)],"garnet",back="flock",repeat=(4,1))
    g.grid([row(t,2)for t in (.814,.856,.893,.932,.953,.976)],"hem",st=lambda u,v:(v,u),repeat=(4,1))
    for t,r,m in [(1,3.8,"leather"),(.974,1.3,"brass"),(.816,1.4,"welt")]:
        g.line(row(t,3),r,m,6)
    for i in [0,-1]:
        g.line([row(t/16,2)[i]for t in range(17)],3.8,"welt",6)
    for j in range(10):
        a=3.63+.192*j
        def leaf(s,t):
            return cape(a+s*.074*sin(pi*t),.614+.28*t,3)
        for s in (-1,1):
            g.line(sample(7,lambda t:leaf(s,t)),[.65+.78*abs(sin(pi*k/7)) for k in range(8)],
                   "brass" if j%3==0 else "welt",5)
        g.bead(cape(a,.919,3.8),3.7,"bronze",7,4)
        if j%2==0:
            p=cape(a,.99,4)
            g.line([p,add(p,(0,-11,0)),add(p,(3,-23,2))],[1,1.7,3],"brass",5)
    left=add(cape(-.621,.78,9),(0,0,-4))
    right=add(cape(.615,.83,9),(0,0,-4))
    for k in range(2):
        pts=arc(left,(-38,290-k*52,-249),right,26)
        g.line(pts,1.76,"bronze",5)
        for p in pts[1::3]:g.bead(p,3.9,"brass",6,4)
    fastener(g,right,.69)
    fastener(g,left,1.06)
    g.save("mantle","One-sided gathered mantle, scalloped and worked with drooping brass leaves")


def cowl():
    g=Garment()
    # The scarf is one bias-cut sheet. Its warp runs continuously around
    # the neck. The outer fold travels down over the gathered front.
    def wrap(a,t,pad=0):
        c,s=cos(a),sin(a)
        front=max(0,c)
        back=max(0,-c)
        side=s*s
        tight=sin(a+1.07)
        top=597+11*sin(a-.53)-16*front**6+4*sin(5*a+1.2)
        low=466+94*side+78*back-36*front**3+8*tight+4*cos(a*3+1.5)
        bias=sin(2*a+.41+.8*t)+.64*sin(3*a-.7)
        k=t*19.7+2.67*sin(a-.85+1.19*t)+1.62*cos(2*a+.85*t)
        pleat=5.56*sin(k)+2.57*sin(2*k-.72)+1.67*cos(3*k+.91*t)
        wander=2.7*sin(6*a-.74*t)+2.1*sin(9*a+2.83*t)+1.6*cos(14*a-.481*t)
        fold=pleat*(.56+.31*sin(a*2-t)+.18*front)+wander
        w=132+66*t**.674+19*t**2*side+fold+pad
        d=137+59*t**.674+20*front*t-12*back*t+fold+pad
        d+=13*exp(-((s+.721)/.334)**2)*front*t
        h=top+(low-top)*t+4.8*bias*sin(pi*t)+1.7*cos(k)
        return w*s,h,-d*c+1.8
    def row(t,pad=0):
        return [wrap(i*tau/72,t,pad)for i in range(72)]
    rows=[row(j/26)for j in range(27)]
    for m,lo,hi in [("silk",0,10),("scarf",10,18),("silk",18,26)]:
        g.grid(rows[lo:hi+1],m,back="satin",closed=True,repeat=(4 if m=="silk"else 6,1))
    # Turned-in edge and narrow gold thread across the upper binding.
    g.grid([row(0,-19),row(0,-6),rows[0]],"satin",closed=True)
    for t,r,m in [(0,2.9,"silk"),(.049,.89,"piping"),(.993,2.31,"blood")]:
        g.line(row(t,1.1),r,m,6,True)
    g.bead((-118,548,140),(53,44,55),"scarf",16,9)
    g.line(arc((-160,552,160),(-132,517,231),(-93,571,173)),5,"silk",8)
    g.line(arc((-160,559,158),(-132,526,231),(-98,577,172)),2,"piping",5)

    def drape(u,t):
        x=2*u-1
        a=x*(1.21-.49*t)+.26*t
        start=.074+.211*u+.044*cos(x*3)
        end=.971-.044*u+.027*sin(6*u)
        k=start+(end-start)*t
        crest=sin(17*u+2.6*t)+.55*cos(33*u-1.6*t)
        lift=5.9+3.1*crest+3.22*sin(pi*u)*sin(pi*t)
        return wrap(a,k,lift)
    g.grid([[drape(i/33,k/17)for i in range(34)]for k in range(18)],
           "blood",back="silk")
    for s in (0,1):
        g.line(sample(17,lambda t:drape(s,t)),1.9,"silk",6)
        g.line(sample(17,lambda t:drape(abs(s-.05),t)),.94,"piping",5)
    g.line(sample(33,lambda u:drape(u,1)),2.2,"silk",5)
    g.line(sample(33,lambda u:drape(u,0)),1.96,"blood",5)
    fastener(g,add(drape(.497,.748),(0,0,-6)),.86,ruby=True)
    g.save("cowl","Bias-cut scarlet scarf with gathered wet folds and a garnet pin")

def shrine():
    g=Garment()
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
    # The tabernacle hinges open along two vertical pins. The paired
    # wings mirror the tiny brass bird in the chapel.
    for s in (-1,1):
        for j in range(4):
            high=68+9*j
            tip=122+4*j
            def vane(k):
                return arc(at(s*59,high-35,-7),at(s*(99+k*4),high-47,-6),
                           at(s*tip,high+k*5,-39),11)
            g.line(vane(0),[1.2+3.3*sin(pi*i/11)for i in range(12)],
                   "bronze" if j%2 else "iron",6)
            g.line(vane(1),[.86+.84*sin(pi*i/11)for i in range(12)],"brass",5)
        for z in (-6,-1):
            g.line([at(s*94,y,z)for y in (-37,-14,7,23,37)],2.6,"bronze",6)
        for j in range(4):
            p=at(s*94,-31+19*j,-4)
            g.line([add(p,(0,-7,0)),add(p,(0,7,0))],5.14,"brass",8)
            g.bead(p,5.47,"bronze",7,4)
        for j in (0,1):
            pts=arc(at(s*88,-31-j*24,-6),at(s*111,-166,-39),
                    at(s*44,-155-j*24,-41),16)
            g.line(pts,1.44,"bronze",5)
            for p in pts[::2]:g.bead(p,3.11,"brass",6,4)
    g.save("relic","Portable brass reliquary with twelve stained glass lancets and linked plaques")


def belt():
    g=Garment()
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
        # The low purse contains the travelling tokens. Its partner is
        # shorter, so the pilgrim can turn the lamp hand without catching.
        short=s>0
        x=181*s
        y=17 if short else -7
        h=56 if short else 79
        w=29 if short else 37
        d=49 if short else 63
        def purse(p,a,k):
            q=2.1*sin(6*a-.67*k)+1.4*cos(11*a+.571*k)
            return p[0]+q*sin(a),p[1]+2.5*sin(2*a+.13*k),p[2]-q*cos(a)
        cuts=[(y+t*h,r*w,r*d,x+4*s*(1-t),16+10*t)for t,r in [
              (-1,.66),(-.95,.81),(-.82,.91),(-.73,.98),(-.62,.94),
              (-.41,.99),(-.12,1.03),(.22,.96),(.51,.89),(.59,.94),
              (.72,.86),(.89,.71),(1,.57)]]
        g.loft(cuts,"leather",24,power=.72,warp=purse)
        def flap(u,t):
            z=2*u-1
            crest=sin(u*9+t)
            return (x+s*(w+4.4-9*z*z+2.7*crest-18*(1-t)**3),
                    y+h*(1.053-t*(1.16-.24*z*z))+3*sin(6*u+t),
                    18+d*.94*z+12*(1-t))
        g.grid([[flap(i/12,j/9)for i in range(13)]for j in range(10)],
               "stitch",back="hide",flip=s<0)
        g.line(sample(12,lambda t:flap(t,.99)),2.35,"welt",5)
        for k in (0,1):
            g.line(sample(9,lambda t:flap(k,t)),1.92,"welt",5)
        g.bead(add(flap(.5,.91),(s*2,0,0)),(4.62,8.15,8.15),"brass",10,5)
        p=(x+s*7,y+.379*h,15-d)
        g.line(arc(add(p,(-11,24,10)),add(p,(8,0,-12)),add(p,(7,-37,-4))),
               5.32,"welt",7)
        g.gem(add(p,(3,-11,-7)),7,11,4,"bronze",-1)
        g.ellipse((x+s*7,y-h-5,26-d),12,16,2.4,"bronze",14)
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
    g=Garment()
    def sample_coat(u,t,pad=0):
        # A long folded back seam and high cutaway in front. The facing
        # and undercoat share a radius at the waist, then part in motion.
        flare=max(0,min(1,(t-.13)/.37))
        start=.36+.55*t**.95+.49*flare*flare*(3-2*flare)
        start+=.575*exp(-((t-.258)/.143)**2)+.624*exp(-(t/.149)**2)
        end=pi+.065-.18*t
        a=start+(end-start)*u
        fold=(sin(12*a+1.6*t)+.47*sin(21*a-t)+.3*sin(30*a+t*3))*t
        sweep=23*t*t*sin(6*a+side)
        bias=(1-exp(-11*t))*exp(-1.85*t)
        w=185+149*t**.82+92*bias+19*fold+sweep+pad
        d=130+147*t**1.3+105*bias+18*fold+sweep+pad
        drop=493+187*u+48*sin(4*pi*u-.64)+32*sin(2*pi*u)+37*side*(u-1)
        drop+=35*u**2+22*sin(u*8+side)+7*cos(13*pi*u)
        y=36-t*drop-26*t*t*sin(5*a+side*.4)-58*t**3*abs(sin(pi*u))**2
        y+=t**6*(5*sin(41*a)+4*cos(23*a+3*side)+5*sin(31*pi*u))
        return (side*w*sin(a),y,-d*cos(a)+124*t**1.52-6)
    def row(t,pad=0):return sample(38,lambda u:sample_coat(u,t,pad))
    rings=[row(i/16)for i in range(17)]
    g.grid(rings,"brocade",flip=side<0,back="flock",repeat=(2,2))
    # The frayed wine-red facing sits above the first layer.
    under=[]
    for i in range(10):
        t=i/9
        under.append([add(sample_coat(j/38,t,-13*t-4),
                     (0,-t**3*(39+38*cos(j*.57+side)+18*sin(j*2.7)),13*t))
                     for j in range(39)])
    g.grid(under,"blood",flip=side<0,back="satin",repeat=(2,3))
    g.line(under[-1],1.9,"silk",5)
    for edge in (0,1):
        for offset,mat,r in [(.002,"welt",3),(.019,"brass",1.9),(.057,"thread",1.3)]:
            u=abs(edge-offset)
            g.line(sample(20,lambda t:sample_coat(u,t,4)),r,mat,6)
        g.grid([[sample_coat(abs(edge-.005-i*.012),t/20,3.8)for i in range(5)]for t in range(21)],
               "hem",flip=(side<0)!=(edge==1))
    g.grid([row(.921+i*.013,4)for i in range(6)],"hem",flip=side<0,st=lambda u,v:(v,u),repeat=(2,1))
    for t,r,m in [(.915,1.3,"brass"),(.984,1.8,"brass"),(1,2.4,"welt")]:
        g.line(row(t,4),r,m,6)
    # A row of pressed-in pleats and a small hanging finial at each cut.
    for u in (.15,.38,.63,.84):
        g.line(sample(16,lambda t:sample_coat(u,.025+.85*t,2)),1.6,"garnet",5)
    # The thread follows the gathered cloth to its hem. At eye level
    # these alternating split leaves almost vanish into the worn silk.
    for j in range(7):
        a=.104+j*.126
        for sign in (-1,1):
            def gilt(t):
                return sample_coat(a+sign*.042*sin(pi*t),.689+.217*t,4)
            g.line(sample(10,gilt),[.48+.92*sin(pi*t/10)for t in range(11)],
                   "brass" if j%2==0 else "welt",5)
        g.line(sample(7,lambda t:sample_coat(a,.748+.133*t,4.2)),1.18,"welt",5)
        if j%2==0:g.bead(sample_coat(a,.709,6),3.6,"brass",6,4)
    for j in range(1,38):
        if j%4==0:continue
        p=under[-1][j]
        drop=16+14*sin(j*3.1+side)
        g.line([p,add(p,(2,-9,4)),add(p,(3,-11-drop,3)),add(p,(8,-19-drop,9))],
               [1.71,1.35,.86,.46],"satin" if j%3 else "silk",5)
    for u in (.025,.37,.64,.975):
        p=sample_coat(u,.95,6)
        g.bead(p,4.2,"gold",7,4)
        g.line([p,add(p,(side*4,-30,3)),add(p,(side*8,-48,8))],[1,1.8,4],"copper",6)
    g.save("tail_"+("l" if side<0 else "r"),"Split and pleated oxblood coat with a second scalloped lining")


def tabard(back):
    g=Garment()
    sign=1 if back else -1
    def point(u,t,h=0):
        x=(u-.5)*2
        w=(87-17*t) if not back else (92-11*t)
        d=130+(233 if back else 94)*t**1.27+12*sin(pi*t)
        if back:d+=8+143*(1-exp(-11*t))*exp(-1.85*t)
        d+=16*t*sin(7*u+t)+7*sin(13*u+.7*t)-4*abs(x)+h
        drop=(513 if back else 397)+(94 if back else 70)*(1-abs(x))**1.35+6*sin(8*u)
        return (w*x-26*t*t,44-drop*t,sign*d)
    g.grid([[point(i/12,j/16)for i in range(13)]for j in range(17)],"damask" if back else "garnet",
           flip=back,back="flock",repeat=(1,2))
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


STREAMERS=[(143,111,100),(163,100,91),(182,91,78),(209,78,67),
           (125,83,70),(145,70,62),(182,62,47)]


def streamer(index):
    length,start,end=STREAMERS[index]
    g=Garment()
    torn=index in (3,6)
    def point(u,t,h=0):
        f=2*u-1
        width=(start+(end-start)*t)*(.5+.039*sin((index+t)*3.94))
        x=f*width+5.4*sin(4*t+index)*sin(pi*t)
        y=11-t*(length+22)
        if torn:
            y+=t**2.3*(56*(1-abs(f))+19*sin(14*u)+9*cos(37*u)-13*f)
        z=6*sin(t*5+index)*sin(pi*t)+sin(8*u+.67*(index+t))*7+cos(21*u-2*(index+t))*2.1+h
        return x,y,z
    g.grid([[point(i/14,j/15) for i in range(15)]for j in range(16)],
           "scarf" if index<4 else "figured",flip=True,back="silk")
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
