"""Paint six lancets of the stolen song and three rose windows.

Each polygon is an individually coloured piece of glass. The seams are
the boundaries between pieces, with raised H-shaped lead cames and a
separate mask for transmitted light. Run once to rebake the three sheets.
"""
from array import array
from math import ceil, cos, hypot, pi, sin, sqrt, tau
from pathlib import Path
from random import Random

from workshop import art
from keep_surface import clouds


WIDTH=224
HEIGHT=4*WIDTH
SIZE=6*WIDTH
SHEET='keep_lancets'
PALETTE={
    'lead':'16131a','iron':'38303c','jet':'211728','ink':'361c34','garnet':'6c1723',
    'ruby':'ae1427','red':'d92928','coral':'e75b36','wine':'63182d','brick':'862924',
    'brass':'8f5121','gold':'d58c2f','amber':'f6aa39','candle':'ffe59c','silk':'fedb88',
    'pearl':'ffe9bd','cream':'ffcc83','ochre':'c17734','earth':'704129','wood':'542535',
    'blue':'244d86','lapis':'252e66','sky':'468ba3','aqua':'5ca5b0','ice':'b9ded5',
    'green':'436847','fir':'224a46','jade':'2e7770','sage':'7a9b70','violet':'673673',
}
# Deep ground, mid-tone, clear highlight, counter-colour, lining.
SCHEMES=(('garnet','ruby','coral','blue','wine'),('lapis','blue','aqua','ruby','fir'),
         ('earth','ochre','amber','jade','brick'))


class Bench:
    """A cartoon drawn at the scale of the final atlas, centred horizontally."""
    def __init__(self,width,height,seed):
        self.w=width
        self.h=height
        self.rng=Random(seed)
        self.rows=[array('H',[0])*width for _ in range(height)]
        self.pieces=[(18,16,24)]

    def cut(self,tone):
        if isinstance(tone,int):
            return tone
        tint=self.rng.uniform(.814,1.141)
        self.pieces.append(tuple(min(255,round(tint*v)) for v in bytes.fromhex(PALETTE[tone])))
        return len(self.pieces)-1

    def shape(self,points,tone):
        index=self.cut(tone)
        low=max(0,ceil(min(p[1] for p in points)-.5))
        top=min(self.h,ceil(max(p[1] for p in points)-.5))
        for j in range(low,top):
            y=j+.5
            intersections=[]
            for i,(x1,y1) in enumerate(points):
                x0,y0=points[i-1]
                if (y1>y)!=(y0>y):
                    intersections.append(x0+(x1-x0)*(y-y0)/(y1-y0))
            xs=sorted(max(0,min(self.w,ceil(x+self.w/2-.5))) for x in intersections)
            for x1,x2 in zip(xs[::2],xs[1::2]):
                self.rows[j][x1:x2]=array('H',[index])*(x2-x1)
        return index

    def circle(self,x,y,r,tone,d=None,n=36):
        d=d or r
        return self.shape([(x+r*sin(tau*i/n),y-d*cos(tau*i/n))for i in range(n)],tone)

    def cutline(self,points,width,tone):
        index=self.cut(tone)
        for (x,y),(u,v) in zip(points,points[1:]):
            scale=width*.5/hypot(u-x,v-y)
            a,b=(v-y)*scale,(x-u)*scale
            self.shape([(x+a,y+b),(u+a,v+b),(u-a,v-b),(x-a,y-b)],index)

    def lozenge(self,x,y,w,d,tone):
        self.shape([(x,y-d),(x+w,y),(x,y+d),(x-w,y)],tone)

    def star(self,x,y,r,colour,tips=8):
        pts=[]
        for i in range(tips*2):
            a=pi*i/tips
            radius=r*(.419 if i%2 else 1)
            pts.append((x+radius*sin(a),y-radius*cos(a)))
        self.shape(pts,colour)

    def turn(self,x,y,r,a):
        return x+r*sin(a),y-r*cos(a)

    def rim(self,x,y,inner,r,n,tones,offset=0):
        for i in range(n):
            angle=tau*i/n+offset
            stop=angle+tau/n
            mid=(angle+stop)/2
            edge=[self.turn(x,y,r,b) for b in (angle,mid,stop)]
            edge+=([self.turn(x,y,inner,b) for b in (stop,mid,angle)] if inner else [(x,y)])
            self.shape(edge,tones[i%len(tones)])


