"""Marsh iris at the joints, pollarded willow and the last of the winter reeds."""
from math import cos, sin, tau


def folded(m,a,b,c,mat):
    """Dry slit leaves have two faces but no thickness at this distance."""
    m.face([a,b,c],mat,uvs=((.06,.997),(.94,.997),(.54,.004)))
    m.face([c,b,a],mat,uvs=((.54,.004),(.94,.997),(.06,.997)))


def iris(m,rng,x,y,z,height=1,count=11):
    """Sword-like paired leaves, the bent tip following the prevailing gust."""
    a=rng.uniform(0,tau)
    for i in range(count):
        a+=2.391
        dx,dz=cos(a),sin(a)
        h=rng.uniform(.31,.91)*height
        w=rng.uniform(.016,.052)*height
        spread=rng.uniform(.051,.179)*height
        root=x+.071*dx,y-.016,z+.019*dz
        def blade(k):
            return root[0]+dz*w*k,root[1],root[2]-dx*w*k
        center=(x+.094*dx+.367*spread+.014,h*.591+y,z+dz*.441*spread)
        tip=(x+dx*spread+.147*h,y+h,z+dz*spread)
        mat=rng.choice(('reed','eelgrass','kelp','wrack'))
        if i%3==0:
            tip=(tip[0]+.095*dx,tip[1]-.136*height,tip[2]-.087*dz)
            edge=(center[0]+w*dz,center[1],center[2]-w*dx)
            folded(m,blade(-1),blade(1),center,mat)
            folded(m,blade(1),edge,center,mat)
            folded(m,center,edge,tip,mat)
        else:
            folded(m,blade(-1),blade(1),tip,mat)
    for i in range(count//9):
        h=rng.uniform(.614,1.016)*height
        base=(x+.034*i,y-.013,z-.03+i*.021)
        stem=(x+.126*h,y+h,z-.02)
        # Heads are russet on one side and grey where sea-salt catches the sun.
        folded(m,base,(base[0]+.018,y-.013,z-.044),stem,'reed')
        tip=stem[0]+.048,stem[1]+.116*height,stem[2]-.01
        folded(m,(stem[0]-.028,stem[1]-.073,stem[2]),(stem[0]+.027,stem[1]-.073,stem[2]),tip,'rust')


def sill(m,rng,x,y,z,width=.69):
    """Tang drapes over the edge of the stone coping and catches sediment."""
    for k in range(10):
        u=x+rng.uniform(-.51,.51)*width
        h=y+.007+rng.uniform(.009,.051)
        w=rng.uniform(.056,.137)
        d=rng.uniform(.052,.227)
        tip=u+.21*w,h-d,z+.037
        mat=rng.choice(('moss','eelgrass','kelp','wrack'))
        folded(m,(u-w,h-.028,z-.054),(u+w,h-.031,z-.051),tip,mat)
        folded(m,(u-w,y+.004,z-.021),(u+w,y+.006,z-.023),
               (u-.031,y+.021,z-.262),mat)


def weeds(m,rng,x,y,z,size=1):
    """A raft of water-lily leaves trapped among the mooring stones."""
    for j in range(9):
        a=rng.random()*tau
        px=x+rng.uniform(-.583,.551)*size
        pz=z+rng.uniform(-.327,.328)*size
        r=rng.uniform(.064,.196)*size
        centre=(px,y+rng.uniform(.004,.028),pz)
        mat=rng.choice(('eelgrass','wrack','kelp','moss'))
        def lip(k):
            t=a+.723*k
            return px+r*sin(t),y+.011+.018*cos(3*t),pz+r*cos(t)
        for k in range(8):
            m.face([centre,lip(k),lip(k+1)],mat,uvs=((.5,.5),
                (.5+.41*sin(.723*k),.5+.41*cos(.723*k)),
                (.5+.41*sin(.723*k+.723),.5+.41*cos(.723*k+.723))))
