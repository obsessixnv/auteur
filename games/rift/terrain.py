"""Eroded basalt escarpments, a cooling channel and flight hardware."""
from math import sin, cos, tau
from random import Random


def quad(m, points, uv, normal=None):
    m.face(points, uv=uv, normals=[normal]*4 if normal else None)


def cliffs(art, side,variant):
    rng = Random(107 + side+variant*33)
    mesh = art.Mesh('basalt')
    # Join at a repeating coastline, leave the inner 20 m clear for the pilot.
    for i in range(65):
        z = -i*.75
        col = []
        relief = 1.45*sin(i*tau/32+side) + 1.1*sin(i*tau/16-side) + rng.uniform(-.75, .75)
        # A low shoreline opens out under the cooling towers. The spillway
        # has tall side walls. Both profiles meet at the same seam.
        shift=sin(i*tau/128)**2
        rise=(-8 if variant==1 else 12 if variant==2 else 0)*shift
        for j in range(13):
            h = j/12
            edge = i in (0, 64)
            x = 14 + 1.8*sin(i*tau/32) + h*(4 + sin(i*tau/8))
            y = -1 + h*(max(3,13 + 1.75*relief + rise))
            if edge:
                y = -1 + h*13
            else:
                x += rng.uniform(-.57, .57)
                y += rng.uniform(-.2,.2)
            col.append((side*x, y, z))
        if i:
            for j in range(12):
                points = [last[j], col[j], col[j+1], last[j+1]]
                # Mirror alternate repeats to hide the vertical seams.
                uv = [(abs(16-k%32)/16, 1-h/12) for k,h in
                      [(i-1,j),(i,j),(i,j+1),(i-1,j+1)]]
                if side == 1:
                    points.reverse()
                    uv.reverse()
                for k in (1,2):
                    idx = [0,k,k+1]
                    face = [points[t] for t in idx]
                    mesh.face(face, uv=[uv[t] for t in idx])
        last = col
    mesh.export(('east' if side == 1 else 'west')+str(variant), 'Eroded basalt column walls above the intake')


def tide(art):
    rng = Random(77)
    rows = []
    normals = []
    for j in range(512):
        row, normal = bytearray(), bytearray()
        for i in range(256):
            x = (i-128)*.16
            wave = sin(4*x + .37*j) + sin(1.7*x-.19*j)
            s = int(14 + rng.random()*6 + 3*wave)
            row.extend((s,s+10,s+15))
            normal.extend((128+int(4*wave),128+int(6*sin(j*.99+wave*1.3)+rng.uniform(-5,5)),254))
        rows.append(row)
        normals.append(normal)
    art.png('brine',256,512,rows)
    art.png('ripples',256,512,normals)
    art.png('oil',2,2,[bytes((0,34,113))*2]*2)
    m = art.Mesh('brine')
    quad(m,[(-20,0,0),(20,0,0),(20,0,-48),(-20,0,-48)],[(0,1),(1,1),(1,0),(0,0)])
    m.export('inlet','Oil streaks in the cooling water',normal_map='ripples',finish_map='oil')


def hardware(art):
    rng = Random(327)
    # Salvage collar. A luminous inner lip and heavy protective baffles.
    m = art.Mesh()
    for i in range(48):
        def ring(j,r,z):
            a = tau*j/48
            return r*cos(a), .78*r*sin(a), z
        profile = [(2.55,-.25),(2.55,.18),(2.68,.22),(2.73,.19),(3,.22),(3.04,-.23),(2.55,-.25)]
        for (r,z),(s,w),ink in zip(profile,profile[1:],[
            '209398','6dffff','041722','dc6c22' if i%6<2 else '2b353d','1f2527','184044']):
            points = [ring(i,r,z),ring(i,s,w),ring(i+1,s,w),ring(i+1,r,z)]
            m.face(points,ink,normals=[(0,0,1)]*4 if ink=='6dffff' else None)
    m.export('collar','Magnetic personnel pod capture collar')
    for name,length in [('idle',.23),('burn',1.14)]:
        m = art.Mesh()
        for i in range(18):
            def jet(j,r,z):
                return (r*cos(tau*j/18), r*sin(tau*j/18), z)
            profile = [(0.136,0),(.116,length*.38),(.057,length*.75),(.01,length*rng.uniform(.94,1))]
            for (r,z),(s,w),ink in zip(profile,profile[1:],['e2ffff','60dfff','3199ff']):
                m.face([jet(i,r,z),jet(i+1,r,z),jet(i+1,s,w),jet(i,s,w)],ink,
                       normals=[(0,0,1)]*4)
        m.export(name,'Ionised exhaust')
    m = art.Mesh('sky')
    quad(m,[(-122,-66,0),(122,-66,0),(122,66,0),(-122,66,0)],
         [(0,1),(1,1),(1,0),(0,0)],(.4,.8,.447214))
    m.export('front','Distant ash plume in the caldera behind the refinery')