def vine(p,x,lo,hi,sgn,tone):
    for i in range(13):
        y=lo+(hi-lo)*(i+.5)/13
        s=-sgn if i%2 else sgn
        p.shape([(x,y+21),(x+s*3,y+1),(x+s*12,y-11),(x+s*16,y-22),
                 (x+s*6,y-16),(x-s*2,y+2),(x-s*4,y+11)],tone)
        p.circle(x+s*9,y+8,4,'amber',n=8)


def background(p,k):
    shade,ground,glass,other,dark=SCHEMES[k]
    p.shape([(-112,0),(112,0),(112,896),(-112,896)],shade)
    for j in range(26):
        for i in range(-4,5):
            x=i*32+(j%2)*16
            y=j*36+4
            a=(i+3*j)%7
            p.lozenge(x,y,16,36,ground if a not in (0,1,6) else dark)
            if a in (2,4,0):
                p.star(x,y,9,glass,4)
        for i in range(-4,4):
            x=i*32+(1-j%2)*16
            y=j*36+4
            p.circle(x,y,3,'gold',n=6)
    for s in (-1,1):
        for d,w,tone in ((103,13,'brass'),(95,4,'amber'),(86,8,other),(74,4,'gold')):
            p.shape([(s*(d-w),0),(s*(d+w),0),(s*(d+w),896),(s*(d-w),896)],tone)
        vine(p,s*85,144,865,-s,'sage' if k!=1 else 'aqua')
        for j in range(7):
            y=191+j*109
            p.lozenge(s*91,y,12,23,glass)
            p.lozenge(s*91,y,6,14,'silk')
    # Architectural canopy. Its small pinnacles key into the real carved hood.
    for s in (-1,1):
        p.shape([(0,62),(s*61,154),(s*74,197),(s*71,226),(s*51,173),(0,88)],'gold')
        p.shape([(0,88),(s*51,173),(s*71,226),(s*62,224),(s*38,178),(0,111)],dark)
        p.shape([(s*58,142),(s*60,103),(s*78,162),(s*74,227)],'amber')
        for j in range(4):
            p.circle(s*(11+13*j),67+j*20,5,'amber',n=8)
        p.star(s*24,189,12,'candle')
    p.lozenge(0,49,11,39,'candle')
    p.circle(0,128,19,'brass')
    p.circle(0,128,13,other)
    p.star(0,128,12,'cream',6)


def harp(p,x,y,s):
    p.shape([(x,y+42),(x-s*25,y+27),(x-s*18,y-37),(x+s*1,y-45),
             (x+s*27,y-21),(x+s*17,y+18)],'gold')
    p.shape([(x,y+32),(x-s*16,y+25),(x-s*11,y-34),
             (x+s*17,y-18),(x+s*9,y+12)],'jet')
    for j in range(4):
        p.cutline([(x+s*(j*6-7),y-29+j*4),(x+s*(j*4-7),y+24-j*5)],2,'cream')


def halo(p,y,outer,k):
    dark,tone,bright,accent,_=SCHEMES[k]
    p.star(0,y,outer+11,'amber',16)
    p.rim(0,y,outer*.77,outer,24,('gold','amber','brass'))
    p.rim(0,y,outer*.543,outer*.76,16,(bright,tone))
    p.circle(0,y,outer*.551,accent)
    for j in range(12):
        x,z=p.turn(0,y,outer*.887,j*pi/6+pi/24)
        p.circle(x,z,2.921,'pearl',n=8)


def wing(p,x,y,s,w,h,top,middle,low):
    """Tapered vanes of a mechanical bird, each feather set in its own lead."""
    def pos(u,v):
        return x+s*w*u,y+h*v
    p.shape([pos(0,.841),pos(.224,.211),pos(1,0),pos(.693,.783),pos(.289,1)],middle)
    for j in range(5):
        t=j/5
        p.shape([pos(.061+.064*j,.712+.041*j),pos(.428+.043*j,.304+.427*t),
                 pos(1-.062*j,t),pos(.809-.037*j,.341+.651*t),
                 pos(.517,.579+.459*t)],(top,low,middle,top,middle)[j])
    p.shape([pos(.044,.873),pos(.279,.428),pos(.683,.287),pos(.417,.591),
             pos(.294,.783),pos(.173,.961)],low)
    p.circle(*pos(.297,.682),w*.089,'gold',n=9)


