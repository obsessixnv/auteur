"""A broken clock on the pavement, the gilded path and the keeper's warnings."""
from atelier import *
from PIL import ImageFilter
WARM=(244,176,77)
BONE=(255,214,129)
OCHRE=(151,82,35)
DARK=(44,29,25)
RED=(221,43,33)

def polar(p,r,a):return (p[0]+sin(a)*r,p[1]-cos(a)*r)
def rel(p,x,y,a=0):return (p[0]+cos(a)*x-sin(a)*y,p[1]+sin(a)*x+cos(a)*y)
def diamond(d,p,R,W,c,a=0):
    d.polygon([rel(p,x,y,a) for x,y in [(0,R),(W,0),(0,-R),(-W,0)]],fill=c)
def disk(d,p,r,c,w=1):
    d.ellipse((p[0]-r,p[1]-r,p[0]+r,p[1]+r),outline=c,width=w)
def clock(face):
    d=ImageDraw.Draw(face)
    p=(768,768)
    for i,r in enumerate([736,726,708,696,645,631,604,480,451,438,374,207,191,169,96,74]):
        disk(d,p,r+2,DARK,[12,6,9,10,8,7,9,16,6,8][i%10])
        disk(d,p,r,WARM,[4,2,6,4,2,3,7,9][i%8])
    for n,r1,r2 in [(120,650,690),(60,454,475),(16,103,618),(24,374,435)]:
        for i in range(n):
            a=ring(i,n)
            if n==120:
                if i%5==0:
                    diamond(d,polar(p,(r1+r2)*.5,a),24,8,BONE,a)
                    for j in (-1,1):
                        d.line([polar(p,r,a+j*.021) for r in (r1,r2)],fill=OCHRE,width=2)
                else:
                    d.line([polar(p,r,a) for r in (r1+10+(i%2)*7,r2)],fill=WARM,width=3)
            if n==60:
                diamond(d,polar(p,(r1+r2)*.5,a),10,16,WARM,a)
            if n==16:
                diamond(d,polar(p,(r1+r2)*.5,a),(r2-r1)*.5,31,DARK,a)
                diamond(d,polar(p,(r1+r2)*.5,a),(r2-r1)*.5-7,24,OCHRE,a)
                diamond(d,polar(p,(r1+r2)*.5,a),(r2-r1)*.5-16,18,WARM,a)
                diamond(d,polar(p,(r1+r2)*.5,a),189,14,DARK,a)
                diamond(d,polar(p,(r1+r2)*.5,a),164,4,BONE,a)
                disk(d,polar(p,282,a+PI/16),51,WARM,5)
                for j in range(5):disk(d,polar(polar(p,282,a+PI/16),27,ring(j,5)+a),19,OCHRE,4)
                for j in (-1,1):
                    q=polar(p,536,a)
                    d.line([rel(q,x*j,y,a) for x,y in [(79,37),(50,26),(49,-19),(21,-49),(18,-57),(51,-27),(68,-41),(82,-43),(59,-15),(59,12),(69,26),(79,37)]],fill=WARM,width=4)
                disk(d,polar(p,224,a),20,BONE,4)
                disk(d,polar(p,616,a),13,BONE,4)
            if n==24:
                diamond(d,polar(p,408,a),20,6,WARM,a)
                d.line([polar(p,r,a+.052) for r in (r1,r2)],fill=OCHRE,width=2)
    for j in range(12):
        a=ring(j,12);q=polar(p,720,a)
        disk(d,q,17,BONE,4);diamond(d,q,11,5,WARM,a)
    for j in range(8):
        a=ring(j,8)
        diamond(d,p,158 if j%2==0 else 109,20,WARM,a)
        diamond(d,p,104 if j%2==0 else 63,12,DARK,a)
    disk(d,p,23,BONE,8)

def road(face):
    d=ImageDraw.Draw(face)
    for i in (-1,1):
        for x,w,c in [(197,19,DARK),(190,4,WARM),(202,7,WARM),(172,2,BONE),(35,3,OCHRE),(26,4,WARM)]:
            d.line([(256+i*x,0),(256+i*x,1024)],fill=c,width=w)
        for j in range(16):
            p=(256+i*194,32+64*j)
            diamond(d,p,28,12,WARM)
            diamond(d,p,22,6,DARK)
            diamond(d,(256+i*161,p[1]),18,4,OCHRE)
    p=(256,512)
    for r in (150,146,117,64,43):disk(d,p,r,WARM,5)
    for i in range(12):
        a=ring(i,12)
        diamond(d,polar(p,99,a),49,16,OCHRE,a)
        diamond(d,polar(p,99,a),39,8,WARM,a)
    for j in range(4):diamond(d,p,53,13,BONE,ring(j,4))
    for j in range(2):
        for i in range(4):
            q=(256,60+84*i+j*651)
            d.line([rel(q,x,y) for x,y in [(-18,10),(0,-10),(18,10)]],fill=BONE,width=5)
