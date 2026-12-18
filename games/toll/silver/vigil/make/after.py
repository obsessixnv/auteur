"""What the bell contains. Two sky vaults, escaped souls and the petalled skirt."""
from atelier import *
from actors import star
from heavens import smooth
from PIL import ImageFilter

def vault(name,texture):
    # A two-sided shell. Each horizontal sample has the same longitude as
    # the horizon used in play. The outer wall is behind the view.
    m=Mesh(name)
    n=48;rows=19
    def vertex(i,j,k=0):
        lon=TAU*(i%n)/n-PI
        lat=(.5-j/rows)*2.113
        r=31.324+k*.121
        return (r*sin(lon)*cos(lat),r*sin(lat),-r*cos(lon)*cos(lat))
    for j in range(rows):
        for i in range(n):
            for k in [0,1]:
                path=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
                if k:path=path[::-1]
                ps=[vertex(a,b,k) for a,b in path]
                # Padding keeps the poles inside the image.
                m.face(ps,uvs=[(a/n,.068+.864*b/rows) for a,b in path])
    for j in [0,rows]:
        for i in range(n):
            q=[vertex(i,j),vertex(i+1,j),vertex(i+1,j,1),vertex(i,j,1)]
            m.face(q[::-1] if j==rows else q)
    m.write(name)
    saveimage(texture,name+'c')
    saveimage(np.zeros_like(texture)+np.array([128,128,255]),name+'n')
    saveimage(np.zeros_like(texture)+np.array([0,214,0]),name+'f')

def skies():
    # The ridges and peaks stay in the same place across both outcomes.
    w=1792;h=700
    src=Image.open('art/vespers.png').convert('RGB')
    # As in vault(), the source covers latitudes +1.223 to -1.223.
    px=src.width/(2*pi)
    top=(.686*src.height-1.223*px)
    box=(0,round(top),src.width,round(.686*src.height+1.223*px))
    src=src.crop(box).resize((w,h),Image.Resampling.LANCZOS)
    tex=np.asarray(src,dtype=np.float32)
    y,x=np.mgrid[0:h,0:w].astype(np.float32)
    alt=1.223*(1-2*y/h)
    lon=TAU*x/w-PI
    light=np.clip((.47*tex[:,:,0]+.37*tex[:,:,1]+.16*tex[:,:,2])/244,0,1)
    streaks=np.minimum(1,np.maximum(.0,tex[:,:,0]/206-tex[:,:,2]/147))
    day=tex*np.array([1.13,1.13,1.09])+np.array([31,36,32])
    mask=smooth(.08,.72,alt)
    day+=mask[:,:,None]*np.array([12,36,64])
    day-=smooth(.81,1.14,alt)[:,:,None]*np.array([14,11,22])
    a=((np.sin((lon+.27)*.5)*2)**2+(alt-.39)**2)**.5
    glow=np.exp(-a*3.1)
    day+=glow[:,:,None]*np.array([116,103,63])
    # Thin shafts in the mist around the dawn.
    rays=np.arctan2(alt-.39,lon+.27)
    radial=.55+.23*np.sin(23*rays)+.13*np.cos(41*rays)+.07*np.cos(67*rays)
    day+=(glow*radial)[:,:,None]*np.array([62,91,71])
    day+=np.exp(-(a/.098)**6)[:,:,None]*np.array([193,202,166])
    day=np.clip(day,0,255)
    v=light*(1-smooth(.11,.643,alt)*.417)
    night=np.array([5,12,25])+v[:,:,None]*np.array([31,61,83])
    night+=streaks[:,:,None]*np.array([12,8,7])
    angle=alt-.62+.183*np.sin(4*lon)+.076*np.sin(9*lon)+.03*np.sin(14*lon)
    ribbons=np.exp(-np.abs(angle)*9.4)*(.57+.36*np.sin(13*lon+1.6*alt)+.105*np.cos(111*lon))
    night+=ribbons[:,:,None]*np.array([28,86,103])
    night+=np.exp(-np.abs(alt-.019)*7)[:,:,None]*np.array([9,13,23])
    night=Image.fromarray(np.uint8(np.clip(night,0,255)))
    d=ImageDraw.Draw(night,'RGBA')
    rnd=random.Random(9217)
    for i in range(3967):
        a,b=rnd.randrange(w),rnd.randrange(int(h*.485))
        if b>h*.447 and tex[b,a,0]<116:continue
        color=rnd.choice([(165,209,255),(255,237,192),(219,234,254)])
        L=rnd.randrange(83,247)
        if i%29==0:
            q=rnd.choice((2,2,3,4))
            d.line((a-q,b,a+q,b),fill=(*color,58))
            d.line((a,b-q,a,b+q),fill=(*color,63))
            d.ellipse((a-1,b-1,a+1,b+1),fill=(*color,76))
        d.point((a,b),fill=(*color,L))
    for i in range(147):
        a=rnd.randrange(w)
        b=rnd.randrange(int(.462*h),int(.53*h))
        if tex[b,a,0]<120:d.line((a,b,a,b+1),fill=(161,216,252,117))
    vault('morning',day)
    vault('midnight',np.asarray(night))

