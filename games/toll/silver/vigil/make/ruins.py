"""What still grows here. Trailing ivy, storm-felled thorns and pennants."""
from atelier import *
from engravings import disk,diamond,polar,rel

def leaf(m,p,rot,L,W,col):
    # A folded, pointed hollow diamond with a slightly darker underside.
    with m.at(p,rot):
        root=(0,0,0);tip=(0,L,-L*.111)
        left=(-W,L*.51,L*.053); right=(W,L*.46,L*.039)
        b=(0,L*.519,-L*.086);t=(0,L*.47,L*.119)
        loop=[root,right,tip,left]
        for j in range(4):
            m.face([t,loop[j-1],loop[j]],col)
            m.face([b,loop[j],loop[j-1]],col)
def pigments():
    # Keep the same palette coordinates so that leaves and masonry can share geometry tools.
    new=['201b1a','463325','b33b27','71231d','374236','87936b','d9973e','95612c',
         '526943','bdad67','53664b','ecd58c','eb7535','e4c080','e6551f','212e29']
    r=32
    c=np.empty((128,128,3))
    for j,key in enumerate(new):
        t=fbm(r,[(2,.119),(4,.082),(8,.043),(16,.047)],j)
        c[j//4*r:(j//4+1)*r,j%4*r:(j%4+1)*r,:]=np.array(rgb(key))*(1+t[:,:,None])
    saveimage(c,'leavesc')
    saveimage(np.zeros_like(c)+np.array([0,202,0]),'leavesf')
    saveimage(np.zeros_like(c)+np.array([128,128,255]),'leavesn')

def vine():
    m=Mesh()
    rnd=random.Random(822)
    for branch in range(11):
        a0=branch*.317-.218
        prev=None
        n=rnd.randrange(5,15)
        for j in range(n):
            h=-.203*j-.191*rnd.random()
            a=a0+sin(j*.583+branch)*.22
            r=.72+.036*sin(j*.69)
            p=(r*cos(a),h,r*sin(a))
            if prev is not None:m.rod(prev,p,.016,'teal',4,.012)
            prev=p
            for i in (-1,1):
                roll=PI+i*rnd.uniform(.48,1.112)
                rot=mm(ry(PI*.5-a),rxz(.3,roll))
                leng=rnd.uniform(.15,.303)
                leaf(m,p,rot,leng,.297*leng,rnd.choice(['verdigris','ash','teal','iron','silver']))
    m.texture='leaves';m.write('ivy')
    m=Mesh()
    for i in range(94):
        x=rnd.uniform(-1.88,1.88)
        z=rnd.uniform(-.661,.661)
        r=rnd.uniform(.061,.184)
        leaf(m,(x,.011+rnd.random()*.018,z),mm(ry(rnd.random()*TAU),rx(1.47+rnd.random()*.121)),r,r*.28,
             rnd.choice(['velvet','red','gold','bronze','fire','red','leather','velvet']))
    m.texture='leaves';m.write('drift')

def thorn():
    m=Mesh()
    rnd=random.Random(116)
    def twig(base,d,r,n):
        end=add(base,d)
        m.rod(base,end,r,'leather' if n<=2 else 'pitch',5 if n<3 else 7,r*.695)
        if n>1:m.oval(end,r*.717,'pitch',6,3,smooth=False)
        if n>0:
            length0=length(d)
            for i in range(2 if n>1 else 2):
                a=rnd.uniform(0,TAU)
                addv=unit((cos(a),rnd.uniform(-.34,.782),sin(a)))
                new=mul(unit(add(unit(d),mul(addv,.51+i*.78))),length0*rnd.uniform(.566,.838))
                twig(end,new,r*(.735-.176*i),n-1)
        elif rnd.random()<.77:
            for j in range(7):
                pos=add(end,(rnd.uniform(-.189,.189),rnd.uniform(-.159,.154),rnd.uniform(-.209,.209)))
                size=rnd.uniform(.191,.487)
                leaf(m,pos,mm(ry(TAU*rnd.random()),rxz(rnd.uniform(.511,2.214),TAU*rnd.random())),size,size*.418,
                     rnd.choice(['velvet','red','red','velvet','bronze','scarlet']))
    m.lathe((0,0,0),[(-4,.88),(-.28,.738),(.85,.51,.51,.235,-.11),(2.18,.44,.44,-.088,-.13),
                  (3.17,.39,.39,-.641,-.286),(4.11,.326,.334,-.472,-.461)],'pitch',10,True)
    twig((-.442,4,-.438),(1.09,1.879,.14),.31,5)
    twig((-.587,3.012,-.238),(-1.62,1.462,.328),.24,5)
    twig((-.17,2.161,-.181),(.682,1.203,1.419),.144,4)
    m.texture='leaves';m.write('thorn')

def banner():
    w=256;h=512
    c=Image.new('RGB',(w,h),(134,22,32))
    d=ImageDraw.Draw(c)
    for j in (0,1):
        for x,t,col in [(14,6,(203,112,41)),(21,3,(240,172,78)),(29,2,(235,163,66))]:
            x=x if j==0 else w-x
            d.line([(x,0),(x,h)],fill=col,width=t)
    p=(128,192)
    for r in [63,68,85]:disk(d,p,r,(238,156,62),5 if r==63 else 2)
    for i in range(18):
        a=ring(i,18)
        diamond(d,polar(p,77,a),11,4,(242,173,81),a)
    diamond(d,p,147,29,(231,139,49))
    diamond(d,p,84,17,(134,22,32))
    diamond(d,p,64,13,(234,159,61),PI*.5)
    disk(d,p,27,(241,175,76),7)
    for i in range(4):
        diamond(d,(128,345+37*i),17,9,(230,156,69))
    y,x=np.mgrid[:h,:w]
    wear=fbm(512,[(2,.089),(8,.041),(16,.087),(32,.064),(64,.061),(256,.071)],276)[:,:w]
    wear-=np.clip(y/512-.51,0,1)*.52
    dye=np.array(c)*(1+wear[:,:,None])
    saveimage(dye,'brocadec')
    saveimage(np.zeros_like(dye)+np.array([0,194,0]),'brocadef')
    saveimage(normalmap(wear+.051*np.cos(x-2*y),.683),'brocaden')
    rnd=random.Random(141)
    m=Mesh('brocade')
    # Wind bias, with small transverse folds. Fully closed front/back and ragged hem.
    n=31
    nr=12
    tatter=[rnd.random()**3*.49 for _ in range(n)]
    tatter[8]=.79;tatter[24]=1.01
    def vertex(i,j,k):
        u=i/(n-1);v=j/(nr-1)
        a=u*TAU;b=v*PI
        x=(u-.5)*1.421+v*v*.09
        y=-3.424*v+(.64*abs(u-.5)+.72*tatter[i])*v**3
        z=.097*sin(a*2.7+.66*b)+.038*sin(a*5-.43*b)+v*.42+.21*sin(b*1.69)+k*.021
        return (x,y,z)
    for i in range(n-1):
        for j in range(nr-1):
            for k in (-1,1):
                q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)][::-k]
                ps=[vertex(a,b,k) for a,b in q]
                m.face(ps,uvs=[(a/(n-1),b/(nr-1)) for a,b in q])
        for j in (0,nr-1):
            q=[vertex(a,j,k) for a,k in [(i,1),(i+1,1),(i+1,-1),(i,-1)]]
            m.face(q if j==0 else q[::-1])
    for j in range(nr-1):
        for i in (0,n-1):
            q=[vertex(i,a,k) for a,k in [(j,-1),(j+1,-1),(j+1,1),(j,1)]]
            m.face(q if i==0 else q[::-1])
    m.write('pennant')
    m=Mesh()
    m.rod((-.966,0,0),(.966,0,0),.049,'bronze',9)
    for i in [-1,1]:
        m.rod((i*.878,0,0),(i*1.161,0,0),.087,'gold',7,.006)
        m.rod((i*.14,0,.019),(i*.791,-.491,-.111),.023,'iron',6)
    m.write('pin')

