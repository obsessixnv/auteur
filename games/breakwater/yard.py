"""North Sea dock. Only the distant fjord is a still image."""
from math import sin,cos,tau
from pathlib import Path
from random import Random
import shutil

from look.stylised import build as art
from foundry import (Fabricator, plate_maps, IRON, PAINT, STRIPES, WALL, PIPE, ZINC, TAR,
                     LAMP, RUST, RED, DUCT, beacon, uv)


def ground():
    rng=Random(817)
    size=512
    maps=[[],[],[]]
    for y in range(size):
        colour,normal,finish=bytearray(),bytearray(),bytearray()
        for x in range(size):
            f=tau/size
            h=sin(f*(3*x+y))*.32+cos(f*(x-3*y))*.28+sin(f*(x+2*y))*.4
            salt=rng.gauss(0,1)
            wet=h+.13*sin(f*(13*y-11*x))+.095*salt>-.11
            seam=x%256<3 or y%256<3
            stripe=abs(y-42)<3 and rng.random()<.94
            value=int(max(16,min(180,(57 if wet else 98)+salt*13)))
            colour.extend((221,161,58) if stripe else (23,22,22) if seam else (value,value+2,value+4))
            k=3 if wet else 16
            normal.extend((128+rng.randint(-k,k),128+rng.randint(-k,k),254))
            finish.extend((0,49+rng.randint(-12,10) if wet else 174,102 if wet else 31))
        for buf,row in zip(maps,(colour,normal,finish)):
            buf.append(row)
    for name,rows in zip(['wet','rough','pools'],maps):
        art.png(name,size,size,rows)
    m=art.Mesh('wet')
    m.face([(-17.5,.3,8),(17.5,.3,8),(17.5,.3,-8),(-17.5,.3,-8)],uv=[(0,2),(4,2),(4,0),(0,0)])
    m.export('deck','Slabs of wet concrete',normal_map='rough',finish_map='pools')


def mechanical():
    for i,paint in enumerate((WALL,ZINC,IRON,PAINT)):
        m=Fabricator(art)
        # Chamfered precast ballast with steel retaining hoops.
        shape=[(-.6,-.53),(.6,-.53),(.676,-.46),(.676,.46),(.6,.53),(-.6,.53),(-.676,.46),(-.676,-.46)]
        p=(0,-.52,0)
        for h,f,t in [(-.47,.94,TAR),(-.405,1,IRON),(.393,.995,paint),(.45,1,TAR),(.52,.989,paint)]:
            q=(0,h,0)
            m.span(p,q,[(x*f,z*f) for x,z in shape],t,1.055 if h==-.47 else .963 if h==.52 else 1)
            p=q
        m.export('block'+str(i),'Precast service module with a rolled steel rim')
    m=Fabricator(art)
    # Lathed cast iron sphere. Each band has its own wear pattern.
    def ring(j,i): return (1.04*cos(j*tau/56)*sin(i*tau/48),1.04*sin(j*tau/56),1.04*cos(j*tau/56)*cos(i*tau/48))
    for j in range(-14,14):
        for i in range(48):
            pts=[ring(j,i),ring(j,i+1),ring(j+1,i+1),ring(j+1,i)]
            u=(i%8)/8
            v=(j%7)/7
            t=STRIPES if -2<=j<2 else PAINT if abs(j+.5)<3 else IRON if abs(j+.5)>10 else TAR
            tex=[uv(t,u,1-v),uv(t,u+1/8,1-v),uv(t,u+1/8,1-v-1/7),uv(t,u,1-v-1/7)]
            if j in (-14,13):
                k=1 if j<0 else 3
                pts.pop(k)
                tex.pop(k)
            m.mesh.face(pts,uv=tex,normals=[art.unit(p) for p in pts])
    m.export('iron','Cast iron drop weight with a hazard band')
    m=Fabricator(art)
    for i in range(6):
        a,b=i*tau/6,(i+1)*tau/6
        m.pipe((0,-1.125,0),(.062*cos(a),0,.062*sin(a)),.034,IRON if i%2 else ZINC,8)
        m.pipe((.062*cos(a),0,.062*sin(a)),(0,1.125,0),.034,ZINC if i%2 else IRON,8)
    for end in (-1,1):
        m.pipe((0,1.125*end,0),(0,.93*end,0),.121,PAINT,16,.68)
    m.export('cable','Six strand hoist section with swaged sockets')
    m=Fabricator(art)
    base=(0,0,0)
    m.bar(base,(0,1.13,0),2.16,PAINT,1.21)
    m.bar(base,(0,-.21,0),2.25,STRIPES,1.29)
    for side in (-1,1):
        p=(side*.85,0,0)
        m.bar(base,p,.3,TAR)
        m.bar(p,(p[0],1.53,0),.4,IRON,1.36)
        m.pipe(p,(p[0],-.38,0),.16,LAMP,12)
        for y in (.22,.55,.88):
            m.pipe(p,(p[0],y,.71),.079,TAR,8)
    m.export('trolley','Rail carriage with twin work lights')
    m=Fabricator(art)
    m.bar((0,-1.8,0),(0,-1.53,0),1.13,STRIPES,1.65)
    m.bar((0,-1.53,0),(0,.64,0),1.09,DUCT,1.56)
    m.bar((0,.64,0),(0,.78,0),1.13,RED,1.6)
    for x in [-.36,0,.36]:
        p=(x,.88,0)
        m.bar((0,.78,0),p,.108,TAR)
        for i in range(9):
            q=(x,.98+i*.1,0)
            m.pipe(p,q,.145 if i%2 else .081,ZINC if i<8 else RED,12,.81)
            p=q
    m.export('relay','Live relay with porcelain insulators')