def bird(p,y,k,large=True):
    dark,tone,bright,accent,lining=SCHEMES[k]
    r=1.0 if large else .638
    for s in (-1,1):
        wing(p,0,y-57*r,s,83*r,79*r,'pearl' if k==1 else 'amber',bright,accent)
        p.shape([(0,y+3*r),(s*37*r,y+81*r),(s*9*r,y+66*r)],'gold')
        p.shape([(0,y+14*r),(s*26*r,y+71*r),(s*9*r,y+56*r)],bright)
    p.lozenge(0,y+22*r,24*r,43*r,'brass')
    p.lozenge(0,y+19*r,17*r,38*r,'pearl')
    p.circle(0,y+24*r,12*r,'ruby')
    p.circle(0,y+24*r,6*r,'candle')
    p.circle(0,y-11*r,18*r,'gold')
    p.circle(-3*r,y-13*r,13*r,'ice')
    p.shape([(-12*r,y-16*r),(-36*r,y-14*r),(-12*r,y-8*r)],'amber')
    p.circle(-7*r,y-15*r,3.8*r,'jet',n=9)
    for j in range(3):
        p.cutline([(-41*r,y-(14+5*j)*r),(-60*r,y-(18+11*j)*r)],2,'silk')


def bell(p,y,k):
    dark,tone,bright,accent,_=SCHEMES[k]
    p.cutline([(0,y-74),(0,y+56)],5,'gold')
    p.circle(0,y+46,9,'amber',n=10)
    for s in (-1,1):
        p.shape([(0,y-38),(s*16,y-34),(s*23,y-17),(s*29,y+15),
                 (s*42,y+32),(0,y+33)],'gold' if s<0 else 'ochre')
        p.shape([(s*5,y-23),(s*13,y-16),(s*23,y+17),(s*11,y+17)],'amber')
        p.shape([(s*8,y-42),(s*23,y-61),(s*45,y-66),(s*18,y-43)],bright)
        p.star(s*42,y-27,9,'pearl',4)
    for z in (-34,21,32):
        w=18 if z<0 else 35 if z==21 else 46
        p.cutline([(-w,y+z),(w,y+z)],5,'silk')
    p.circle(0,y-47,6,accent,n=12)


def meridian(p,y,k):
    shade,tone,bright,other,_=SCHEMES[k]
    p.rim(0,y,62,69,24,('brass','amber'))
    p.rim(0,y,55,61,24,('jet',other))
    p.rim(0,y,0,54,24,(tone,shade))
    for j in range(12):
        a=tau*j/12
        p.shape([p.turn(0,y,12,a),p.turn(0,y,37,a+.128),
                 p.turn(0,y,52,a),p.turn(0,y,37,a-.128)],'gold')
    p.circle(0,y,23,'silk')
    p.circle(6,y-4,17,'jet')
    for a in (1.226,4.616):
        p.cutline([(0,y),p.turn(0,y,48,a)],4,'candle')
    p.circle(0,y,5,'amber')


