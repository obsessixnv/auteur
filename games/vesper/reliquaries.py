"""Places of rest, votive bells, relics and the grilles before the ascent."""
from math import cos, sin, tau, pi, sqrt
from keep_mesh import Mason
from scarf import scarf
from reliquary_vigil import lamp
from reliquary_tokens import token
from reliquary_chime import stand, altar
from reliquary_metal import BELL_SIDES, Goldsmith


def candle(m,x,y,z,h,r=.043):
    m.lathe(x,z,[(y,r*.8,'ivory'),(y+h,r,'ivory'),(y+h+.012,r*.79,'stone')],8)
    m.lathe(x,z,[(y+h+.009,.006,'black'),(y+h+.045,.007,'black'),
                 (y+h+.067,r*.73,'ember'),(y+h+.15,.004,'amber')],6)


def ring(m,x,y,z,r,metal='gold'):
    m.ring(x,y,[(r*.88,z-.03,metal),(r*.88,z+.02,'iron'),
                (r*.94,z+.052,metal),(r,z+.016,metal),(r,z-.03,'iron')],32)


def bell():
    m=Goldsmith()
    m.lathe(0,0,[(-1.106,.439,'black'),(-1.073,.497,'gold'),(-1.031,.492,'gold'),
        (-.964,.414,'collar'),(-.942,.414,'gold'),(-.903,.387,'gold'),(-.767,.326,'bronze'),
        (-.569,.283,'stave'),(-.384,.267,'bronze'),(-.319,.277,'silver'),(-.273,.274,'gold'),
        (-.197,.232,'collar'),(-.148,.105,'gold'),(-.127,.106,'gold'),(-.018,.066,'silver'),
        (.039,.086,'gold')],BELL_SIDES)
    for k in range(12):
        with m.at(0,0,0,k*tau/12):
            m.pipe((0,-.47,.278),(0,-.79,.335),.013,'gold',6)
            m.pipe((-.039,-.557,.286),(.039,-.557,.286),.013,'silver',6)
            m.lathe(0,.361,[(-.93,.031,'silver'),(-.846,.045,'ember'),(-.812,.019,'gold')],5)
    m.lathe(0,0,[(-1.412,.041,'gold'),(-1.374,.092,'gold'),(-1.288,.114,'steel'),
        (-1.219,.049,'gold'),(-1.08,.042,'silver')],12)
    return m


def heart():
    m=Mason()
    m.lathe(0,0,[(-.313,.003,'gold'),(-.061,.093,'ember'),(.038,.107,'ember'),
                 (.137,.082,'amber'),(.31,.006,'ember')],8)
    for i in range(6):
        with m.at(0,0,0,i*tau/6):
            k=.165+.028*sin(3.43*i)
            m.pipe((0,-.219,k*.6),(0,.117,k),.009,'gold',5)
            m.pipe((0,.117,k),(0,.251,k*.38),.009,'gold',5)
    return m


def grille(width):
    m=Mason()
    half=width*.5
    gap=.305 if width<6 else .45
    n=round(half/gap)
    def top(x):
        return 3.975+sqrt(max(0,4.45**2-(abs(x)+1.95)**2)) if width<6 else 3.8+.65*cos(3*x)
    for i in range(-n,n+1):
        x=i*(half-.057)/n
        h=top(x)
        m.box((x,h*.5-.093,0),(.071,h+.189,.094),'iron')
        m.lathe(x,0,[(h-.315,.059,'lead'),(h-.215,.098,'gold'),(h-.186,.093,'iron'),
                      (h+.087,.012,'lead')],6)
        for y in (.291,2.377):
            m.lathe(x,.016,[(y-.165,.05,'lead'),(y-.026,.078,'gold'),
                    (y+.056,.084,'gold'),(y+.129,.04,'lead')],6)
        if i<n:
            u=(half-.057)/n
            m.span((x,.379,.078),(x+u,.894,.078),.039,.044,'lead')
            m.span((x+u,.366,.083),(x,.871,.083),.039,.044,'lead')
    for y in (.06,.9,2.367,3.24):
        m.box((0,y,.041),(width,.112,.129),'lead')
        m.box((0,y-.027,.104),(width*.998,.017,.024),'gold')
    for i in range(-2,3):
        m.arch(i*.928,2.29,.418,2.36,3.216,[(0,.066,'iron'),(0,.121,'gold'),
          (.043,.136,'lead'),(.07,.077,'iron')],6)
    for r in (.643,.771,.916):
        ring(m,0,1.745,.165,r,'gold' if r!=.771 else 'lead')
    m.disk(0,1.745,.164,.574,'rose',32)
    for i in range(12):
        a=tau*i/12
        m.pipe((.576*cos(a),1.745+.576*sin(a),.185),
               (1.049*cos(a),1.745+1.049*sin(a),.195),.034,'gold',7,tip=.009)
    return m


def furnish(s):
    def model(name,fn,*args):
        path=s.root/"models"/("keep_"+name+".gltf")
        if not path.exists():
            fn(*args).export(name,"Vesper Keep "+name.replace("_"," "))
        return path.stem

    for i,a in enumerate(s.lamps):
        s.emit(model('lamp',lamp),a,glow=(1.74,5.51,7.23))
        s.emit(None,(a[0],a[1]+1.72,a[2]),size=(.035,.035,.035),
               glow=(2,6,9,1),light=(.31,.72,1,11860,6.1))
    markers=s.memories if s.index!=5 else [dict(x=s.exit[0],y=0,z=s.exit[1],kind="bell")]
    for i,o in enumerate(markers):
        a=(o["x"],o["y"],o["z"])
        name=o["kind"]
        if name=="bell":
            s.emit(model('stand',stand),a,glow=(4.9,1.92,.76))
            s.emit(model('votive',bell),(a[0],a[1]+2.328,a[2]),key=6000+i,glow=(4.7,1.67,.54))
            height=.76
        else:
            s.emit(model('altar',altar),a)
            relic=model('elians_scarf',scarf) if o["name"]=="remnant" else model('token_'+name,token,name)
            s.emit(relic,(a[0],a[1]+1.315,a[2]),
                   key=6000+i,glow=(3.91,1.53,.71))
            height=1.53
        s.emit(model('relic_light',heart),(a[0],a[1]+height,a[2]),key=6100+i,
               glow=(7,4.46,2.58),light=(1,.525,.16,6440 if name=="bell" else 1640,4.21))
    for i,d in enumerate(s.doors):
        s.emit(model('grille' if d['width']<6 else 'grille_wide',grille,d["width"]),
               (d["x"],d["y"],d["z"]),key=6200+i,glow=(3.5,1.24,.83))