def gantry():
    m=Fabricator(art)
    for side in [-1,1]:
        a=(0,0,0)
        for i in range(1,9):
            b=(side*i*1.52,0,0)
            m.bar(a,b,.32,IRON,.88)
            top=(b[0],1.23,0)
            m.bar(b,top,.16,PAINT)
            m.bar((a[0],1.23,0),top,.23,PAINT,.55)
            m.bar(a,top,.18,RUST)
            m.bar(b,(b[0],-.09,.485),.09,LAMP)
            a=b
        p=(a[0],-12.1,0)
        m.bar(a,p,.61,PAINT,.87)
        m.bar((a[0],-5.9,0),p,.97,IRON)
        m.bar(a,(a[0],-5.9,0),.24,WALL)
        m.bar((side*9.12,0,0),(a[0],-5.9,0),.32,PAINT)
        for i in range(1,5):
            q=(p[0],p[1]+i*.47,0)
            m.bar(p,q,.99,STRIPES if i==4 else IRON,1.01)
            p=q
    m.export('bridge','Lattice travelling gantry')
    m=Fabricator(art)
    p=(0,0,0)
    for x in range(1,9):
        q=(x,0,0)
        m.bar(p,q,.26,IRON,.31)
        m.pipe(p,(p[0],1.12,0),.045,PAINT)
        for h in (.58,1.12):
            m.pipe((p[0],1.12,0),(p[0],h-.04,0),.029+h*.005,IRON)
            m.pipe((p[0],h-.04,0),(q[0],h-.04,0),.045,PAINT)
        p=q
    beacon(m,p)
    m.export('rail','Quayside handrail with a navigation marker')


def make(path,lines,body,c):
    art.MODELS=path/'models'
    art.MODELS.mkdir()
    art.SEED=817
    plate_maps(art)
    art.palette()
    ground()
    from terrain import tide
    tide(art)
    lights()
    mechanical()
    gantry()
    shutil.copy(Path(__file__).with_name('fjord.png'),art.MODELS)
    m=art.Mesh('fjord')
    m.face([(-48,-20,0),(48,-20,0),(48,20,0),(-48,20,0)],uv=[(0,1),(1,1),(1,0),(0,0)])
    m.export('fjordview','Mountain range beyond the harbour')
    lines.extend(['world.reflections on','world.particles soft','world.skylight .46',
                  'world.fog .33 .44 .55 .009','world.sun .96 .27 -.32 1 .69 .38 4150',
                  'world.ambient .65 .79 1 540','2.light 1 .65 .29 42000 13',
                  '2.emission 6 3 1 mask','4.light 1 .04 .01 30000 6','4.emission 5 1 .7 mask'])
    def prop(i,x,y,z,model):
        body(i,'ball .01',x,y,z,model)
        lines.append(f'{i}.collision off')
    prop(6,0,13.2,-42,'fjordview')
    lines.append('6.unlit on')
    prop(8,0,12.1,0,'bridge')
    lines.append('8.emission 4 2 .7 mask')
    for i in range(4):
        prop(10+i,-16+i*8,.09,-7.72,'rail')
        lines.append(f'{10+i}.emission 6 2 1 mask')
    for i in range(3):
        prop(14+i,40*(i-1),-.7,8,'inlet')
        lines.append(f'{14+i}.flow .012 .022')
    for i,(x,z) in enumerate([(-10,-6.8),(6,-6.8),(-13,5.1),(12,5.1)]):
        prop(17+i,x,0,z,'post')
        lines.append(f'{17+i}.emission 9 6 3 mask')
        prop(21+i,x,6.6,z,'halo')
        tint='1 .45 .17' if i in (0,3) else '.63 .82 1'
        lines.extend([f'{21+i}.light {tint} 110000 13',f'{21+i}.emission 14 9 3'])
    for i in range(9):
        prop(25+i,-12+3*i,.18,7.88,'edge')
        lines.append(f'{25+i}.emission 6 3 1 mask')


    import panel
    shutil.copy(Path(__file__).with_name('screens.png'),art.MODELS)
    def face(i,name,w,h,u,v,s,t):
        mesh=art.Mesh('screens')
        d=1.98 if i>=312 else 2
        k=d*.363970234/720
        a,b=k*w,k*h
        mesh.face([(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0)],uv=[(u,t),(s,t),(s,v),(u,v)])
        mesh.export(name,'Gantry instrument '+name)
        for key in (range(320,320+c['goal']) if i==312 else [i]):
            prop(key,0,-15,0,name)
            lines.append(f'{key}.unlit on')
    panel.build(face)


def lights():
    m=Fabricator(art)
    p=(0,0,0)
    for h,r,tile in [(1,.31,STRIPES),(1.2,.23,TAR),(6.4,.109,ZINC),(6.6,.15,IRON)]:
        q=(0,h,0)
        m.pipe(p,q,r,tile,12)
        p=q
    for side in (-1,1):
        q=(side*.43,6.6,0)
        m.bar(p,q,.14,IRON)
        for h in (6.28,6.92):
            t=(q[0],h,0)
            m.bar(q,t,.11,TAR)
            m.bar(t,(t[0],t[1],.36),.79,IRON,.59)
            m.bar((t[0],t[1],.36),(t[0],t[1],.41),.67,LAMP,.47)
    m.export('post','Quay work lights')
    m=Fabricator(art)
    m.pipe((0,0,0),(0,.14,0),.09,LAMP)
    m.export('halo','Marker bulb')
    m=Fabricator(art)
    m.bar((-1.5,0,0),(1.5,0,0),.32,STRIPES,.23)
    beacon(m,(1.5,0,0))
    m.export('edge','Apron curb')
