"""An equirectangular dusk, painted in many passes on the CPU. No photo textures."""
from atelier import *
from PIL import ImageFilter
AZ=-.554
ALT=.254

def noise(width,height,nx,ny,g):
    v=g.standard_normal((ny,nx),dtype=np.float32)
    d=np.pad(v,2,'wrap')
    pads=[round(width*2/nx),round(height*2/ny)]
    x,y=pads
    return np.asarray(Image.fromarray(d).resize((width+x*2,height+y*2),Image.Resampling.BICUBIC))[y:y+height,x:x+width]

def smooth(a,b,t):
    q=np.clip((t-a)/(b-a),0,1)
    return q*q*(3-2*q)

def colour(t,a,b):
    return np.array(a,np.float32)+(np.array(b,np.float32)-np.array(a,np.float32))*t[:,:,None]
def over(a,b,t):
    return a+(b-a)*t[:,:,None]
def resample(img,x,y):
    # Bilinear, wrapping horizontally
    h,w=img.shape
    x=np.minimum(x%w,w-.001)
    y=np.clip(y,0,h-2)
    a=x.astype(np.int32); b=y.astype(np.int32)
    u=x-a.astype(np.float32); v=y-b.astype(np.float32)
    return ((1-v)*((1-u)*img[b,a]+u*img[b,(a+1)%w])+v*((1-u)*img[b+1,a]+u*img[b+1,(a+1)%w])).astype(np.float32)
def clouds(width=2560,height=960):
    horizon=.686
    g=np.random.default_rng(907)
    y,x=np.mgrid[0:height,0:width].astype(np.float32)
    xrad=(x-width*.5)*(TAU/width)
    elev=(horizon*height-y)*(TAU/width)
    sun=((np.sin((xrad-AZ)*.5)*2)**2+(elev-ALT)**2)**.5
    glow=np.exp(-sun*2.7)
    back=smooth(.15,.83,1-np.cos(xrad-AZ))
    # Clear sky. The distant coast is below the picture centre.
    sky=colour(smooth(-.015,.74,elev),(213,127,83),(31,48,69))
    sky=over(sky,colour(smooth(0,.63,elev),(141,103,103),(25,43,65)),back*.88)
    sky=over(sky,colour(smooth(0,1,elev),(245,156,76),(233,119,51)),glow*.84)
    sky+=np.array([135,122,98],np.float32)*np.exp(-sun[:,:,None]*4.4)
    sky=over(sky,np.array([58,66,79],np.float32),smooth(.05,-.3,elev))
    # High torn cirrus.
    high=sum(noise(width,height,18*2**i,21*2**i,g)*.55**i for i in range(6))
    sweep=np.sin(xrad*4+high*.18)*16+high*5
    cirrus=sum(noise(width,height,38*2**i,92*2**i,g)*.51**i for i in range(4))
    cirrus=resample(cirrus,x,y+sweep)
    cirrus=smooth(.5,2,cirrus+high*.33)*smooth(.014,.22,elev)
    sky=over(sky,np.array([255,184,121],np.float32),cirrus*(.08+glow*.27))
    # Two distinct elevations of storm cloud, with high frequency scalloped edges.
    for layer in range(2):
        sx=8 if layer==0 else 17
        sy=15 if layer==0 else 35
        drift=sum(noise(width,height,15*2**i,12*2**i,g)*.51**i for i in range(6))
        thick=sum(noise(width,height,sx*2**i,sy*2**i,g)*(.59**i) for i in range(7))
        warped=resample(thick,x+drift*17,y+high*6+drift*8+sweep*.56)
        edge=warped+high*.17+smooth(.16,.97,elev)*.7+back*.25
        edge-=smooth(.27,.019,sun)*1.03
        if layer==1:edge-=.43
        # The darkest crowns have weak indirect light from the ember-filled air.
        dark=colour(smooth(.68,0,elev),(31,41,60),(106,69,69))
        dark+=np.array([115,54,24],np.float32)*glow[:,:,None]*.91
        dark+=np.clip(1.2-warped,-.2,1.3)[:,:,None]*np.array([12,6,6],np.float32)
        d=1/(sun+.0001)
        ix=(np.sin(AZ-xrad))*d;iy=(elev-ALT)*d
        backlit=np.clip((edge-resample(edge,x+ix*6,y+iy*6))*.79+.16,0,1)
        bright=backlit*(1-smooth(.09,.71,edge))
        dark+=np.array([155,88,37],np.float32)*bright[:,:,None]*(.18+glow[:,:,None]*1.23)
        opacity=smooth(-.14,.42,edge)*smooth(-.07,.08,elev)
        sky=over(sky,dark,opacity*(.79 if layer==0 else .65))
    sky+=np.array([73,75,47],np.float32)*np.exp(-sun[:,:,None]*8)
    # Wisps cut past the bright horizon.
    sky=over(sky,np.array([240,161,96],np.float32),np.exp(-np.abs(elev)*11)*.39)
    h=int(height*horizon)
    img=Image.fromarray(np.uint8(np.clip(sky,0,255)))
    # Specks of cold light above the clouds.
    rnd=random.Random(582)
    d=ImageDraw.Draw(img,'RGBA')
    for j in range(1121):
        a,b=rnd.randrange(width),rnd.randrange(h)
        if b>h*.87 or rnd.uniform(0,h)<b:continue
        d.point((a,b),fill=(238,219,189,rnd.randrange(40,153)))
    # Three bands of folded mountains.
    for layer,colour0 in enumerate([(130,83,84),(87,58,68),(52,46,61)]):
        ridges=np.zeros(width)
        for i in range(8):
            near=noise(width,1,14*2**i,1,g)[0]
            ridges+=np.abs(near)*.54**i
        ridges*=33-layer*7
        pts=[]
        for i,q in enumerate(ridges):
            a=TAU*(i/width-.5)
            val=(1-.26*max(0,cos(a-AZ)))
            pts.append((i,h+layer*16-int((q+14)*val)))
        d.polygon([(0,height)]+pts+[(width,height)],fill=(*colour0,[166,183,194][layer]))
        for j in range(121):
            x0=rnd.randrange(width)
            y0=pts[x0][1]
            d.polygon([(x0,y0),(x0+rnd.randrange(8,38),y0+12),(x0+22,y0+27)],
                      fill=(240,115,73,rnd.randrange(5,24)))
    # Needle peaks, timber roofs, lit chamber after chamber.
    def needle(q,b,body,cap,r,col):
        d.rectangle((q-r,b-body,q+r,b),fill=col)
        d.rectangle((q-r-1,b-body-2,q+r+1,b-body+2),fill=col)
        d.polygon([(q-r-1,b-body),(q,b-body-cap),(q+r+1,b-body)],fill=col)
        for x0 in range(q-r+1,q+r-1,4):
            for y0 in range(b-body+5,b-3,6):
                if rnd.random()<.22:d.line((x0,y0,x0,y0+1),fill=(242,147,69,104))
    for j in range(448):
        q=rnd.randrange(width)
        b=h+91+rnd.randrange(31)
        body=58+rnd.randrange(53)
        cap=rnd.randrange(6,23)
        r=rnd.randrange(4,17)
        if j%15==0:
            body+=rnd.randrange(29,66); cap+=rnd.randrange(21,54)
        col=rnd.choice([(42,40,52,244),(62,49,60,225),(47,46,61,239)])
        needle(q,b,body,cap,r,col)
        if j%13==0:
            for i in [-1,1]:needle(q+i*r,b,body-10,cap,3,col)
    d.rectangle((0,h+92,width,height),fill=(50,47,63,255))
    paint=np.array(img,dtype=np.float32)
    # A violet sea of cloud in the valley.
    fog=np.clip(smooth(.074,-.261,elev+high*.018)*.86,0,1)
    mist=colour(smooth(.05,-.41,elev),(194,114,80),(40,49,65))
    paint=over(paint,mist,fog)
    paint+=g.standard_normal(paint.shape,dtype=np.float32)*1.25
    saveimage(paint,'vespers')