def arc_warning(face):
    # A shallow rectangular crop extends to the attacker's forward half circle.
    d=ImageDraw.Draw(face)
    p=(512,494)
    for r,w,c in [(472,6,(255,56,28,245)),(461,13,(255,102,39,174)),(440,3,(255,169,93,227)),(149,4,(255,48,20,160))]:
        d.arc((p[0]-r,p[1]-r,p[0]+r,p[1]+r),181,359,fill=c,width=w)
    for j in range(41):
        a=PI*(j/40-.5)
        diamond(d,polar(p,427,a),14,6,(255,104,52,224),a)
        if j%5==0:
            d.line([polar(p,r,a) for r in [158,401]],fill=(255,68,31,104),width=3)
            diamond(d,polar(p,178,a),22,8,(255,66,34,205),a)
    q=np.asarray(face).copy()
    y,x=np.mgrid[:512,:1024]
    r=np.hypot(x-512,y-495)
    fill=(r>139)&(r<463)&(q[:,:,3]==0)
    q[fill,:3]=[238,40,9]
    q[fill,3]=np.clip((r[fill]/443)**2*89,0,97)
    face.paste(Image.fromarray(q))
def ripples(face):
    d=ImageDraw.Draw(face)
    for r in [187,210,239,247]:
        disk(d,(256,256),r,(255,142,54,151),5)
    for k in range(28):
        a=ring(k,28)
        diamond(d,polar((256,256),221,a),12,4,(255,213,122,168),a)
def broken(n,img):
    m=np.asarray(img).copy()
    t=fbm(n,[(4,.33),(8,.37),(16,.24),(32,.25),(64,.16),(128,.17),(256,.12)],99)
    t=t[:m.shape[0],:m.shape[1]]
    m[:,:,3]=np.uint8(m[:,:,3]*np.clip(t*.51+.79,.01,1))
    return Image.fromarray(m)

def create():
    sheet=Image.new('RGBA',(2048,2048))
    floor=Image.new('RGBA',(1536,1536)); clock(floor)
    sheet.paste(broken(1536,floor),(0,0))
    line=Image.new('RGBA',(512,1024)); road(line)
    sheet.paste(broken(1024,line),(1536,0))
    attack=Image.new('RGBA',(1024,512));arc_warning(attack)
    sheet.paste(attack,(0,1536))
    flash=Image.new('RGBA',(512,512));ripples(flash)
    sheet.paste(flash,(1024,1536))
    # Dust and dark chips under the broken pillars.
    dirt=Image.new('RGBA',(512,512));d=ImageDraw.Draw(dirt)
    g=random.Random(231)
    for i in range(891):
        a=g.random()*TAU
        r=g.uniform(55,240)
        p=polar((256,256),r,a)
        k=g.uniform(.76,3.8)*((241-r)*.017+.26)
        diamond(d,p,k*1.6,k,g.choice([(67,38,31,217),(29,23,21,199),(91,61,24,142)]),g.random()*PI)
    dirt=dirt.filter(ImageFilter.GaussianBlur(radius=.72))
    sheet.paste(dirt,(1536,1536))
    drawer=Image.new('RGBA',(512,512))
    y,x=np.mgrid[:512,:512];r=np.hypot(x-256,y-256)/256
    shadow=np.zeros((512,512,4),dtype=np.uint8)
    shadow[:,:,:3]=[18,12,17]
    shadow[:,:,3]=np.uint8(np.clip((1-r)*1.6,0,.93)**1.7*213)
    sheet.paste(Image.fromarray(shadow),(1536,1024))
    sheet.save('art/chapter.png',compress_level=4)

def place(s):
    s.options('world',decals='art/chapter.png')
    s.prop((0,-.045,0),decal='15.81 15.81 .23 1.15 .42 0 0 1536 1536')
    for j in range(7):
        s.prop((0,-.05,12.875+j*5.546),decal='2.773 5.546 .21 1.17 .48 1536 0 512 1024')
    for x,z in [(-4.6,3.8),(4.6,3.8),(-4.6,-3.8),(4.6,-3.8)]:
        s.prop((x,-.04,z),decal='4.4 4.4 .21 1 .81 1536 1536 512 512')
    s.val('warning')
    s.val('ripples')
    s.body(361,(0,-50,0),decal='8.24 4.12 .25 4.12 .92 0 1536 1024 512',fade='warning')
    s.body(362,(0,-50,0),decal='3.77 3.77 .24 4.9 1 1024 1536 512 512',fade='ripples')
    for index,w,h in [(363,1.52,1.038),(364,2.77,1.95)]:
        s.body(index,(0,-50,0),decal=f'{w} {h} .26 1 .84 1536 1024 512 512')