def portrait(p,kind,y):
    """The Cantor, a veiled singer and an organist. Their masks face the bird."""
    k=kind//2
    dark,tone,bright,other,lining=SCHEMES[k]
    s=1 if kind==0 else -1
    halo(p,y,57,k)
    def form(points,shade):
        p.shape([(s*x,y+z) for x,z in points],shade)
    def line(points,w,shade):
        p.cutline([(s*x,y+z) for x,z in points],w,shade)
    # Gathered stole, a band of gilt embroidery and the two sleeves.
    for side in (-1,1):
        form([(side*9,19),(side*49,43),(side*78,101),(side*73,171),
              (side*54,223),(0,213),(0,64)],other if side>0 else lining)
        form([(side*6,39),(side*38,48),(side*61,132),(side*48,215),(0,204),(0,66)],tone)
        for j in range(3):
            form([(side*(18+10*j),79+6*j),(side*(29+9*j),136),
                  (side*(17+17*j),218),(side*(12+13*j),161)],dark if j!=1 else bright)
        form([(side*14,22),(side*38,46),(side*29,88),(0,131),
              (side*19,67)],'gold')
        for i in range(3):
            p.circle(s*side*(28-3*i),y+49+i*17,4,'candle',n=7)
    form([(-24,-12),(-33,-21),(-16,-42),(11,-41),(34,-17),
          (41,22),(58,48),(72,108),(43,91),(26,48),(4,18)],lining)
    form([(-23,-19),(-14,-32),(8,-31),(27,-16),(23,3),(13,20),
          (8,41),(-10,36),(-10,29),(-21,24),(-22,13),(-29,9),(-23,1)],'cream')
    form([(0,-28),(19,-16),(22,-1),(15,13),(6,20),(-4,19),(-5,12),(3,6)],'ochre')
    form([(-20,-14),(-6,-19),(1,-7),(-12,-8),(-22,2)],'pearl')
    form([(-22,-7),(-9,-12),(-2,-7),(-10,-8),(-18,-4)],'wood')
    line([(-20,0),(-13,2),(-7,1)],1.9,'jet')
    line([(-22,15),(-14,14),(-9,17)],2.2,'ruby')
    form([(-24,-19),(-11,-37),(18,-34),(31,-18),(33,14),(51,33),(71,78),
          (50,55),(36,36),(24,17),(14,-11),(-11,-23)],'ice' if k==1 else dark)
    line([(-24,-23),(-10,-27),(14,-14),(26,13),(42,39),(57,55)],5,'gold')
    if k==0:
        form([(-28,-26),(-42,-53),(-18,-41),(-14,-67),(0,-44),
              (15,-62),(18,-36),(35,-49),(25,-18),(0,-27)],'gold')
        line([(-2,-12),(-9,4),(-4,10),(-13,17),(-9,28)],2.7,'jet')
        for j in range(8):
            x=-22+j*6
            p.circle(s*x,y-28+.014*x*x,2.857,'red' if j%2 else 'ice',n=8)
    elif k==1:
        p.circle(s*-15,y+9,3,'ice')
        p.circle(s*-14,y+16,2,'aqua')
        line([(5,-29),(24,-11),(37,25),(53,38)],4,'sky')
    else:
        for i in range(5):
            line([(9+i*3,-28),(25+i*3,-1),(26+i*4,17)],2.1,'ochre')
        harp(p,0,y+114,-1)
    if k!=2:
        for side in (-1,1):
            wing(p,side*3,y+67,side,39,41,'pearl','gold',other)
        p.lozenge(0,y+109,15,37,'gold')
        p.circle(0,y+106,9,'candle')
    for side in (-1,1):
        form([(side*47,67),(side*62,108),(side*42,156),
             (side*12,154),(side*15,136),(side*37,118)],bright)
        form([(side*41,143),(side*33,127),(side*16,116),
              (side*10,100),(side*5,118),(side*13,133),(side*26,148)],'pearl')
        line([(side*23,133),(side*16,125),(side*12,114)],2,'ochre')


def pane(i):
    p=Bench(WIDTH,HEIGHT,36517+i*17)
    k=i//2
    shade,tone,bright,other,lining=SCHEMES[k]
    background(p,k)
    # The upper medallion and the larger image are separated by a saddle bar.
    p.circle(0,291,81,'brass')
    p.circle(0,291,73,other)
    p.rim(0,291,58,68,16,(shade,tone))
    if i in (0,3):
        bell(p,289,k)
    elif i in (2,5):
        bird(p,284,k,False)
    else:
        meridian(p,291,k)
    if i%2==0:
        portrait(p,i,479)
    else:
        halo(p,511,61,k)
        if i==3:
            bird(p,534,k)
        elif i==1:
            bell(p,513,k)
            for s in (-1,1):
                wing(p,s*23,461,s,53,59,'amber','ruby',other)
        else:
            meridian(p,526,k)
        for s in (-1,1):
            p.shape([(0,631),(s*26,598),(s*67,577),(s*46,618),(s*17,637)],'sage')
            p.cutline([(0,697),(s*9,633),(s*34,607),(s*49,604)],5,'gold')
            for j in range(3):
                x=s*(25+j*15)
                dy=16*j
                p.shape([(x,696),(x-7,689),(x-6,614+dy),(x,604+dy),
                         (x+7,614+dy),(x+8,688)],'ice' if j%2 else 'gold')
                p.cutline([(x-7,628+dy),(x+7,628+dy)],5,other)
            p.star(s*56,553,11,'candle',6)
        p.lozenge(0,650,13,34,'amber')
        p.lozenge(0,650,8,16,'candle')
    for s in (-1,1):
        p.shape([(s*74,404),(s*69,426),(s*32,448),(0,432),
                 (s*35,426)],'gold')
        p.circle(s*54,415,8,bright)
        p.star(s*37,393,12,'silk',4)
        p.cutline([(s*76,598),(s*73,667),(s*59,689),(0,718)],7,'gold')
        p.shape([(s*70,698),(s*45,713),(s*70,735)],'sage')
        p.shape([(s*61,724),(s*25,721),(s*41,739)],'amber')
    for y in (392,702,859):
        p.cutline([(-111,y),(111,y)],8,lining)
        p.cutline([(-111,y+7),(111,y+7)],5,'gold')
    # A low predella, in reach of the viewer, repeats the other panel's emblem.
    if i in (1,2,4):
        bird(p,785,k,False)
    elif i in (0,3):
        meridian(p,787,k)
    else:
        bell(p,802,k)
    for s in (-1,1):
        p.star(s*59,769,10,'pearl',6)
        p.star(s*68,823,8,'amber',5)
        for j in range(5):
            p.lozenge(s*(11+22*j),878,10,9,bright if j%2 else other)
    return p


