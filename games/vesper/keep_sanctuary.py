"""Chancel finishes and the descent to the Drowned Court."""
from pathlib import Path
from random import Random
import shutil

from workshop import art


# Bay centres and the inward direction of the window light. The transverse
# bays light the two branches of the processional walk after the crossing.
_RUBY = {
    (1,0): ((-3,93),(-9,105),(-18,69),(-6,45),(-15,21)),
    (-1,0): ((3,105),(9,117),(6,81),(18,69),(12,45),(6,33),
             (42,69),(15,9),(9,27)),
    (0,1): ((24,57),(42,57),(-9,9)),
}
_BLUE = {
    (1,0): ((-3,111),(-6,87),(-12,75),(-12,39),(-42,75),(-9,27),(-9,15)),
    (-1,0): ((6,57),(-36,69)),
    (0,1): ((-36,57),),
}
_GLASS = {centre:(sheet,u,v) for sheet,group in ((2,_RUBY),(3,_BLUE))
          for (u,v),centres in group.items() for centre in centres}


def ledger(s):
    """Refinish the existing floor bodies. All slabs retain their planar tops."""
    art.MODELS=s.keep.models
    for ext in ('','_normal','_finish'):
        file='keep_sanctuary'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(file),art.MODELS/file)
    rng=Random(8788)
    floors=[i for i,l in enumerate(s.lines) if '.model models/pave_' in l]
    sizes={l.partition('.')[0]:tuple(map(float,l.split()[2:]))
           for l in s.lines if '.shape box ' in l}
    for i,(x0,z0,x1,z1,y,end) in zip(floors,s.ground,strict=True):
        key=s.lines[i].partition('.')[0]
        w,h,d=sizes[key]
        assert (w,d)==(x1-x0,z1-z0) and y==end==0 and w%6==d%6==0
        cx,cz=(x0+x1)/2,(z0+z1)/2
        m=art.Mesh('keep_sanctuary')
        lit=False
        for x in range(x0+3,x1,6):
            for z in range(z0+3,z1,6):
                tile,u,v=_GLASS.get((x,z),(rng.randrange(2),rng.choice((-1,1)),0))
                lit|=tile>=2
                corners=[(-3,-3),(-3,3),(3,3),(3,-3)]
                pts=[(x-cx+a,h/2,z-cz+b) for a,b in corners]
                uv=[((tile%2+(3+u*a+v*b)/6)/2,(tile//2+(3+u*b-v*a)/6)/2)
                    for a,b in corners]
                m.face(pts,uv=uv)
        # Close the sides and bed to the dimensions of the physical slab.
        top=[(a*w/2,h/2,b*d/2) for a,b in ((-1,-1),(-1,1),(1,1),(1,-1))]
        base=[(x,-h/2,z) for x,_,z in top]
        uv=[(0,0),(.5,0),(.5,.5),(0,.5)]
        for j in range(4):
            m.face([top[j],top[j-1],base[j-1],base[j]],uv=uv)
        m.face(base[::-1],uv=uv)
        name='keep_sanctuary_floor'+key
        m.export(name,'Worn ledger stones under stained glass',
                 normal_map='keep_sanctuary_normal',finish_map='keep_sanctuary_finish')
        s.lines[i]=f'{key}.model models/{name}.gltf'
        if lit:
            s.lines.append(f'{key}.emission .69 .69 .69 mask')


def water():
    """A shelf of the same tide as the court beyond the threshold."""
    from math import sin
    from keep_mesh import Mason
    from inundation_swell import LEVEL
    m=Mason()
    m.sheet='inundation_rain'
    m.mesh=art.Mesh(m.sheet)
    # The upper landing of the court lies one metre above its datum.
    for i in range(-7,7):
        for j in range(1,16):
            p=[(4*(i+a),4*(j+b)) for a,b in ((0,0),(1,0),(1,1),(0,1))]
            m.mesh.face([(x-3,LEVEL-1+.017*sin(.84*x+.62*z),-z) for x,z in p],
                        uv=[(.11*x-.012*z,-.11*z-.012*x) for x,z in p])
    return m


def descent(s):
    """Reuse the two structural bays and their origins at the far end of the gate."""
    from keep_districts import fixture
    import keep_sanctuary_stair as stair
    fixture(s,'sanctuary_porch',stair.porch,-3,0,-6)
    fixture(s,'sanctuary_trim',stair.trim,-3,0,-6,glow=1.94,
            light=(1,.492,.217,52400,8.5))
    fixture(s,'sanctuary_bridge',stair.bridge,3,0,-6,glow=1.36,
            light=(.39,.66,1,132000,14))
    for ext in ('','_normal','_finish'):
        file='inundation_rain'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(file),s.keep.models/file)
    key=fixture(s,'sanctuary_water',water,3,0,-6)
    s.lines.append(f'{key}.flow -.008 .019')
