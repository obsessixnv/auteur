"""Offline paint and finish maps. Pigment carries no lighting information."""
from concurrent.futures import ProcessPoolExecutor
from math import sin, cos, exp, hypot, atan2, tau
from workshop import HERE, N, mix, mul, RGB, paint
from printing import LETTERS, Press


def maps(name,width,height,material,gain):
    # Height derivatives use continuous neighbours across the wrap.
    colors,finish,levels=[],[],[]
    for y in range(height):
        row=[material((x+.5)/width,(y+.5)/height) for x in range(width)]
        colors.append([c for c,_,_,_ in row])
        levels.append([z for _,z,_,_ in row])
        finish.append([(0,r,m) for _,_,r,m in row])

    def unit(x,y):
        dx=gain*(levels[y][x-1]-levels[y][(x+1)%width])
        dy=gain*(levels[(y+1)%height][x]-levels[y-1][x])
        scale=127/hypot(dx,dy,1)
        return (128+dx*scale,128+dy*scale,128+scale)

    paint.picture(name,width,height,colors)
    paint.picture(name+"-finish",width,height,finish)
    paint.picture(name+"-relief",width,height,([unit(x,y) for x in range(width)] for y in range(height)))
    return name


def bark(u,v):
    # Veins curve around knots. Add short splits that follow the vessels.
    warp=N(u,v,7,5)
    w=v+.013*warp+.012*sin(tau*(u+v))
    heart=0.
    for a,b in [(.33,.31),(.79,.66)]:
        d=hypot((u-a)*2.1,w-b)
        w+=.45*(w-b)*exp(-270*d*d)
        heart+=max(0,1.-d*41.)+.26*sin(230*d)*exp(-200*d*d)
    f=N(u,w,57,99)
    g=N(u,w,6,24)
    ring=sin(tau*(33*w+.17*warp)+.37*g)
    split=min(0,N(u,w,13,91)+.61)
    h=.19*f+.27*g+.14*ring+.13*N(u,v,4,4)+split*.7-heart
    return h,f,split


def spruce(u,v):
    h,f,split=bark(u,v)
    return mul((128,98,74),1.+.69*h), h*.46+split,178-32*h+14*f,0


def varnish(u,v):
    h,f,split=bark(u,v)
    return mul((138,62,28),1.+.44*h), h*.148+split*.18,82-27*h+8*f,0


def enamel(u,v,base):
    h,f,split=bark(u,v)
    rng=N(u,v,104,121)
    chip=max(0., rng+.57*h-.69)*2.3
    return (mix(mul(base,1+.139*h+.032*f),(132,77,42),chip),
            .074*h+.025*f+.04*split-.17*chip,83+49*chip-22*f-20*h,0)


def signs(path):
    limits = {"railway":9,"car":2,"year":4}
    bank={}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, text = line.strip().split(maxsplit=1)
            if key not in limits or key in bank:
                raise ValueError(f"{path}: unexpected or repeated sign {key}")
            if len(text)>limits[key] or any(c not in LETTERS for c in text):
                raise ValueError(f"{path}: {key} needs at most {limits[key]} sign letters")
            bank[key]=text
    if bank.keys()!=limits.keys():
        raise ValueError(f"{path}: missing signs {sorted(limits.keys()-bank.keys())}")
    return bank


def panel(name, source=HERE/"carriage.strings"):
    labels=signs(source)
    w,h=768,216
    ivory=RGB("FFE8AF")
    gold=RGB("FFBB58")
    pen=Press(w,h)
    for y in [13,h-13]:
        pen.stroke((4,y),(w-4,y),4.3,gold)
        pen.stroke((5,y+5),(w-5,y+5),1.6,ivory)
    for side in (-1,1):
        x=384+side*353
        pen.stroke((x,38),(x,h-36),2.1,gold)
        for y in (-1,1):
            pen.path([(x-side*15,108+y*82),(x,108+y*67),(x-side*9,108+y*58),
                      (x-side*26,108+y*58)],3.8,ivory)
            pen.circle(x-side*30,108+y*58,4,4,gold)

    def wings(span):
        for side in (-1,1):
            start=384+side*span
            end=384+side*306
            for y in [84,96,108,120,132]:
                pen.stroke((start,y),(end-side*abs(y-108)*2,y),4.2,gold if y!=108 else ivory)
            pen.path([(end,92),(end+side*18,108),(end,124)],4.5,ivory)

    if name=="lettering":
        pen.text(labels["railway"],384,110,66,ivory,11,space=9.16)
        for x in (67,701):
            pen.path([(x-11,110),(x,94),(x+11,110),(x,126),(x-11,110)],5,gold)
        for y in (48,170):
            pen.stroke((156,y),(610,y),3,gold)
    elif name=="seven":
        wings(107)
        pen.text(labels["car"],384,110,105,ivory,13,space=8.5)
        for x in (294,474):
            pen.stroke((x,45),(x,170),2.7,gold)
    else:
        wings(96)
        # Sunrise breaking through the original company mark.
        pen.circle(384,108,78,4,gold)
        pen.circle(384,108,70,2,ivory)
        for i in range(-4,5):
            angle=i*.34
            def pos(r):
                return 384+sin(angle)*r,111-cos(angle)*r
            pen.stroke(pos(47),pos(63),4,ivory)
        pen.path([(326,131),(351,100),(363,115),(387,72),(407,110),
                  (416,98),(444,131),(326,131)],7,ivory)
        pen.path([(363,115),(350,133)],5,ivory)
        pen.text(labels["year"],384,149,16,gold,2.7)

    def pigment(u,v):
        c,z,r,_=enamel(u,v,RGB("C12F23"))
        i,j=int(u*w),int(v*h)
        ink=pen.inks.get((i,j))
        if ink:
            colour,t=ink
            c=mix(c,mul(colour,.983+.025*N(u,v,19,88)),t)
            z+=.115*t
            r+=35*t
        if abs((u*6)%1-.5)<.004 and not ink:
            c=mul(c,.83)
            z-=.15
            r+=16
        return c,z,r,0
    return maps(name,w,h,pigment,.65)