def rose(k):
    p=Bench(2*WIDTH,2*WIDTH,46110+37*k)
    dark,tone,bright,accent,lining=SCHEMES[k]
    cy=WIDTH
    p.circle(0,cy,224,dark,n=72)
    p.rim(0,cy,195,216,36,('brass','amber',lining))
    count=12 if k==2 else 8
    for i in range(count):
        a=tau*i/count
        def pos(r,b=0):return p.turn(0,cy,r,a+b*tau/count)
        p.shape([pos(41),pos(116,-.4),pos(182,-.291),pos(204),
                 pos(182,.291),pos(116,.4)],accent)
        p.shape([pos(71),pos(127,-.331),pos(169,-.219),pos(193),
                 pos(169,.219),pos(127,.331)],bright)
        p.shape([pos(87),pos(128,-.211),pos(163),pos(128,.211)],tone)
        p.circle(*pos(136),17,'gold')
        p.circle(*pos(136),11,'pearl')
        p.circle(*pos(184,.5),16,'gold')
        p.circle(*pos(184,.5),11,accent)
        p.star(*pos(196),11,'candle',4)
    p.rim(0,cy,71,91,count*2,('gold','amber'))
    p.circle(0,cy,71,lining)
    p.star(0,cy,65,'pearl',16)
    p.circle(0,cy,39,'jet')
    p.circle(0,cy,33,'amber')
    p.circle(7,cy-5,28,'ruby' if k!=1 else 'lapis')
    p.star(8,cy-6,22,'candle',6)
    return p


def assemble():
    tiles=[pane(i) for i in range(6)]+[rose(i) for i in range(3)]
    def code(x,y):
        if y<HEIGHT:
            return x//WIDTH,x%WIDTH,y
        return 6+x//(2*WIDTH),x%(2*WIDTH),y-HEIGHT
    def clip(x):return min(255,max(0,int(x+.5)))
    rng=Random(73317)
    base,normal,finish=(bytearray() for _ in range(3))
    h=array('f')
    layers=(clouds(rng,SIZE,k) for k in (21,72,177,427))
    for i,(a,b,c,d) in enumerate(zip(*layers)):
        x,y=i%SIZE,i//SIZE
        index,u,v=code(x,y)
        tile=tiles[index]
        # An uneven lead edge is about a centimetre across on the real light.
        u=max(1,min(tile.w-2,int(u+.5+.663*b+.331*c+.107*d)))
        v=max(1,min(tile.h-2,int(v+.5+.571*a+.422*c+.184*d)))
        rows=tile.rows
        piece=rows[v][u]
        lead=piece!=rows[v][u-1] or piece!=rows[v-1][u]
        rim=piece!=rows[v][u+1] or piece!=rows[v+1][u]
        if lead or rim:
            shade=17+4*b+4*d+(6 if lead else 0)
            base.extend((clip(shade+1),clip(shade),clip(shade+3)))
            finish.extend((0,clip(124+23*c),141))
            h.append(.462 if lead else .341)
        else:
            pock=rng.random()
            light=.916+.129*a+.211*b+.131*c+.097*d+.081*pock
            if pock>.996:
                light*=.464
            colour=tile.pieces[piece]
            base.extend(clip(v*light) for v in colour)
            finish.extend((clip(169*light),clip(91+41*b+22*c+12*d),8))
            h.append(.096*a+.082*b+.092*c+.052*d+.027*pock)
    for i in range(len(h)):
        x=i%SIZE
        u=h[i-1 if x else i]-h[i+1 if x+1<SIZE else i]
        v=h[i+SIZE if i+SIZE<len(h) else i]-h[i-SIZE if i>=SIZE else i]
        length=127/sqrt(1+u*u+v*v)
        normal.extend((clip(128+u*length),clip(128+v*length),clip(128+length)))
    return base,normal,finish


def bake(directory):
    art.MODELS=directory
    for ext,raw in zip(('','_normal','_finish'),assemble()):
        art.png(SHEET+ext,SIZE,SIZE,(raw[i:i+SIZE*3] for i in range(0,len(raw),SIZE*3)))


if __name__=='__main__':
    bake(Path(__file__).parent)
