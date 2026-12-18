"""The fractured choir and its outer gallery.

For a pointed arch the two centres lie at the opposing spring points.
Each wedge can be removed separately. Profiled ribs follow the same arcs.
"""
from atelier import *
from actors import star
from stone import post

def section(m,base,profile,n=8):
    m.lathe(base,profile,n=n,off=pi/n)

def rib(m,W,h,d=.39,stem=.283,n=10,sides=(-1,1),breakage=(1,1),depth=0,detail=True):
    # The first and last radii differ a little to show the seams in raking light.
    for j in sides:
        count=int(n*breakage[0 if j<0 else 1])
        def cp(q,r):return (j*(cos(q*PI/(3*n))*(W+r)-W*.5),h+sin(q*PI/(3*n))*(W+r))
        for i in range(count):
            face=d+.01*sin(i*3.1)
            pts=[cp(i+.007,0),cp(i+.007,stem),cp(i+.993,stem),cp(i+.993,0)]
            m.profile((0,0,depth),pts,face)
            if detail:
                for k in (-1,1):
                    for r,w in [(.04,stem*.205),(stem*.81,stem*.14)]:
                        z=depth+(d*.5)*k
                        m.rod((*cp(i,r),z),(*cp(i+1,r),z),w,n=6,smooth=True)

def rose(m,p,r,d=.049,n=5,rich=False,ink=None):
    """Tracery lies in XY, the spring points of each lobe touch."""
    with m.at(p,rx(pi*.5)):
        m.hoop((0,0,0),r,d,ink,26,6)
    with m.at(p):
        for i in range(n):
            angle=ring(i,n)
            with m.at(r=rz(angle)):
                if rich:
                    m.hoop((0,.689*r,0),.253*r,d*.61,ink,14,5,rx(PI*.5))
                    m.rod((0,.11*r,0),(0,.48*r,0),d*.71,ink,6)
                else:
                    m.hoop((0,.588*r,0),.353*r,d*.61,ink,12,4,rx(PI*.5))
        m.hoop((0,0,0),.182*r,d*.67,ink,14,5,rx(PI*.5))

def crown(m,h,r):
    section(m,(0,h,0),[(0,r),(.07,r),(.125,.816*r),(.161,.808*r),(.228,1.08*r),(.307,1.02*r),(.339,.945*r)])

def lancet(m,left,width,y,seat,d,az=0,split=False):
    with m.at((left+width/2,0,az)):
        rib(m,width,y,d,.115,7,detail=False)
        for i in (-1,1):
            m.lathe((i*(width+.112)*.5,seat,0),[(0,.113),(.074,.141),(.15,.077),(y-seat-.065,.077),(y-seat,.126)],n=7)
        if split:
            rib(m,width*.441,y-.1,.178,.063,4,depth=.015,detail=False)
            m.lathe((0,seat,0),[(0,.062),(y-seat,.054)],n=7)

def balcony(m,width,h=1.04):
    # Narrow inverted-arch openings at the base.
    count=round(width/.73)
    step=width/count
    m.box((0,h*.108,0),(width,.24,.63))
    m.box((0,h*.236,0),(width,.058,.673))
    for j in range(count):
        x=(j+.5)*step-width*.5
        with m.at((x,0,0)):
            rib(m,step-.134,.64,.34,.086,4,detail=False)
        section(m,(x-.5*step,.22,0),[(0,.124),(.05,.121),(.093,.084),(.389,.076),(.445,.109)],6)
    m.box((0,h*.975,0),(width,.125,.434))
    m.box((0,h*1.07,0),(width,.091,.533))