def metal(base,rough,m):
    def brushed(u,v):
        grain=N(u,v,93,144)
        wipe=N(u,v,4,113)
        tarnish=N(u,v,13,14)
        pits=min(0,grain+.68)
        age=grain*.037+wipe*.025+tarnish*.061+pits*.43
        r=rough+24*wipe-18*tarnish-100*pits
        return mul(base,1+age),age*.22+pits*.8,r,m
    return brushed


def water(u,v):
    ripples=N(u,v,19,83)
    swell=N(u,v,7,9)
    return (35,111,125),.49*swell+.075*ripples,57+22*ripples,16


def pane(u,v):
    warp=N(u,v,3,4)
    ripple=N(u,v,24,7)
    return mul((68,109,122),1+.053*warp),.21*warp+.045*ripple,27+6*ripple-6*warp,114


def wheel(u,v):
    dx,dy=u-.5,v-.5
    radius=hypot(dx,dy)
    # A spoked casting with a bright hub and a machined tread.
    angle=atan2(dy,dx)
    angle_dist=abs(sin(angle*5.5))
    grain=N(u,v,79,79)
    if radius<.081:
        base,d,r,m=(211,144,76),.63,78,207
    elif .096<radius<.325:
        t=min(1.,max(0.,(angle_dist-.05)*4*radius/.3))
        base,d,r,m=mix((124,45,24),(45,39,39),t),.42-.41*t,130+48*t,105
    elif .325<=radius<.369:
        base,d,r,m=(161,53,24),.4,129,84
    else:
        base,d,r,m=(112,113,112),.34,108,206
    for i in range(10):
        a=tau*i/10
        if hypot(dx-.35*cos(a),dy-.35*sin(a))<.010:
            base,d,r,m=(201,157,86),.65,78,220
    return mul(base,1+.08*grain),d+.035*grain,r+12*grain,m


def rock(u,v):
    base,z,r=paint.rock(u,v)
    return mix(base,(94,114,118),.41),z,r,0


def massif(u,v):
    # Four tiles stacked vertically. The terrain selects by snow cover,
    # altitude and mineral colour, independently of incident light.
    tile=int(v*4)
    a=N(u,v,4,16)
    b=N(u,v,31,76)
    c=N(u,v,95,217)
    d=N(u+v*.7,v,113,47)
    seam=min(1, max(0,(b-.44+.38*a)*4.))
    h=.26*a+.24*b+.22*c+.12*d+.16*seam
    if tile==0:
        return mul((94,110,136),1+.58*h),h,190-41*d,0
    if tile==1:
        return mul((240,244,251),1+.095*h),h*.33,167-20*b,0
    if tile==2:
        return mul((139,197,209),1+.38*h),h*.57,142-25*b,0
    return mul((66,94,83),1+.51*h),h,216-21*d,0


def cover(u,v):
    # Pine, larch and frost. Tuft shapes come from the actual mesh.
    hue=int(v*3)
    pigment=[(31,71,65),(210,129,43),(214,233,238)][hue]
    needles=N(u,v,72,187)
    stems=N(u,v,34,14)
    d=.51*needles+.47*stems
    return mul(pigment,1+d*(.06 if hue==2 else .41)),.17*d,198+22*needles,0


def bake(name):
    if name in ("seven","lettering","sunrise"):
        return panel(name)
    return maps(name,*{
        "ivory":(192,96,lambda u,v:enamel(u,v,RGB("FFE5AF")),.55),
        "cherry":(256,96,lambda u,v:enamel(u,v,RGB("C52E23")),.57),
        "varnish":(256,96,varnish,.53),
        "spruce":(256,96,spruce,.94),
        "copper":(184,128,metal((45,92,91),114,117),.74),
        "rail":(128,96,metal((172,172,171),77,222),.65),
        "brass":(128,96,metal((254,194,88),47,186),.57),
        "steel":(192,96,metal((69,76,80),131,116),.78),
        "pane":(128,128,pane,.43),
        "water":(192,144,water,.81),
        "wheel":(192,192,wheel,1.9),
        "granite":(144,144,rock,1.1),
        "massif":(288,384,massif,.77),
        "trees":(96,144,cover,.60),
    }[name])


FINISHES = ["seven","lettering","sunrise","massif","cherry","varnish","spruce",
            "ivory","copper","rail","brass","steel","pane","wheel","granite","trees","water"]


def bake_all():
    with ProcessPoolExecutor(max_workers=4) as pool:
        for name in pool.map(bake,FINISHES):
            print("Baked",name,flush=True)


if __name__=="__main__":
    bake_all()
