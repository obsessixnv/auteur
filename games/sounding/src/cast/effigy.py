"""The Keeper's face.

A station curve describes the skull. The same angular chart is evaluated for
the glTF vertices and the pigment, so the sculpted eyelids, tear channels and
vermilion edge register correctly through the close shot.
"""
import numpy as np
from PIL import Image
from .geometry import TAU, Mesh, column
from .loom import field, smoothstep, clamp, paint, darken

# Height above the jaw pivot, half width, depth radius, forward bias.
SECTIONS=np.array([
    [-.058,.007,.011,.062],[-.056,.018,.023,.058],
    [-.052,.029,.037,.052],[-.046,.039,.049,.043],[-.037,.049,.061,.036],
    [-.026,.059,.074,.026],[-.014,.065,.083,.019],[-.005,.069,.089,.014],
    [.008,.074,.094,.009],[.021,.078,.099,.005],[.035,.084,.103,.002],
    [.048,.086,.104,.0],[.060,.085,.103,.0],[.072,.084,.104,.0],
    [.085,.086,.106,-.001],[.103,.088,.108,-.002],[.119,.088,.108,-.004],
    [.133,.083,.103,-.006],[.145,.074,.093,-.012],[.154,.061,.081,-.016],
    [.162,.042,.058,-.017],[.166,.021,.029,-.017],[.1675,.006,.008,-.017]
])

def stations(y):
    xs=SECTIONS[:,0]
    idx=np.clip(np.searchsorted(xs,y)-1,0,len(xs)-2)
    a=xs[idx]
    b=xs[idx+1]
    h=b-a
    t=clamp((y-a)/h)
    s=t*t*(3.-2.*t)
    result=[]
    for q in SECTIONS[:,1:].T:
        slope=np.gradient(q,xs)
        result.append((1.-s)*q[idx]+s*q[idx+1]+t*(1.-t)*h*((1.-t)*slope[idx]-t*slope[idx+1]))
    return result

def chart(u,v):
    # Extra angular resolution at the lid margin and the bridge.
    u=2.*u-1.
    angle=1.38*u+(np.pi-1.38)*u**7
    y=np.interp(v,[0,.111,.31,.535,.743,.886,1.],
                 [-.058,-.033,.0,.04,.078,.119,.1675])
    width,depth,bias=stations(y)
    x=width*np.sin(angle)
    return x,y,bias+depth*np.cos(angle),smoothstep(.02,.58,np.cos(angle))

def details(x,y):
    # Almond aperture and bent upper lash, tapering at both canthi.
    x=np.abs(x)
    s=(x-.0338)/.0225
    bulge=clamp(1.-s*s)**.714
    line=.0595+.00318*s
    upper=line+.0059*bulge
    lower=line-.00383*bulge
    brow=.0821+.0037*np.sin(1.91*(s+.49))-.0038*s*s
    t=x/.0248
    mouth=-.0062-.0028*t**2+.00094*np.sin(np.pi*t)
    bow=.0036*clamp(1.-t**2)**.71+.00235*np.exp(-((x-.0065)/.005)**2)
    lowerlip=.0053*clamp(1.-t*t)**.77
    return s,bulge,upper,lower,brow,t,mouth,bow,lowerlip

def porcelain(m):
    n,rows=112,85
    u,v=np.meshgrid(np.arange(n)/n,np.linspace(0,1,rows))
    x,y,f,front=chart(u,v)
    s,k,up,lo,brow,t,mouth,bow,lip=details(x,y)
    def mound(x0,y0,r,h):
        return np.exp(-((np.abs(x)-x0)/r)**2-((y-y0)/h)**2)
    def trace(dx,dy):
        return np.exp(-((y-dx)/dy)**2)
    p=.0072*mound(.046,.036,.022,.017)
    p-=.0038*mound(.054,.012,.014,.025)
    p+=.0027*mound(.018,-.003,.028,.016)
    p-=.004*mound(.027,-.002,.007,.009)
    p+=.0042*mound(0,-.037,.024,.012)
    p-=.0026*mound(0,-.019,.02,.004)
    # Eyebrow, socket, lower orbit, cornea, upper and lower folds.
    p+=.0064*mound(.031,.084,.026,.0087)
    p-=.0108*mound(.036,.064,.03,.015)
    p+=.0047*mound(.035,.058,.019,.011)
    p+=k*(.0039*trace(up+.0021,.0036)+.0023*trace(lo-.0019,.0038))
    p-=k*(.00119*trace(up+.0072,.0019)+.0009*trace(lo-.0064,.0019))
    # Root, nose bridge, tip, cartilage wings and the subnasal depression.
    p+=.0049*mound(0,.068,.011,.028)
    p+=.0127*mound(0,.043,.0095,.024)
    p+=.0133*mound(0,.0278,.011,.0097)
    p+=.0069*mound(.012,.024,.0058,.0057)
    p-=.0032*mound(.0094,.02,.00365,.00265)
    p+=.0018*mound(.004,.012,.0026,.0065)
    p-=.00146*mound(.017,.014,.0038,.007)
    # Cupid's bow, softer lower lip and a closed, slightly downturned mouth.
    p+=.0038*trace(mouth+bow*.511,.0031)*clamp(1.-t*t)**.701
    p+=.0048*trace(mouth-lip*.593,.0036)*clamp(1.-t*t)**.747
    p-=.0017*trace(mouth,.001)*clamp(1.-t*t)**.62
    normal_depth=f+p*front
    points=column(x,y,-normal_depth)
    m.rings('portrait',points,v=np.linspace(0,1,rows),capmat='porcelain')

