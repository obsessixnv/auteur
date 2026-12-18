"""Hand mixed tileable stone, from cut seams to pores."""
from atelier import *

def stone(name='marble',size=512,paver=False):
    rng=np.random.default_rng(283)
    n=size
    def noise(freqs,seed):return fbm(n,freqs,seed)
    bed=noise([(2,.42),(4,.28),(8,.16),(16,.08),(32,.07),(64,.05),(128,.045)],481)
    grit=noise([(16,.21),(32,.19),(64,.16),(128,.21),(256,.2),(512,.13)],24)
    pore=noise([(128,.16),(256,.21),(512,.28)],1039)
    y,x=np.mgrid[0:n,0:n]/n
    if paver:
        r=1+grit*.016
        dx=x*4+bed*.011+pore*.008
        dz=y*6-grit*.01
        ix=np.floor(dx)
        dx=dx%1
        dz+=.5*(ix%2)
        iz=np.floor(dz)
        dz=dz%1
        dist=np.minimum(np.minimum(dx,1-dx)*1.5,np.minimum(dz,1-dz)) + grit*.011+pore*.009
        id=rng.standard_normal((4,6))[ix.astype(int)%4,iz.astype(int)%6]
        edge=np.clip((.026-dist)*27,0,1)
        mortar=np.clip((.012-dist)*95,0,1)
        wet=np.clip((bed+pore*.084+grit*.11+.01)*7,0,1)
        coeff=(.96+.12*id+bed*.12+grit*.11+pore*.07-edge*.19-mortar*.46-wet*.168)
        c=np.array([113,119,124])*coeff[:,:,None]
        h=-edge*2.7-mortar*1.72+bed*3+grit*.36+pore*.24+id*.53
        rough=.489+grit*.09+pore*.085-wet*.246+edge*.29
        metal=.092+wet*.063
        d=np.clip((edge*.6+mortar*.33+.052-bed*.04-grit*.016),0,1)
    else:
        mold=np.clip((-bed*1.32+grit*.17-.05)*2.12,0,1)
        wear=np.clip((-grit+.13*pore-.45)*2.6,0,1)
        calc=np.clip((bed+grit*.19-.31)*3.1,0,1)
        coeff=.99+grit*.15+pore*.117+bed*.18+calc*.1-wear*.23-mold*.078
        c=np.array([160,153,140])*coeff[:,:,None]
        c=c-mold[:,:,None]*np.array([28,20,19])
        h=bed*2+grit*.58+pore*.35-wear*.59
        rough=.69+grit*.19+pore*.065+mold*.13
        metal=np.zeros_like(rough)
        d=np.clip(.14+.24*wear-.13*grit-.084*bed,0,1)
    f=np.stack([d,rough,metal],axis=-1)*255
    for suf,a in zip('cfn',(c,f,normalmap(h,1 if paver else .81))):saveimage(a,name+suf)

def post(m,h=4.8):
    m.lathe((0,0,0),[(-.14,.91),(.23,.908),(.28,.834),(.38,.816),(.47,.697),(.51,.722),(.57,.633),(.74,.592)],n=8,off=pi/8)
    rings=max(1,int((h-.7)*1.34))
    step=(h-.69)/rings
    for j in range(rings):
        m.lathe((0,.69+j*step,0),[(0,.55),(.032,.592),(step-.016,.584),(step,.55)],n=16)
    for i in range(8):
        with m.at(r=ry(ring(i,8))):
            m.lathe((0,.45,.564),[(.11,.119),(.17,.135),(.235,.101),(h-.47,.088),(h-.421,.122),(h-.291,.114)],n=8,smooth=True)
    m.lathe((0,h,0),[(-.15,.608),(-.097,.729),(.027,.731),(.072,.701),(.19,.807),(.22,.824),(.32,.844),(.374,.792)],n=8,off=pi/8)
def archpoint(width,start,angle,i):
    a=angle*PI/3
    return (i*width*(cos(a)-.5),start+width*sin(a))
def arch(m,width,start,d=.8,w=.39,n=11):
    for i in [-1,1]:
        for j in range(n):
            a=PI/3*(j+.005)/n;b=PI/3*(j+.995)/n
            p=[]
            for q,r in [(a,width),(a,width+w),(b,width+w),(b,width)]:
                p.append((i*((r*cos(q)-width*.5)),start+r*sin(q)))
            m.profile((0,0,0),p,d)
        for side in (-1,1):
            for j in range(n):
                def pt(t):
                    a=t*PI/3/n
                    return (i*((width+.08)*cos(a)-width*.5),start+(width+.08)*sin(a),side*d*.541)
                m.rod(pt(j),pt(j+1),.093,n=7,smooth=True)

def masonry():
    m=Mesh('floor',4.8)
    m.box((0,-.51,0),(11,1,39.8))
    m.write('road')
    m=Mesh('floor',4.8)
    m.box((0,-.51,0),(20.5,1,20.5))
    m.write('court')
    for name,height in [('post',4.8),('broken',2.52)]:
        m=Mesh('marble',2.34)
        post(m,height)
        m.write(name)
def scenery(s):
    s.prop((0,0,29.89),'road',relief=.012)
    s.prop((0,0,0),'court',relief=.012)
    for x,z,r in json.loads(Path('rules/space.ts').read_text().split('const pillars=')[1].split('function')[0].strip().replace(',.',',0.')):
        if z>-9:s.prop((x,0,z),'post' if z>=10 else 'broken')
    for z in [39,22]:s.prop((0,0,z),'portal')

    s.prop((0,0,10),'portal')
