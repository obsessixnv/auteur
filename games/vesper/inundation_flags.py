"""Rain-black ledger stones of the dock and the high end of each slipway."""
from math import cos, sin, tau
from random import Random

from inundation_mosaic import STONE, Tessera


def tile(m,rng,ax,bx,az,bz,h,material):
    """Four hand-clipped arrises splay into deep salt-eaten joints."""
    ridge=h-rng.uniform(.0001,.004)
    inset=rng.uniform(.009,.027)
    t=rng.uniform(.021,.071)
    p=[(ax+t,az),(ax,az+t),(ax,bz-t),(ax+t,bz),
       (bx-t,bz),(bx,bz-t),(bx,az+t),(bx-t,az)]
    scale=1 if rng.random()<.54 else -1
    def uv(x,z):
        return (.5+scale*((x-ax)/(bx-ax)-.5),.5+scale*((z-az)/(bz-az)-.5))
    high=[]
    low=[]
    for x,z in p:
        a=inset if x<=ax+t else -inset
        b=inset if z<=az+t else -inset
        high.append((x+a,ridge,z+b))
        low.append((x,h-.019,z))
    m.face(high,material,uvs=[uv(x,z) for x,y,z in high])
    for i in range(len(high)):
        row=[low[i-1],low[i],high[i],high[i-1]]
        m.face(row,material,uvs=[uv(x,z) for x,y,z in row])


def landing(w,h,d):
    """The physical plane runs across the crests of the stones."""
    rng=Random(round(147*w+121*d))
    m=Tessera()
    top=h*.5
    support=[(x*w*.5,top-.018,z*d*.5) for x,z in ((-1,-1),(-1,1),(1,1),(1,-1))]
    bed=[(x,-top,z) for x,y,z in support]
    m.face(support,13)
    for i in range(4):
        m.face([support[i],support[i-1],bed[i-1],bed[i]],7)
    m.face(bed[::-1],6)
    count=round(w/1.26)
    rows=round(d/1.04)
    for j in range(rows):
        if j%2:
            breaks=[-w*.5]+[w*((i+.5)/count-.5) for i in range(count)]+[w*.5]
        else:
            breaks=[w*(i/count-.5) for i in range(count+1)]
        for a,b in zip(breaks,breaks[1:]):
            mat=rng.choice(STONE)
            if min(a+w*.5,w*.5-b)<.27:
                mat=13 if rng.random()<.54 else 7
            tile(m,rng,a+.004,b-.004,d*(j/rows-.5)+.004,d*((j+1)/rows-.5)-.004,top,mat)
    return m


def pave(s):
    """Both ramps meet the adjacent floors without amendments to the plan."""
    sizes={row.split('.')[0]:tuple(map(float,row.split()[2:]))
           for row in s.lines if '.shape box ' in row}
    models=[i for i,row in enumerate(s.lines) if '.model models/pave_' in row]
    for i,(*_,a,b) in zip(models,s.ground,strict=True):
        if max(a,b)<=-1.935:
            continue
        key=s.lines[i].split('.')[0]
        name='flood_ledger'+key
        landing(*sizes[key]).export(name,'Vesper Keep carved water stairs')
        s.lines[i]=f'{key}.model models/keep_{name}.gltf'


def awash(m,rng,ax,bx,az,bz,h,material):
    """Sunken slabs are heaved slightly at one end. Their edges run below water."""
    d=rng.uniform(.043,.136)
    path=[(0,d),(0,1),(1,1),(1,0),(d,0)]
    lo,hi=[],[]
    slope=rng.uniform(-.041,.041)
    for i,(u,v) in enumerate(path):
        dx,dz=(bx-ax)*(u-.5),(bz-az)*(v-.5)
        cx,cz=(ax+bx)*.5,(az+bz)*.5
        lo.append((cx+dx,.023,cz+dz))
        # Keep the wedged corners below the scarlet warning on the flood.
        hi.append((cx+.927*dx,min(.106,h+dz*slope),cz+.927*dz))
    m.face(hi,material,uvs=path)
    for i in range(len(path)):
        m.face([lo[i-1],lo[i],hi[i],hi[i-1]],13)


def drift(m,rng,x,h,z,wet):
    """Scattered willow leaves collect in small eddies under the lee edge."""
    theta=rng.random()*tau
    for i in range(rng.randint(6,16)):
        theta+=rng.uniform(.027,.63)
        r=rng.uniform(.073,.547)
        u=x+r*cos(theta)
        v=z+r*sin(theta)
        a=theta+rng.uniform(-.683,.79)
        length=rng.uniform(.039,.118)
        width=length*rng.uniform(.211,.547)
        y=h+rng.uniform(-.007,.014) if wet else h+.006
        tip=min(.106,y+rng.uniform(.003,.018))
        ink=rng.choice((12,13,13,7,9,13))
        r1=(u+length*cos(a),tip,v+length*sin(a))
        r2=(u-width*sin(a),y,v+width*cos(a))
        r3=(u-length*cos(a),y-.004,v-length*sin(a))
        r4=(u+width*sin(a),y,v-width*cos(a))
        m.face([r1,r4,r3],ink)
        m.face([r3,r2,r1],ink)
