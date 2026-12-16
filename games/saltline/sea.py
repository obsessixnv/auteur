"""An open, wind-driven reach. The slipway descends beneath the surface."""
from math import cos, sin, sqrt, tau
from random import Random

GRID=56
LEVEL=-.14
WAVES=[(1,4,.162,.6),(-3,6,.083,1.9),(5,5,.049,2.1),(8,-3,.04,.3),(2,13,.044,2.5),
       (-7,10,.041,.86),(9,17,.025,.8),(4,-11,.033,.69),(11,5,.026,-2.)]


def swell_height(x,z):
    """Signed displacement from mean water at a point in the world."""
    u,v=x/96+.5,(z-160)/96+.5
    return sum(h*sin(tau*(a*u+b*v)+phase) for a,b,h,phase in WAVES)


def field(rng,nx,nz):
    """Wrap the gradient of every octave around both seams."""
    rows=[[rng.uniform(-1,1) for i in range(nx)] for j in range(nz)]
    for row in rows:
        row.append(row[0])
    rows.append(rows[0])
    def at(x,z):
        x,z=x*nx%nx,z*nz%nz
        i,j=int(x),int(z)
        x,z=x-i,z-j
        x,z=x*x*(3-2*x),z*z*(3-2*z)
        lower,upper=rows[j],rows[j+1]
        a=lower[i]+x*(lower[i+1]-lower[i])
        b=upper[i]+x*(upper[i+1]-upper[i])
        return a+z*(b-a)
    return at


def surface():
    from workshop import art
    # The long fetch, interference from the headland and wind tearing off
    # each crest share one periodic height field. Use its actual slopes
    # for the normal map so the breaking water follows the highlights.
    size=512
    rng=Random(407)
    gust,curl,chop,ripple,cross,tip,spindrift=[
        field(rng,*d) for d in [(5,7),(9,14),(12,34),(25,72),(47,26),(51,143),(107,224)]]
    swell,crest=[],[]
    for j in range(size):
        row,breakers=[],[]
        z=j/size
        for i in range(size):
            x=i/size
            wind=gust(x,z)
            bend=curl(x,z)
            u=x+.024*wind
            v=z-.013*bend+.011*wind
            a=chop(u,v)
            b=ripple(u+.02*bend,v+.006*a)
            c=cross(u,v)
            d=tip(u+.02*a,v+.003*c)
            e=spindrift(u,v+.002*d)
            cut=rng.uniform(-1,1)
            row.append(.49*a+.201*b+.235*c+.087*d+.033*e+.017*cut)
            foam=min(1.,max(0.,(a+.42*b+.21*c+.44*d+.42*wind+.51*e+.37*cut-1.18)*2.3))
            white=min(1.,max(0.,(abs(a)+.32*d+.41*b+wind+.51*cut-1.48)))
            breakers.append((wind,cut,min(1.,foam+.36*white)))
        swell.append(row)
        crest.append(breakers)
    base,normal,finish=[],[],[]
    for j in range(size):
        row,bump,oil=bytearray(),bytearray(),bytearray()
        for i in range(size):
            wind,grain,foam=crest[j][i]
            rx=1.07*(swell[j][i-1]-swell[j][(i+1)%size])
            ry=1.07*(swell[(j+1)%size][i]-swell[j-1][i])
            inv=126/sqrt(1+rx*rx+ry*ry)
            bump.extend((128+round(rx*inv),128+round(ry*inv),128+round(inv)))
            light=round(4*wind+7*swell[j][i]+2*grain+foam*166)
            row.extend((17+light,39+light,46+light))
            oil.extend((0,round(46+11*wind+6*grain+foam*85),round(97-foam*94)))
        base.append(row)
        normal.append(bump)
        finish.append(oil)
    art.png("fetch",size,size,base)
    art.png("chop",size,size,normal)
    art.png("crests",size,size,finish)


def swell():
    from workshop import art
    # The long swells join exactly around a 96 m patch. The derivatives
    # give one continuous normal on both sides of each seam.
    n=GRID
    def sample(i,j):
        x,z=96*(i/n-.5),96*(j/n-.5)
        height=dx=dz=0
        for a,b,amplitude,phase in WAVES:
            t=tau*(a*(i%n)+b*(j%n))/n+phase
            height+=amplitude*sin(t)
            dx+=amplitude*cos(t)*a*tau/96
            dz+=amplitude*cos(t)*b*tau/96
        return (x,height,z), ((3*x+z)/96,(3*z-x)/96), art.unit((-dx,1,-dz))
    m=art.Mesh("fetch")
    grid=[[sample(i,j) for i in range(n+1)] for j in range(n+1)]
    for j in range(n):
        for i in range(n):
            points,uv,normals=zip(grid[j+1][i],grid[j+1][i+1],grid[j][i+1],grid[j][i])
            m.face(points,uv=uv,normals=normals)
    m.export("reach","Long tidal swells under a cross wind",normal_map="chop",finish_map="crests")


def build(lines,body,waterline):
    surface()
    swell()
    for j in range(7):
        for i in range(5):
            ident=300+j*5+i
            body(ident,(96,.5,96),(96*(i-2),waterline,160-96*j))
            lines.extend([f"{ident}.collision off",f"{ident}.model models/reach.gltf",
                          f"{ident}.flow -.009 .023"])