def gallery(m,broken=False):
    W=5.21
    balcony(m,6.)
    flags=(.71,.16) if broken else (1.,1.)
    rib(m,W,3.54,.663,.431,10,breakage=flags)
    for i in (-1,1):
        with m.at((3.*i,0,0)):
            h=3.63 if not broken or i<0 else 3.424
            section(m,(0,-.8,0),[(0,.56),(1.05,.558),(1.23,.461),(1.4,.336),(h+.657,.332),(h+.94,.434)])
            crown(m,h-.192,.494)
            for k in (-1,1):
                section(m,(0,.24,k*.353),[(0,.142),(.065,.17),(.161,.151),(h-.56,.126),(h-.441,.177)])
            roof=6.9 if not broken else 4.12+(1-i)*1.22
            for j in range(ceil(roof-h)):
                m.box((0,h+.5+j*.953,0),(.68,.931,.694))
            if not broken:
                section(m,(0,h+3.782,0),[(0,.656),(.145,.65),(.274,.519),(.497,.581),(2.193,.057),(2.327,.037)])
                for k in (-1,1):
                    m.rod((0,h+3.38,k*.311),(0,h+5.036,k*.311),.104,n=7,end=.017)
    if not broken:
        rose(m,(0,6.566,0),.762,.075,n=6)
        for i in (-1,1):
            with m.at((1.313*i,0,0)):
                rib(m,2.4,3.61,.327,.16,7,detail=False)
                m.rod((-.992*i,5.123,0),(-.593*i,6.344,0),.079,n=7)

def portico(m):
    # A deep archivolt broken into individual stone voussoirs.
    rib(m,6.56,4.92,1.03,.684,14)
    rib(m,6.178,4.88,.714,.201,14,detail=False)
    for h in (-1,1):
        with m.at((h*3.673,5.12,0)):
            section(m,(0,0,0),[(0,.731),(.11,.88),(.253,.841),(.373,.59),(1.47,.56),(1.687,.68),(1.91,.713),(2.07,.63),(5.07,.06),(5.26,.011)])
            for j in (-1,1):
                section(m,(0,.243,j*.528),[(0,.143),(1.42,.156),(1.53,.168),(2.81,.031)],6)
        for j in (-1,1):
            with m.at((h*2.844,7.833,j*.56)):
                m.profile((0,0,0),[(-.41,0),(0,.58),(.41,0),(0,-.21)],.194)
    m.rod((0,10.36,0),(0,12.472,0),.352,n=8,end=.034)
    for i in (-1,1):m.rod((0,11.44,0),(.36*i,11.52,0),.092,n=8,end=.07)

def tower_leg(m):
    # Starts at the broken course on the fighting floor.
    for i in range(13):
        h=2.884+i*.852
        m.box((0,h+.42,0),(1.236,.836,1.182))
        m.box((0,h+.414,.611),(1.005,.838,.244))
    for j in (-1,1):
        section(m,(j*.629,2.797,.486),[(0,.243),(.163,.221),(5.36,.196),(5.52,.217),(5.78,.217),(6.1,.176),(9.996,.172),(10.178,.221)])
        section(m,(j*.652,2.777,-.531),[(0,.186),(.159,.212),(9.932,.189),(10.264,.226)])
    for i in range(4):
        crown(m,4.364+i*2.793,.996)
    with m.at((0,0,.722)):
        for y in [4.67,7.47,10.26]:
            lancet(m,-.37,.74,y+1.683,y,.251)
    section(m,(0,13.674,0),[(0,.883),(.183,.88),(.318,.74),(2.9,.706),(3.1,.835),(3.36,.816),(3.5,.699),(4.757,.677),(5,.927),(5.41,.907),(5.66,.714),(5.841,.748),(10.928,.109),(11.152,.061)])
    for j in (-1,1):
        for k in (-1,1):
            section(m,(.59*j,18.922,.573*k),[(0,.192),(.63,.16),(.72,.216),(.95,.205),(2.864,.024)],6)

def tower_cap(m):
    for i in (-1,1):
        with m.at((0,0,i*3.033)):
            rib(m,8.05,10.83,1.21,.817,13)
            for j in (-1,1):
                with m.at((3.256*j,0,0)):
                    m.rod((1.19*j,14.4,0),(1.16*j,18.283,0),.25,n=7)
                    m.box((.211*j,17.738,0),(2.017,1.381,.991))
            m.box((0,18.74,0),(9.719,.654,1.083))
        with m.at((4.53*i,0,0),ry(PI*.5)):
            rib(m,5.104,11.175,.747,.56,10)
            m.box((0,17.414,0),(6,2.884,.991))
    m.box((0,19.12,0),(10.78,.446,7.688))
    m.box((0,19.541,0),(10.489,.364,7.255))
    for i in range(14):
        x=(i-6.5)*.732
        m.box((x,19.89,3.45),(.311,.7,.318))