def build(art):
    for side in (-1,1):
        for variant in range(3):
            cliffs(art,side,variant)
    tide(art)
    hardware(art)
    gallery(art)


def gallery(art):
    from foundry import Fabricator, TAR, RUST, IRON, PAINT, ZINC, LAMP, PIPE, STRIPES
    # Corrugated spillway ceiling. Longitudinal coolant pipes catch slots of sunlight.
    m = Fabricator(art)
    for s in (-1,1):
        for i in range(4):
            z=-4*i
            p,q=(0,12,z),(s*10.4,12,z)
            m.bar(p,q,.6,IRON,3.8)
            m.bar(p,q,.87,TAR,.45)
            m.bar(q,(s*10.4,-1,z),1,RUST,1.3)
            m.bar(q,(s*8.6,10.45,z),.38,PAINT)
            m.bar((s*10.4,0,z),(s*10.4,1.8,z),1.45,STRIPES,1.65)
            m.bar(q,(s*10.4,0,z),.36,TAR)
            for x in (3.4,8.4):
                a=(s*x,11.44,z)
                m.bar(q,a,.24,IRON)
                m.bar(a,(s*x,11.36,z),.76,LAMP,1.8)
            for y,r,tile in [(2.8,.33,TAR),(5,.67,PAINT),(8.6,.47,PIPE)]:
                a=(s*9.92,y,z)
                b=(s*9.92,y,z-.19)
                m.bar(q,a,.18,ZINC)
                m.pipe(a,b,r*1.22,IRON)
                m.pipe(b,(s*9.92,y,z-4),r,tile,12)
        m.bar((s*10.4,12,0),(s*10.4,12,-4),.27,IRON)
        m.bar((s*10.4,12,-4),(s*10.4,12,-8),.27,IRON)
        m.bar((s*10.4,12,-8),(s*10.4,12,-12),.27,IRON)
    m.export('gallery','Slotted light wells above a high pressure return manifold')
    # Loose power lines. The lowest span is above the altitude limiter.
    m=Fabricator(art)
    for s in (-1,1):
        m.bar((s*12,-1,0),(s*12,18,0),.32,IRON)
        m.bar((s*12,18,0),(s*12,16,0),.39,PAINT)
        m.bar((s*12,18,0),(s*12,16,3),.25,ZINC)
    for i in range(4):
        p=(-12,18,0)
        for j in range(1,21):
            x=j/10-1
            q=(12*x,18-(1-x*x)*(4+i*.86), (1-x*x)*i*1.5)
            if j==20: q=(12,18,0)
            m.pipe(p,q,.032 if i else .09,TAR,5)
            p=q
    m.export('lines','Suspended bus cables over the tidal cut')
    m=art.Mesh()
    m.face([(-.021,-.025,0),(.025,-.012,0),(.013,.029,-.19),(-.014,.016,-.19)],
           'ff8a24',normals=[(.4,.8,.447214)]*4)
    m.export('cinder','Hot fleck of clinker')


def airlock(art):
    from foundry import Fabricator, TAR, RUST, IRON, PAINT, ZINC, LAMP, DUCT, STRIPES
    # The blast door seals between the two portal frames after the craft crosses.
    m=Fabricator(art)
    for s in (-1,1):
        for z in [0,-5]:
            p=(0,12,z)
            q=(s*11.4,12,z)
            m.bar(p,q,2.2,PAINT,1.56)
            m.bar(q,(s*11.4,-1,z),2.6,TAR,1.84)
            m.bar(q,(s*11.4,0,z),2.24,STRIPES,2.08)
            for x in range(1,11,2):
                edge=(s*x,12,z)
                m.bar(p,edge,2.05-x*.003,IRON,1.65)
                m.bar(edge,(s*x,10.72,z),.4,ZINC)
                m.bar((s*x,10.72,z),(s*(x-1.6),10.72,z),.29,LAMP)
            for y in range(1,11,2):
                edge=(s*9.94,y,z)
                m.bar(q,edge,.24,IRON)
                m.bar(edge,(s*9.94,y+1.24,z),.45,LAMP)
        m.bar((s*11.4,12,0),(s*11.4,12,-5),2.06,IRON)
    m.export('bulkhead','Reinforced pressure lock')
    m=Fabricator(art)
    for i in range(6):
        p=(0,i*2,0)
        if i: m.bar((0,i*2-2,0),p,.33,IRON)
        for s in (-1,1):
            q=(s*11,i*2,0)
            m.bar(p,q,1.99,STRIPES if i==0 else DUCT,.47)
            m.bar(p,q,.17,RUST,.56)
            for x in range(1,11,2):
                b=(s*x,i*2,0)
                m.bar(q,b,.11+x*.002,IRON,.67)
                m.bar(b,(s*x,i*2+.94,0),.24,TAR,.67)
    m.export('seal','Blast door with hydraulic rams and reinforced shutter')
