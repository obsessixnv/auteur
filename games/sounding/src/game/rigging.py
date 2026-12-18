"""Small closed meshes for moving, gameplay-driven hardware and glints.

Length along local Z is measured from the spear tip. Each link unit is a
real pair of interlocked rings. Sections of the breaking wave use the engine's
span mount so the circular wave can grow between its surface samples.
"""
from pathlib import Path
import base64, json, math, struct
from math import cos,sin,pi,sqrt


def normalized(v):
    scale=1/sqrt(sum(c*c for c in v))
    return tuple(c*scale for c in v)


class Mesh:
    def __init__(self):
        self.positions=[]
        self.normals=[]
        self.faces=[]
        self.parts=0

    def v(self, pos, normal):
        self.positions.append(pos)
        self.normals.append(normalized(normal))
        return len(self.positions)-1

    def surface(self, a,b,c):
        # Match the winding to smooth, outward vertex normals.
        x,y,z=self.positions[a],self.positions[b],self.positions[c]
        u,v,w=(y[i]-x[i] for i in range(3))
        p,q,r=(z[i]-x[i] for i in range(3))
        dot=sum(k*(self.normals[a][i]+self.normals[b][i]+self.normals[c][i])
                for i,k in enumerate((v*r-w*q,w*p-u*r,u*q-v*p)))
        self.faces.append((a,b,c) if dot>0 else (a,c,b))

    def quad(self, a,b,c,d):
        self.surface(a,b,c)
        self.surface(a,c,d)

    def torus(self, axes, long, short, tube, center=(0,0,0), n=16, m=6, square=False):
        self.parts+=1
        rows=[]
        for i in range(n):
            angle=2*pi*i/n
            a,b=cos(angle),sin(angle)
            if square:
                k=1/(abs(a)+abs(b))
                a,b=a*k,b*k
            nx,ny,_=normalized((a/long,b/short,0))
            row=[]
            for j in range(m):
                theta=2*pi*j/m
                direction=(nx*cos(theta),ny*cos(theta),sin(theta))
                p=list(center)
                norm=[0.0]*3
                for d,axis in enumerate(axes):
                    p[axis]+=(long*a,short*b,0)[d]+tube*direction[d]
                    norm[axis]=direction[d]
                row.append(self.v(p,norm))
            rows.append(row)
        for i in range(n):
            for j in range(m):
                self.quad(rows[i-1][j-1],rows[i][j-1],rows[i][j],rows[i-1][j])

    def lathe(self, profile,n=8):
        """Profile records are z, rx, ry and optional x/y offsets."""
        self.parts+=1
        last=None
        for row in profile:
            z,rx,ry=row[:3]
            x,y=row[3:] or (0,0)
            arc=[]
            for i in range(n):
                theta=i*2*pi/n
                p,q=cos(theta),sin(theta)
                arc.append(self.v((x+rx*p,y+ry*q,z),(p/rx,q/ry,0)))
            if last:
                for i in range(n):
                    self.quad(last[i-1],last[i],arc[i],arc[i-1])
            else:
                start=self.v((x,y,z),(0,0,-1))
                for i in range(n):
                    self.surface(arc[i-1],arc[i],start)
            last=arc
        end=self.v((x,y,z),(0,0,1))
        for i in range(n):
            self.surface(arc[i-1],arc[i],end)

    def write(self,folder,name):
        blob=bytearray()
        views=[]
        access=[]
        for data,fmt,count in [(self.positions,'fff',3),(self.normals,'fff',3),(self.faces,'III',1)]:
            start=len(blob)
            for record in data:
                blob.extend(struct.pack('<'+fmt,*record))
            views.append(dict(buffer=0,byteOffset=start,byteLength=len(blob)-start))
            entry=dict(bufferView=len(views)-1,componentType=5126 if count==3 else 5125,
                       count=len(data)*3//count,type='VEC3' if count==3 else 'SCALAR')
            if data is self.positions:
                entry.update(min=list(map(min,zip(*data))),max=list(map(max,zip(*data))))
            access.append(entry)
        doc=dict(asset=dict(version='2.0',generator='Saltwake rigging'),
                 scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],
                 meshes=[dict(primitives=[dict(attributes={'POSITION':0,'NORMAL':1},indices=2)])],
                 buffers=[dict(uri='data:application/octet-stream;base64,'+base64.b64encode(blob).decode(),
                               byteLength=len(blob))],
                 bufferViews=views,accessors=access)
        (folder/f'{name}.gltf').write_text(json.dumps(doc,separators=(',',':'))+'\n')
        recipe=f'provider fixture\nprompt Saltwake {name}\nseed 0\nscale 1\ntriangles {len(self.faces)}\n'
        if self.parts>1: recipe+=f'parts {self.parts}\n'
        (folder/f'{name}.recipe').write_text(recipe)


def body(lines,key,model,tint,extra=()):
    lines.extend([f'{key}.body static',f'{key}.collision off',
                  f'{key}.shape ball .007',f'{key}.position 0 -35 0',
                  f'{key}.colour {tint}'])
    if model: lines.append(f'{key}.model models/tide/{model}.gltf')
    lines.extend(f'{key}.{v}' for v in extra)