def bake(folder,n=896):
    rng=np.random.default_rng(986)
    u,v=np.meshgrid((np.arange(n,dtype=np.float32)+.5)/n,(np.arange(n,dtype=np.float32)+.5)/n)
    x,y,f,face=chart((u-.008)/.984,(1.-v-.008)/.984)
    s,k,up,lo,brow,t,mouth,bow,lip=details(x,y)
    def noise(a,b):
        return field(rng,u,v,a,b)
    def shade(x0,y0,w,h):
        return np.exp(-((np.abs(x)-x0)/w)**2-((y-y0)/h)**2)*face
    def mark(y0,width,edge=.00048):
        return 1.-smoothstep(width-edge,width+edge,np.abs(y-y0))
    def band(y0,y1,edge=.00049):
        return smoothstep(y0-edge,y0+edge,y)*(1.-smoothstep(y1-edge,y1+edge,y))
    def streak(x0,width):
        return 1.-smoothstep(width-.00037,width+.00037,np.abs(x-x0))
    wide=noise(13,15);vein=noise(39,44)
    clay=noise(73,98)
    spot=noise(181,213)
    dust=rng.normal(size=x.shape).astype(np.float32)
    glint=clamp(.268+.321*spot+.339*clay+.21*dust+.22*vein)
    vein0=np.abs(wide*.64+.317*vein+.058*clay+.014*spot)
    web=(1.-smoothstep(.0,.046,vein0))*smoothstep(-.4,.42,vein+.34*spot)
    c=paint((190,179,156),(220,211,198),clamp(.51+.31*wide+.23*vein))
    c=darken(c,1.+.037*clay+.031*spot+.026*dust-.119*web)
    h=.141*clay+.089*vein+.063*spot+.034*dust-.147*web
    metal=.116+.034*clay
    rough=.468+.066*vein+.042*spot+.102*web
    stain=.23*shade(.055,.029,.018,.016)+.106*shade(.011,.026,.015,.013)
    c=paint(c,(158,93,76),stain)
    shade0=.278*shade(.041,.064,.035,.017)+.229*shade(.07,.058,.018,.051)
    shade0+=.318*shade(.027,.011,.014,.012)+.23*shade(0,-.017,.023,.005)
    c=paint(c,(44,35,34),shade0)
    # Inlaid gilding. Two deliberate hairline fractures leave the diadem,
    # and tears travel down slightly different channels in each cheek.
    gilt=np.zeros_like(x)
    black=np.zeros_like(x)
    for sign in (-1,1):
        a=.043+.161*(.059-y)+.00047*vein+.0003*clay
        b=.056+.043*(.059-y)+.00043*vein
        foot=.017 if sign>0 else .024
        tear=streak(sign*a,.00097)*band(foot,.057)
        tear+=streak(sign*b,.00037)*band(.042,.062)
        drop=1.-smoothstep(.57,1.12,((x-sign*(.043+.161*(.059-foot)))/.00184)**2+((y-foot)/.0038)**2)
        gilt+=tear+drop
        black+=streak(sign*a,.00188)*band(foot,.057)
        cut=.027+.36*(.103-y)+.00126*vein+.00051*clay
        gilt+=streak(sign*cut,.00041)*band(.081,.128)
        gilt+=streak(sign*(.047+.137*(.099-y)+.0011*vein),.00039)*band(.085,.123)
    gilt=clamp(gilt*face)
    c=paint(c,(43,30,27),clamp(black*face))
    c=paint(c,paint((128,78,43),(233,190,115),glint),gilt)
    metal+=.66*gilt
    h+=.51*gilt
    # Gilded cracks step from the brow and temple to the cheek. The wider
    # dark channel catches the light on either side of the fine metal inlay.
    cuts=np.zeros_like(x)
    joints=np.zeros_like(x)
    def line(points,width):
        sy,sx=np.asarray(points).T
        a=np.interp(y,sy,sx)+.00063*vein+.00042*clay+.00028*spot
        span=np.minimum(y-sy[0],sy[-1]-y)
        pressure=clamp(.52+.53*smoothstep(.0,.004,span)+.18*vein+.078*spot)
        body=smoothstep(-.00037,.00031,span)
        return streak(a,width*pressure)*body,streak(a,width*pressure+.00088)*body
    for points,width in [
        ([(-.037,-.023),(-.029,-.033),(-.026,-.036),(-.023,-.035),(-.011,-.049),
          (-.003,-.047),(.005,-.054),(.016,-.058),(.022,-.053),(.03,-.061),(.035,-.059),(.046,-.057),
          (.052,-.049),(.058,-.051),(.062,-.049),(.075,-.059),(.079,-.055),(.091,-.064),
          (.102,-.062),(.115,-.069)],.00093),
        ([(.019,-.054),(.023,-.046),(.029,-.043),(.038,-.029)],.00059),
        ([(.066,-.053),(.074,-.039),(.077,-.032)],.00048),
        ([(-.026,-.036),(-.018,-.029),(-.015,-.019)],.00039),
        ([(.032,.065),(.044,.056),(.056,.05),(.062,.041)],.00049),
        ([(.08,.034),(.089,.024),(.102,.019),(.109,.015),(.121,.022)],.00051)
    ]:
        trace,gap=line(points,width)
        cuts=np.maximum(cuts,trace)
        joints=np.maximum(joints,gap)
    cuts*=face
    joints*=face
    c=paint(c,(57,42,37),.72*joints)
    c=paint(c,paint((128,74,37),(241,196,129),clamp(.34+glint)),cuts)
    metal+=.779*cuts
    rough=rough*(1.-cuts)+.222*cuts
    h+=.89*cuts-.224*joints
    # Eyeliner, a narrow light left under the eyelid and a metallic brow.
    fade=1.-smoothstep(.936,1.067,np.abs(s))
    eye=clamp(band(lo-.00091,up+.00084)*fade*face)
    line=clamp((mark(up,.00186)+mark(lo,.00112))*fade*face)
    sclera=band(lo+.0011,up-.0017)*clamp(k*2.35)*face
    giltbrow=mark(brow,.00113+.00084*clamp(1.-np.abs(s)))*face*(1.-smoothstep(.921,1.291,np.abs(s)))
    lash=mark(up+.006,.00081,.00058)*k*face
    c=paint(c,(47,31,29),.43*lash)
    c=paint(c,(64,44,33),giltbrow)
    c=paint(c,(20,26,28),clamp(eye+line))
    # A stained glass iris. A raised eyelid darkens the upper arc. In
    # floodlight the tiny flecks and the gilding under the kohl shine out.
    orb=band(lo+.0003,up-.00046)*clamp(k*2.83)*face
    irisx=(np.abs(x)-.033)/.0075
    irisy=(y-.05938)/.0074
    radius=np.hypot(irisx,irisy)
    frame=1.-smoothstep(.97,1.126,radius)
    iris=1.-smoothstep(.792,.937,radius)
    pupil=1.-smoothstep(.269,.407,radius)
    a=np.arctan2(irisy,irisx)
    thread=.26*np.sin(21*a+vein+.39*clay)+.17*np.sin(9*a+clay)
    mineral=clamp(.52+.197*vein+.179*spot+.1*clay+thread-.39*irisy)
    eye=paint((29,77,79),(108,172,174),clamp(.52+.14*spot+.21*vein))
    eye=paint(eye,(13,22,32),frame)
    eye=paint(eye,paint((34,97,103),(168,228,203),mineral),iris)
    eye=paint(eye,(23,32,34),pupil)
    catch=np.exp(-((np.abs(x+.002)-.033)/.00113)**2-((y-.061)/.00129)**2)
    rimlight=(1.-smoothstep(.023,.16,np.abs(radius-.473)))*smoothstep(-.21,.68,-irisy)
    eye=paint(eye,(239,247,233),clamp(1.38*catch+.33*rimlight))
    lid=smoothstep(0,.0027,up-y)
    c=paint(c,darken(eye,.571+.429*lid),orb)
    light=orb*clamp(.23*(1.-frame)+(.61+.23*mineral)*iris*(1.-pupil)+2.*catch+.78*rimlight)
    light=clamp(light*clamp(.49+.61*lid)+.149*cuts+.067*gilt)
    h+=giltbrow*.31+line*.11
    rough-=sclera*.262
    metal+=.35*giltbrow+.21*line
    # Quiet mineral pigment on the carved lips. Nostrils sit inside the
    # underside of the tip rather than projecting from the surface.
    nostril=shade(.00935,.0204,.00376,.00173)
    nose=shade(.003,.019,.017,.00242)
    c=paint(c,(36,24,21),clamp(1.17*nostril+.243*nose))
    pigment=band(mouth-lip,mouth+bow,.00071)*face*(1.-smoothstep(.92,1.08,t))
    c=paint(c,darken((112,55,50),1.+.13*clay+.09*spot+.04*dust),pigment)
    c=paint(c,(45,25,24),mark(mouth,.000948)*face*(1.-smoothstep(.889,1.057,t)))
    c=paint(c,(186,128,100),.411*mark(mouth-lip*.721,.00069)*pigment)
    rough-=.138*pigment
    dv,du=np.gradient(h)
    normal=np.dstack((-du,-dv,np.ones_like(h)))
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    maps=(c,(normal+1.)*127.5,np.dstack([light,np.clip(rough,.14,.95),clamp(metal)])*255.)
    for pixels,key in zip(maps,('dye','stitch','wax')):
        Image.fromarray(np.rint(pixels).clip(0,255).astype(np.uint8)).save(folder/f'mask_{key}.png',compress_level=2)