def petal():
    m=Mesh()
    rings=[(-3.56,2.25),(-3.49,2.319),(-3.358,2.32),(-3.269,2.279),(-3.032,2.04),(-2.586,1.72),(-2.036,1.541),
           (-.855,1.442),(-.744,1.483),(-.561,1.451),(-.431,1.339),(-.277,1.421),(-.176,1.406),(.024,1.207),(.261,.54)]
    cols=['gold','bronze','gold','bronze','bronze','bronze','bronze','gold','verdigris','bronze','bronze','gold','bronze','bronze']
    n=6
    def point(j,k,z=0):
        y,r=rings[j]
        a=(k-n/2)*PI/6/n*.993
        return (sin(a)*(r-z*.162),y,cos(a)*(r-z*.162))
    for j in range(len(rings)-1):
        for k in range(n):
            for z in [0,1]:
                q=[point(a,b,z) for a,b in [(j,k),(j,k+1),(j+1,k+1),(j+1,k)]]
                if z:q=q[::-1]
                m.face(q,'teal' if z else cols[j])
        for k in (0,n):
            q=[point(a,k,b) for a,b in [(j,1),(j,0),(j+1,0),(j+1,1)]]
            if not k:q=q[::-1]
            m.face(q,'ice')
    for j in [0,len(rings)-1]:
        for k in range(n):
            q=[point(j,k,0),point(j,k,1),point(j,k+1,1),point(j,k+1,0)]
            if j:q=q[::-1]
            m.face(q,'ice')
    for j in range(3):
        with m.at(r=ry((j-1)*.172)):
            m.rod((0,-2.083,1.553),(0,-.941,1.46),.018,'gold',5)
            m.rod((0,-2.54,1.753),(0,-3.081,2.117),.029,'gold',6,.016)
    m.hoop((0,-1.653,1.511),.211,.022,'gold',18,5,rx(PI*.5))
    star(m,(0,-1.653,1.539),.309,.047,.061,'ice')
    m.write('petal')

def flock():
    # One soul. The wings have independent hinges and three trailing tips.
    m=Mesh()
    with m.at(r=rx(-PI*.5)):
        m.lathe((0,0,0),[(-.21,.012),(-.06,.049,.043),( .03,.054,.062),(.13,.027),(.169,.031),(.224,.003)],
                ['ice','ice','pearl','ice','pearl'],8,True)
    for i in (-1,1):
        m.rod((0,0,.063),(.082*i,-.041,.371),.031,'ice',4,.003)
    m.write('spirit')
    for i in (-1,1):
        m=Mesh()
        with m.at(r=rx(PI*.5)):
            for points,col in [([(0,-.082),(.223,-.057),(.321,.003),(.14,.071),(0,.068)],'ice'),
                               ([(.136,.069),(.506,.14),(.291,-.023)],'pearl'),
                               ([(.151,.036),(.491,.023),(.244,-.093)],'ice'),
                               ([(.131,-.011),(.461,-.091),(.224,-.126)],'ice')]:
                # Each separate quill is a convex tapered prism.
                m.profile((0,0,0),[(a*i,b) for a,b in points],.012,col)
        m.write('pinion_l' if i<0 else 'pinion_r')
    m=Mesh()
    m.hoop((0,0,0),1.019,.032,'ice',52,6,rx(PI*.5))
    m.hoop((0,0,0),1.22,.014,'ice',52,5,rx(PI*.5))
    for i in range(20):
        with m.at(r=rz(ring(i,20))):
            m.rod((0,.983,0),(0,1.34+.236*(i%2),0),.046,'pearl',6,.009)
    star(m,(0,0,0),1.02,.083,.061,'ice')
    m.write('heart')

def make():
    skies();petal();flock()

def place(s):
    s.body(600,(0,-85,0),'morning',unlit='on')
    s.body(601,(0,-85,0),'midnight',unlit='on')
    s.body(602,(0,-85,0),shape='box 63 48 .14',col=(.026,.028,.043),yaw=.554)
    for i in range(12):s.body(610+i,(0,-50,0),'petal',emission='2 4 5 mask')
    s.body(622,(0,-50,0),'heart',emission='4 6 8 mask',additive='on')
    s.body(623,(0,-50,0),'heart',emission='7 4 2 mask',additive='on')
    for i in range(5):s.val('flap'+str(i))
    for i in range(26):
        id=630+i
        s.body(id,(0,-50,0),'spirit',emission='3 4 6 mask',additive='on')
        for side in (-1,1):
            s.mount(2900+i*2+int(side>0),id,'pinion_l' if side<0 else 'pinion_r',
                    rotate=('-z' if side<0 else 'z')+' flap'+str(i%5),emission='3 4 5 mask',additive='on')
    for i in range(3):
        s.body(660+i,(0,-50,0),shape='ball .008',light='1 .712 .371 64200 9.451')
        s.body(663+i,(0,-50,0),shape='ball .008',light='.191 .612 1 52600 9.237')