def moving_strip(lines,base,count,model,colour,fade,loop):
    for i in range(count):
        this=base+i
        body(lines,this,None,'.2 .23 .21')
        if not loop and i+1==count: continue
        key=base+100+i
        lines.extend([f'{key}.mount {this}', f'{key}.span {base+(i+1)%count} 0 0 0',
                      f'{key}.model models/tide/{model}.gltf',
                      f'{key}.emission {colour}', f'{key}.additive on', f'{key}.fade {fade}'])


def make(dest:Path):
    folder=dest/'models'/'tide'
    folder.mkdir(exist_ok=True,parents=True)

    # Pitch .136, outside dimensions .202 x .116. Solid steel, warm salt patina.
    ring=Mesh()
    ring.torus((2,0,1),.084,.041,.013,(0,0,-.068))
    ring.torus((2,1,0),.084,.041,.013,(0,0,.068))
    ring.write(folder,'chain')
    shaft=Mesh()
    shaft.lathe([(0,.003,.003),(.145,.055,.022),(.185,.031,.023),
                 (.26,.027,.027),(.28,.034,.034),(.31,.031,.031),(.315,.021,.021),
                 (.485,.021,.021),(.495,.029,.029),(.520,.029,.029)],10)
    for side in (-1,1):
        shaft.lathe([(.085,.013,.008,.024*side,0),(.15,.024,.016,.051*side,0),
                     (.198,.015,.008,.077*side,0),(.222,.003,.003,.084*side,0)],6)
    shaft.torus((2,1,0),.049,.039,.011,(0,0,.54),16,6)
    shaft.write(folder,'head')
    gild=Mesh()
    for z in (.275,.321,.470):
        gild.lathe([(z,.033,.033),(z+.011,.033,.033)])
    gild.write(folder,'ferrule')
    eye=Mesh()
    eye.torus((1,0,2),.089,.065,.008,n=12,square=True)
    eye.write(folder,'lock')
    halo=Mesh()
    halo.torus((0,1,2),.141,.141,.009,n=24)
    halo.torus((0,1,2),.179,.179,.006,n=16,square=True)
    halo.write(folder,'halo')
    # A small flare in front of the metal. The controller points local
    # -Z towards the lens and keeps the anchor at the actual weapon tip.
    # The long rays read against stone, the bright centre against glass.
    flare=Mesh()
    front=flare.v((0,0,-.183),(0,0,-1))
    back=flare.v((0,0,-.132),(0,0,1))
    rim=[]
    for i in range(16):
        a=i*pi/8+.15
        x,y=cos(a),sin(a)
        r=(.191,.026,.067,.026,.125,.026,.067,.026)[i%8]
        rim.append(flare.v((r*x,r*y,-.153),(x,y,0)))
    for i in range(16):
        flare.surface(front,rim[i],rim[i-1])
        flare.surface(back,rim[i-1],rim[i])
    flare.write(folder,'flare')
    glint=Mesh()
    glint.lathe([(-1.0,.008,.008),(-.38,.018,.018),(0,.011,.011)],6)
    glint.write(folder,'glint')
    wave=Mesh()
    # A thin crest and separate spindrift strokes keep the wave permeable
    # to the player's eye even when a ring crosses the lens.
    wave.lathe([(-1.0,.068,.041),(-.78,.115,.072),(-.58,.084,.056),
                (-.36,.134,.069),(-.16,.058,.075),(0,.068,.041)],8)
    wave.lathe([(-.94,.008,.009,-.11,.07),(-.71,.031,.029,-.12,.11),
                (-.49,.018,.02,-.16,.121),(-.41,.006,.007,-.17,.104)],6)
    wave.lathe([(-.55,.007,.008,.17,.078),(-.24,.028,.031,.14,.123),
                (-.08,.011,.012,.09,.078)],6)
    for i in range(7):
        a,b=.18*math.sin(4.2*i),.125+.09*math.cos(1.37*i)
        t=-.05-.13*i
        wave.lathe([(t-.013,.004,.006,a,b),(t,.009,.018,a+.005,b+.008),
                    (t+.014,.005,.006,a+.011,b+.012)],5)
    wave.write(folder,'crest')

    lines=['# Chain, harpoon head, ferrules and aimed glints']
    for i in range(10,58):
        body(lines,i,'chain','.36 .29 .19',['roughness .23','emission .18 .093 .024'])
    body(lines,58,'head','.48 .51 .50',['roughness .17'])
    lines.extend(['59.mount 58','59.model models/tide/ferrule.gltf','59.emission 1.6 .83 .25'])
    body(lines,60,'lock','1 1 1',['emission 3.4 2.67 1.21','additive on'])
    body(lines,61,'halo','1 1 1',['emission .8 2.75 3.1','additive on'])
    body(lines,62,None,'1 .71 .31',['light 1 .44 .12 1900 2.4','emission 4 2 .3'])
    body(lines,63,None,'.7 .86 1',['light .16 .8 1 5000 4','emission .3 3 6'])
    body(lines,64,'flare','1 .12 .06',['light 1 .14 .03 3700 2.6','emission 8 .75 .14','additive on'])
    body(lines,65,None,'.17 .23 .32',['light .74 .86 1 9200 7.5'])
    body(lines,66,None,'.28 .19 .11',['light 1 .595 .315 10380 2.45'])
    moving_strip(lines,70,6,'glint','2.1 1.25 .46','blade',False)
    moving_strip(lines,80,6,'glint','1.75 .5 .14','trail',False)
    moving_strip(lines,200,40,'crest','.24 .87 1.38','ring',True)
    return lines