def spire(m):
    # Lead roof laid in courses.
    m.lathe((0,19.721,0),[(0,7.35,5.12),(.372,7.52,5.281),(.924,6.71,4.65),(2.1,5.41,3.77),(2.24,5.61,3.93),
           (7.331,2.147,1.512),(7.512,2.262,1.581),(8.2,1.815,1.273),(11.22,.29,.221)],
           ['iron','iron','pitch','bronze','iron','bronze','iron','iron'],4,off=pi*.25)
    for k in (-1,1):
        for j in (-1,1):
            m.rod((4.021*k,21.921,2.742*j),(.202*k,30.911,.156*j),.082,'bronze',6,.041)
    m.rod((0,30.77,0),(0,33.44,0),.087,'gold',8,.023)
    m.oval((0,31.25,0),.285,'gold',10,5)
    m.hoop((0,32.13,0),.493,.062,'gold',20,5,rx(PI*.5))
    star(m,(0,32.13,0),.825,.086,.099,'gold')
    for sgn in [-1,1]:
        with m.at((0,18.911,sgn*3.755)):
            for r in [1.73,1.874,2.149]:
                m.hoop((0,0,0),r,.081 if r>2 else .041,'gold',40,5,rx(PI*.5))
            m.lathe((0,0,-.064),[(-.07,1.84),(.06,1.844)],'pitch',32,rot=rx(PI*.5))
            star(m,(0,0,.064),1.46,.158,.061,'bronze')
            m.lathe((0,0,.149),[(-.02,.424),(.058,.414)],'fire',20,rot=rx(PI*.5))
            for j in range(24):
                with m.at(r=rz(ring(j,24))):
                    m.rod((0,1.287+(j%2)*.164,.068),(0,1.623,.063),.022 if j%2 else .042,'fire',5)

def axle(m):
    # Suspended at its actual centre of swing. Joists and bearing cups.
    m.box((0,11.486,0),(8.712,.813,.741),'leather')
    m.box((0,11.92,0),(8.798,.14,.922),'iron')
    for k in (-1,1):
        for j in [1.612,2.61,3.95]:
            m.box((k*j,11.446,0),(.174,.94,.85),'bronze')
            m.rod((k*j,11.446,.392),(k*j,11.446,.534),.094,'gold',7,.044)
        m.beam((k*1.47,11.77,0),(k*4.29,13.808,0),.292,'leather')
        m.beam((k*2.61,11.37,0),(k*4.54,9.748,0),.215,'leather')
        m.hoop((k*2.599,11.087,0),.131,.046,'gold',14,5,rx(PI*.5))
        for j in range(12):
            m.hoop((k*2.624,10.884-j*.23,.02),.154,.037,'bronze',10,4,mm(ry(j*PI*.5),rx(PI*.5)))
        m.rod((k*2.623,8.277,0),(k*2.623,7.57,0),.125,'gold',6,.018)
    m.box((0,11.273,0),(1.161,.624,1.032),'bronze')
    for i in [-1,1]:
        m.rod((0,11.048,i*.432),(0,11.048,i*.726),.319,'gold',12,.228)
        m.rod((0,11.048,i*.714),(0,11.048,i*.832),.16,'iron',10,.101)

def outerchapel(m):
    # A smaller, distant layer of the monastery.
    for i in range(4):
        x=(i-1.5)*3.211
        m.box((x,-4.776,0),(3.198,15.46,4.72))
        for j in (-1,1):
            with m.at((x,2.92,2.132*j)):
                rib(m,2.282,2.567,.63,.35,6,detail=False)
                for k in (-1,1):
                    m.rod((k*1.282,-.022,0),(k*1.282,2.637,0),.277,n=7)
        m.box((x,8.276,0),(3.2,1.354,4.726))
        for j in (-1,1):
            m.box((x-1.423,4.193,j*2.375),(.498,8.28,.573))
            m.lathe((x-1.423,8.237,j*2.375),[(0,.443),(.721,.417),(3.132,.033)],n=6)
    m.lathe((0,8.955,0),[(0,9.312,3.773),(.248,9.476,3.828),(4.223,8.829,.121)],n=4,off=pi*.25)
    with m.at((4.7,0,0)):
        section(m,(0,-2,0),[(0,2.3),(14.613,2.31),(14.801,2.561),(15.07,2.562),(15.46,2.274),(17.428,2.263),(17.599,2.547),(17.989,2.553),(26.965,.053)])

