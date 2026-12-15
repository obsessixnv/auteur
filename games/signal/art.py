"""Little lacquered tin toys. Flat-shaded brass, enamel and wood, with a colour atlas."""
from math import sin, cos, pi, tau, sqrt
from struct import pack
from random import Random
import json, base64, zlib

INK='162231';DEEP='123843'; WOOD='713635'; LIGHT='c86c41'; BARK='4e2e39'
GOLD='f7b348'; BRASS='b46227'; CREAM='fff3c6'
RED='c32b3f'; BLUE='206293'; ICE='dfedf1'; LEAF='26756a'; NIGHT='243357'

def image(path, w, h, pixels):

    def chunk(tag, data):
        return pack('>I',len(data))+tag+data+pack('>I',zlib.crc32(tag+data))
    scan=b''.join(b'\0'+pixels[i:i+w*3] for i in range(0,len(pixels),w*3))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b''))

class Toy:
    def __init__(self):
        self.p=[]; self.n=[]; self.uv=[]; self.indices=[]; self.colours=[]; self.parts=[]; self.fasteners=set()

    def face(self, colour, *points):
        if colour not in self.colours:self.colours.append(colour)
        k=self.colours.index(colour)
        a,b,c=points[:3]
        u=[x-y for x,y in zip(b,a)]
        v=[x-y for x,y in zip(c,a)]
        n=[u[i-2]*v[i-1]-v[i-2]*u[i-1] for i in range(3)]
        length=sqrt(sum(t*t for t in n))
        start=len(self.p)
        for i,p in enumerate(points):
            self.p.append(p)
            self.n.append(tuple(t/length for t in n))
            t=tau*i/len(points)
            self.uv.append(((k%8+.5+.22*cos(t))/8,(k//8+.5+.22*sin(t))/8))
            if i>=2:self.indices.extend([start,start+i-1,start+i])

    def box(self,c,x,y,z,w,h,d,yaw=0,roll=0):
        self.parts.append((len(self.p),(x,y,z)))
        points=[]
        for i in range(8):
            a,b,e=((.5 if i&(1<<j) else -.5)*size for j,size in enumerate((w,h,d)))
            a,b=a*cos(roll)-b*sin(roll),a*sin(roll)+b*cos(roll)
            points.append((x+a*cos(yaw)+e*sin(yaw),y+b,z+e*cos(yaw)-a*sin(yaw)))
        for face in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]:
            self.face(c,*(points[i] for i in face))

    def drum(self,c,x,y,z,r,h,top=None,n=12,axis='y'):
        self.parts.append((len(self.p),(x,y,z)))
        def vert(i,up):
            t=tau*i/n
            rad=top if up and top is not None else r
            a,b,e=rad*cos(t),(.5 if up else -.5)*h,rad*sin(t)
            if axis=='x':return x+b,y-a,z+e
            if axis=='z':return x+a,y-e,z+b
            return x+a,y+b,z+e
        bottom=[vert(i,False) for i in range(n)]
        upper=[vert(i,True) for i in range(n)]
        for i in range(n):
            self.face(c,bottom[i-1],upper[i-1],upper[i],bottom[i])
        self.face(c,*bottom)
        self.face(c,*reversed(upper))

    def rivet(self,a,b):
        # A low-poly metal fixing between two enamel pieces.
        key=tuple(sorted((pack('<3f',*a),pack('<3f',*b))))
        if key in self.fasteners:return
        self.fasteners.add(key)
        dx,dy,dz=(q-p for p,q in zip(a,b))
        length=sqrt(dx*dx+dy*dy+dz*dz)
        if length<1.e-6:return
        radius=min(.018,length*.25)
        u=(-dy,dx,0) if abs(dz)<.85*length else (0,-dz,dy)
        n=sqrt(sum(v*v for v in u))
        u=tuple(v*radius/n for v in u)
        v=((dy*u[2]-dz*u[1])/length,(dz*u[0]-dx*u[2])/length,(dx*u[1]-dy*u[0])/length)
        ring=[]
        for i in range(4):
            angle=i*pi/2
            ring.append(tuple((p+q)/2+e*cos(angle)+f*sin(angle) for p,q,e,f in zip(a,b,u,v)))
        for i in range(4):
            self.face(BRASS,a,ring[i],ring[i-1])
            self.face(BRASS,b,ring[i-1],ring[i])

    def save(self,path,grain=False):
        def dist(a,b):return (a[0]-b[0])**2+(a[1]-b[1])**2+(a[2]-b[2])**2
        pieces=[list(dict.fromkeys(self.p[i:j])) for (i,_),(j,_) in zip(self.parts,self.parts[1:]+[(len(self.p),None)])]
        for i,(_,cen) in enumerate(self.parts):
            if not i:continue
            k=min(range(i),key=lambda j:dist(self.parts[j][1],cen))
            a,b=min(((p,q) for p in pieces[i] for q in pieces[k]),key=lambda pq:dist(*pq))
            # Anchor the decorative parts with pins from the underside.
            if path.name in ('table','rails') and dist(a,b)>.1:
                pa=(a[0],-.15,a[2]);pb=(b[0],-.15,b[2])
                self.rivet(a,pa)
                self.rivet(pa,pb)
                self.rivet(pb,b)
            else:
                self.rivet(a,b)
        assert len(self.colours)<=64 and len(self.indices)<=60000 and len(self.p)<65535,(path,len(self.indices))
        data=bytearray()
        views=[];access=[]
        def block(values,fmt,type_):
            begin=len(data)
            for value in values:data.extend(pack('<'+fmt,*value))
            views.append(dict(buffer=0,byteOffset=begin,byteLength=len(data)-begin))
            access.append(dict(bufferView=len(views)-1,type=type_,count=len(values),componentType=5123 if fmt=='H' else 5126))
        block(self.p,'3f','VEC3')
        access[0].update(min=list(map(min,zip(*self.p))),max=list(map(max,zip(*self.p))))
        block(self.n,'3f','VEC3')
        block(self.uv,'2f','VEC2')
        block([(i,) for i in self.indices],'H','SCALAR')
        pixels=b''.join(bytes.fromhex(c)*4 for c in self.colours+[INK]*(64-len(self.colours)))
        if grain:
            # Sample one patch of walnut with the same UVs as the enamel.
            image(path.with_suffix('.png'),768,384,woodgrain())
        else:
            image(path.with_suffix('.png'),32,32,b''.join(pixels[i:i+96]*4 for i in range(0,len(pixels),96)))
        primitive=dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),material=0,indices=3)
        doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],
                 meshes=[dict(primitives=[primitive])],accessors=access,bufferViews=views,
                 materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=2)),normalTexture=dict(index=1))],
                 images=[dict(uri=name+'.png') for name in (path.name,'relief','lacquer')],textures=[dict(source=i,sampler=0) for i in range(3)],samplers=[dict(minFilter=9729,magFilter=9729)],
                 buffers=[dict(uri='data:application/octet-stream;base64,'+base64.b64encode(data).decode(),byteLength=len(data))])
        path.with_suffix('.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
        path.with_suffix('.recipe').write_text('provider fixture\nprompt Firefly Junction '+path.name+'\nseed 6051\nscale 1\ncost 0\n')

def woodgrain():
    rng=Random(87)
    tones=['592f32','6d3933','653336','603039','733934','693734']
    data=bytearray()
    for j in range(384):
        tone=bytes.fromhex(tones[(j//28)%len(tones)])
        for i in range(768):
            streak=j+2.25*sin(i*.02+j*.06)+1.2*sin(i*.074+j*.1)
            t=4*sin(streak*.82)+5*sin(streak*2.7)+rng.randint(-3,4)
            if j%28==0:t-=23
            elif j%28==1:t+=16
            data.extend(round(channel+t) for channel in tone)
    return data

def bench(dest):
    desk=Toy()
    desk.box(BARK,0,-.55,0,26,.22,18)
    desk.save(dest/'walnut',grain=True)
    m=Toy()
    for y,c,w,d,h in [(-.33,WOOD,13.43,6.53,.22),(-.21,LIGHT,13.4,6.5,.04),(-.14,BRASS,13.31,6.41,.10),(-.08,GOLD,13.23,6.33,.06),(-.04,DEEP,13.15,6.25,.065)]:
        m.box(c,0,y,0,w,h,d)
    for side in (-1,1):
        m.box(GOLD,0,-.002,3.012*side,12.92,.012,.034)
        m.box(GOLD,6.45*side,-.002,0,.032,.012,6.04)
        for sign in (-1,1):
            x=6.30*side;z=2.86*sign
            m.drum(BRASS,x,.02,z,.18,.05)
            m.drum(GOLD,x,.063,z,.12,.05)
            m.box(INK,x,.09,z,.2,.012,.03,.77)
        for x in range(-10,11):
            m.box(BRASS,x*.54,0,side*2.85,.075,.02,.075,.785)
        for j in [-1,1]:
            x=side*6.1
            for z in [1.32,1.58,1.84,2.1]:
                m.box(GOLD,x,.015,z*j,.07,.045,.07,.785)
    m.save(dest/'table')

def rails(dest,r,span,stem):
    m=Toy()

    def tie(x,z,theta):
        m.box('9d5341',x,.031,z,.72,.061,.116,-theta)

    def line(x,z,angle,length):
        for off in (-.188,.188):
            X=x+off*cos(angle);Z=z+off*sin(angle)
            m.box('805134',X,.089,Z,.081,.08,length,-angle)
            m.box('f7ce75',X,.133,Z,.066,.015,length,-angle)
    line(0,0,0,stem)
    for i in range(8):tie(0,(i-3.5)*stem/8,0)
    for side in (-1,1):
        width=span+2*r
        line(side*width,0,0,stem)
        for i in range(10):tie(side*width,(i-4.5)*stem/10,0)
        for sign in (-1,1):
            m.box(GOLD,width*side,.026,sign*.84,1.25,.042,.08)
            for j in range(6):
                m.box(CREAM,(width+sign*.53)*side,.029,(j-2.5)*.283,.29,.05,.135,.48)
            z=sign*(stem/2+r)
            line(side*width/2,z,pi/2,span)
            for i in range(11):tie(side*(r+(i+.5)*span/11),z,pi/2)
            for edge in (-1,1):
                cx=side*(r if edge<0 else width-r)
                cz=sign*stem/2
                for i in range(10):
                    a=(i+.5)*pi/20
                    dx=edge*side*cos(a);dz=sign*sin(a)
                    theta=edge*side*sign*a
                    length=2*r*sin(pi/40)
                    if i%2==0:tie(cx+dx*r,cz+dz*r,theta)
                    for off in (-.188,.188):
                        R=r+off
                        m.box('885330',cx+dx*R,.09,cz+dz*R,.084,.08,length*R/r+.02,-theta)
                        m.box('f7ce75',cx+dx*R,.132,cz+dz*R,.068,.015,length*R/r+.01,-theta)
    m.save(dest/'rails')

def pine(m,x,z,h):
    m.drum(BARK,x,h*.11,z,.067,h*.22,n=7)
    for i in range(3):
        m.drum((LEAF,'249585','85e6bd')[i],x,h*(.35+.215*i),z,h*(.34-.066*i),h*.45,top=.035,n=7)

def house(m,x,z,c):
    m.box(CREAM,x,.4,z,1.23,.8,.91)
    m.box(WOOD,x,.125,z,1.38,.22,1.08)
    for j in (-1,1):
        m.box(c,x+.35*j,1.0,z,.925,.12,1.17,roll=-j*.63)
        m.box(BRASS,x+.35*j,.922,z,.93,.055,1.18,roll=-j*.63)
        m.box(INK,x+.421*j,.54,z+.47,.246,.32,.034)
        m.box(GOLD,x+.421*j,.54,z+.49,.18,.25,.034)
        m.box(WOOD,x+.421*j,.54,z+.523,.025,.26,.02)
        m.box(c,x+.421*j,.356,z+.5,.301,.051,.081)
    m.box(WOOD,x,.39,z+.466,.32,.58,.04)
    m.box('5c3951',x,.396,z+.488,.23,.49,.038)
    m.drum(GOLD,x+.069,.37,z+.519,.035,.038,n=7,axis='z')
    m.box(BRASS,x,1.28,z,.11,.08,1.20)
    m.box(WOOD,x+.32,1.245,z-.22,.19,.51,.22)
    m.box(RED,x+.32,1.51,z-.22,.25,.10,.27)
    m.box(ICE,x+.32,1.58,z-.22,.26,.055,.28)

def keeper(m,x,z,c):
    m.drum(INK,x,.065,z,.192,.13)
    m.drum(c,x,.259,z,.194,.31,top=.124)
    m.drum(CREAM,x,.392,z,.155,.06)
    m.drum('fca36c',x,.514,z,.155,.211)
    m.drum(c,x,.652,z,.196,.149,.153)
    m.drum(CREAM,x,.728,z,.083,.073,.047)
    for i in (-1,1):
        m.box(INK,x+i*.064,.52,z+.145,.041,.045,.041)
        m.drum(INK,x+i*.185,.258,z+.021,.055,.129,n=8)

def village(dest,side):
    m=Toy()
    x=side*2.75
    c=RED if side<0 else BLUE
    m.drum('17534d',x,.03,0,1.82,.076,n=32)
    m.drum('207872',x,.07,0,1.73,.056,n=32)
    m.drum('529e78',x,.099,0,1.59,.05,n=32)
    m.drum('9ab984',x,.131,0,1.43,.04,n=32)
    house(m,x,-.32,c)
    # Porcelain roof seals with an eight-ray sun and crescent moon.
    m.drum(BRASS,x,1.385,-.32,.419,.09,n=24)
    m.drum(NIGHT,x,1.45,-.32,.353,.054,n=24)
    if side<0:
        m.drum(GOLD,x,1.494,-.32,.173,.05,n=18)
        for i in range(8):
            a=i*pi/4
            m.box(CREAM,x+.25*sin(a),1.498,-.32+.25*cos(a),.045,.049,.112,a)
    else:
        m.drum(CREAM,x,1.494,-.32,.238,.05,n=24)
        m.drum(NIGHT,x+.091,1.526,-.417,.205,.048,n=24)
        m.box(ICE,x+.153,1.583,-.43,.076,.06,.076,.785)
    for d,z,h in [(-1.3,-.93,1.11),(-1.63,-.43,.76),(1.1,-.87,1.33),(1.66,-.28,.94),(1.54,.29,.65)]:
        pine(m,x+d*side,z,h)
    keeper(m,x-.93*side,.44,GOLD if side<0 else RED)
    # Wildflowers on the opposite verge.
    for off,dz in [(.92,.26),(1.283,.19),(1.17,.54),(.99,.52)]:
        m.drum(CREAM,x+side*off,.215,dz,.105,.07,n=6)
        m.drum(GOLD,x+side*off,.255,dz,.043,.039,n=6)
    m.box(INK,x,.194,1.02,1.95,.208,.484)
    m.box(BRASS,x,.249,1.02,1.91,.158,.453)
    for j in (-1,0,1):
        m.drum(INK,x+j*.58,.316,1.02,.21,.068,n=16)
    m.save(dest/('sun' if side<0 else 'moon'))

def pieces(dest):
    m=Toy()
    m.box(RED,0,.01,0,.59,.185,1.07)
    m.box(INK,0,.085,0,.65,.115,1.09)
    m.drum('de4136',0,.325,-.195,.214,.683,n=16,axis='z')
    for z in (-.473,-.135):
        m.drum(GOLD,0,.325,z,.22,.059,n=16,axis='z')
    m.drum(INK,0,.573,-.31,.10,.22,.14)
    m.drum(BRASS,0,.681,-.31,.154,.064)
    m.drum(CREAM,0,.33,-.55,.137,.116,axis='z')
    m.box(RED,0,.35,.313,.55,.44,.482)
    m.box(NIGHT,0,.477,.316,.569,.24,.315)
    m.box(CREAM,0,.623,.317,.67,.075,.58)
    m.box(RED,0,.696,.317,.635,.072,.558)
    m.drum(GOLD,0,.762,.319,.145,.096,.095)
    for s in (-1,1):
        for z in (-.353,.005,.35):
            m.drum(INK,.261*s,0,z,.147,.122,n=12,axis='x')
            m.drum(GOLD,.329*s,0,z,.097,.022,axis='x')
        m.box(BRASS,s*.286,.46,.31,.033,.24,.03)
        m.box(RED,s*.34,.006,0,.025,.047,.741)
    m.save(dest/'puff')
    m=Toy()
    m.drum(BRASS,0,0,.38,.246,.11)
    m.box(GOLD,0,.015,-.01,.176,.117,.86)
    for s in (-1,1):m.box(CREAM,.133*s,.03,-.294,.134,.116,.494,s*.72)
    m.drum(RED,0,.105,.38,.176,.12)
    m.save(dest/'arm')
    m=Toy()
    m.drum(GOLD,0,.048,0,.186,.121,.156,n=16)
    m.drum('fff95a',0,.18,0,.148,.194,.127,n=16)
    m.drum(CREAM,0,.302,0,.135,.075,.035)
    m.save(dest/'spark')
    m=Toy()
    m.drum('faff5c',0,0,0,.118,.181,.074,n=10)
    m.drum(CREAM,0,.117,0,.087,.07,.041,n=8)
    for j in (-1,1):
        m.box(CREAM,j*.127,.046,.026,.186,.043,.111,j*.43)
    m.save(dest/'glow')

def build(dest,r,span,stem):
    dest.mkdir()
    image(dest/'relief.png',2,2,bytes([128,128,255]*4))
    image(dest/'lacquer.png',2,2,bytes([0,154,10]*4))
    bench(dest)
    rails(dest,r,span,stem)
    for side in (-1,1):village(dest,side)
    pieces(dest)