def solar():
    # A radial, additive corona surrounding a black disc.
    n=512
    y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)]
    d=(x*x+y*y)**.5
    theta=np.arctan2(y,x)
    noise=fbm(n,[(8,.008),(16,.004),(32,.002),(64,.002),(128,.001)])
    filaments=sum(np.sin(k*theta+d*(k*.72))*.64**i for i,k in enumerate([30,71,143,249]))
    corona=np.exp(-np.maximum(0,(d-.33+noise)*11))*(.83+.18*filaments)
    t=smooth(.336,.328,d)
    c=np.array([249,193,113])*t[:,:,None]+corona[:,:,None]*np.array([255,131,41])
    c*=smooth(1,.8,d)[:,:,None]
    saveimage(c,'sunc')
    saveimage(np.zeros_like(c),'sunf')
    saveimage(np.zeros_like(c)+np.array([128,128,255]),'sunn')
    m=Mesh('sun',1)
    r=17.88
    # Centred square projected onto a shallow lightbox. Avoid shared UV discontinuities.
    m.box((0,0,0),(2*r,2*r,.016))
    m.uv=[((x+r)/(2*r),(y+r)/(2*r)) if abs(n[2])>.5 else uv for (x,y,z),n,uv in zip(m.ps,m.ns,m.uv)]
    m.write('sun')
    m=Mesh(None)
    m.lathe((0,0,0),[(-.013,5.51),(.013,5.51)],n=96,rot=rx(pi/2))
    m.write('moon')
    m=Mesh()
    for r,w in [(6.34,.056),(6.66,.018),(7.22,.025),(7.94,.014)]:
        m.hoop((0,0,0),r,w,'fire',90,5,rx(PI*.5))
    for i in range(72):
        with m.at(r=rz(ring(i,72))):
            a=8.04 if i%6==0 else 7.72 if i%3==0 else 6.93
            m.rod((0,6.42,0),(0,a,0),.034 if i%3 else .069,'fire',5,.011)
    m.write('aureole')

def heavens(s):
    s.options('world',horizon='art/vespers.png 360 .686 0')
    s.body(350,(0,-50,0),'sun',emission='5 4 3',additive='on',fade='skyglow')
    s.body(351,(0,-50,0),'moon',col=(.18,.096,.112),unlit='on')
    s.body(352,(0,-50,0),'aureole',emission='4 4 2 mask',additive='on',fade='skyglow')