def causeway(m):
    # The road ends at a balcony over smaller cloisters.
    balcony(m,12.)
    m.box((0,-.655,-.463),(12.147,1.249,1.849))
    m.box((0,-1.29,-.397),(12.36,.16,2.025))
    for sign in (-1,1):
        with m.at((sign*6.01,0,-2.445),ry(PI/2)):
            balcony(m,4.93)
            m.box((0,-.394,0),(4.964,.759,1.346))
            section(m,(1.611*sign,-1.177,0),[(0,.571),(1.171,.568),(1.239,.472),(3.451,.449),(3.636,.551)])
        x=4.47*sign
        with m.at((x,-1.22,0)):
            section(m,(0,0,0),[(0,.551),(1.386,.543),(1.503,.436),(1.674,.44),(2.31,.372),(2.474,.455),(2.6,.416),(3.65,.057)])
    for i in range(3):
        with m.at(((i-1)*3.916,-4.189,0)):
            rib(m,3.456,0,1.385,.364,7,detail=False)
            m.box((-1.991,-4.455,0),(.576,9.33,1.53))
def make():
    for name,painter in [
        ('causeway',causeway),('gallery',lambda m:gallery(m)),('gallery_br',lambda m:gallery(m,True)),('portal',portico),
        ('spire_leg',tower_leg),('spire_vault',tower_cap),('chapter',outerchapel)]:
        m=Mesh('marble',2.52)
        painter(m);m.write(name)
    m=Mesh()
    spire(m);m.write('slate')
    m=Mesh()
    axle(m);m.write('axle')

def place(s):
    for j in (-1,1):
        s.prop((j*5.734,-.125,28),shape="box .61 .219 36.2",col=(.306,.33,.391))
    s.prop((0,0,50.768),'causeway')
    s.prop((.36,-1.84,62.741),'thorn',yaw=.469)
    s.prop((-9.814,-10.872,72.417),'chapter',yaw=PI)
    s.prop((7.633,-8.836,80.335),'chapter',yaw=PI*.94)
    # The four corner posts support the bell.
    for i in [-1,1]:
        for z in (-3.8,-9.86):
            s.prop((4.6*i,0,z),'spire_leg',col=(.84,.82,.824))
            if z<-8:s.prop((4.6*i,0,z),'broken')
        for j,z in enumerate([13,19,25,31,37,43]):
            variant=(i<0 and j in [2,4,5])or(i>0 and j in [1,3,5])
            s.prop((6.01*i,0,z),'gallery_br' if variant else 'gallery',yaw=i*pi*.5,col=(.847,.814,.782))
        for j,z in enumerate([-6,0,6]):
            s.prop((10.114*i,0,z),'gallery_br' if (j==1 and i<0) else 'gallery',yaw=i*pi*.5,col=(.9,.887,.869))
        for j,x in enumerate([0,5.994*i]):
            if i<0 and not x:continue
            s.prop((x,0,-10.539),'gallery_br' if x else 'gallery',col=(.839,.79,.78))
        s.prop((i*6.736,0,10.284),'gallery_br',yaw=PI)
        # Hanging lower cloisters stand well below the road.
        for j,z in enumerate([-13.28,7.57,35.6,50.2]):
            s.prop(((19.688+j*1.764)*i,-12.73-j*1.484,z),'chapter',yaw=i*1.36+j*.18,col=(.411,.467,.552))
        s.prop((i*9.144,-5.24,-26.326),'chapter',yaw=i*.28,col=(.442,.471,.561))
    s.prop((0,0,-6.8),'spire_vault',col=(.885,.844,.808))
    s.prop((0,0,-6.8),'slate',emission='5 3 2 mask')
    s.prop((0,0,-6.8),'axle')