def make():
    pigments();vine();thorn();banner()

def place(s):
    for i in (-1,1):
        for j,z in enumerate([45,39,33,27,22,16,10]):
            if (i<0 and j in [1,3,5])or(i>0 and j in [0,2,4,6]):
                s.prop((3.65*i,4.981,z),'ivy',yaw=-i*.682+j*.209)
            if (j+i)%2==1 or j==0:
                s.prop((i*3.22,.006,z+.685),'drift',yaw=j*.838+i)
        s.prop((5.42*i,.004,-3.819),'drift',yaw=i*.489)
        s.prop((8.82*i,.004,3.293),'drift',yaw=i*1.487)
        s.prop((4.6*i,5.67,-3.8),'ivy',yaw=-i*.73)
    for x,z,yaw in [(9.62,38,.51),(-9.066,24,.24),(11.48,15.92,1.41),(-12.2,1.53,2.39),(12.641,-3.06,5.067),(1.7,-13.7,2.376)]:
        s.prop((x,-1.07,z),'thorn',yaw=yaw)
    for i in range(3):s.val('cloth'+str(i))
    for i,(x,y,z,a) in enumerate([(5.71,4.52,40,-.92),(-5.71,4.91,31,.96),(5.78,4.52,25,-.927),
             (-5.77,4.79,18,.97),(7.21,6.53,10.05,PI),(-7.21,6.53,10.05,PI),
             (-9.83,6.29,-3,1.53),(9.83,6.29,3,-1.53),(-4.551,8.096,-2.971,.083),(4.538,8.139,-2.97,-.081)]):
        id=s.prop((x,y,z),'pin',yaw=a)
        s.mount(1550+i,id,'pennant',rotate='x cloth'+str(i%3))
