"""Coastal bathymetry from the actual island and reef positions in each harbor."""
from math import cos, hypot, sin
from random import Random


def surface(art, stage, coast):
    """Paint a local chart at 24 pixels/metre. Stretch only open water at the edges."""
    name = f"water{stage}"
    width, height = 768,576
    # Deep water, channel, sandbank, shallows and the breaking wave.
    deep, blue, shoal, surf = [
        ("063057", "036699", "06b8bf", "95f4d8"),
        ("123058", "045487", "049e99", "7bddbe"),
        ("162355", "144581", "0785ac", "67ccdf"),
    ][stage-1]
    gradient = []
    for a,b,n in [(deep,blue,88),(blue,shoal,100),(shoal,surf,68)]:
        gradient.extend(art.blend(a,b,i/n) for i in range(n))
    # Consider only the nearby coast when sampling the shallow shelf.
    rows = []
    for j in range(height):
        z = (j+.5)/24-12
        row = bytearray()
        neighbors = [(cx,cz-z,r) for cx,cz,r in coast if abs(cz-z)<r+4]
        for i in range(width):
            x = (i+.5)/24-16
            distance = min((hypot(x-cx, dz)-r for cx,dz,r in neighbors),default=6)
            swell = sin(2.4*x+z*2.7)+sin(5*z-1.6*x)
            stroke = sin(26*z+3*swell+1.6*sin(x*5))
            ripple = sin(59*z+4*sin(3*x+z)+2*swell)
            d = distance+.055*swell+.03*stroke+.028*ripple
            shelf = max(0,1-max(0,d)/4)
            tint = 48+176*shelf*shelf+11*swell+9*stroke+6*ripple+18*sin(.72*x+1.1*z)
            fade = max(0,min(1,15-abs(x),11-abs(z)))
            tint = 68 + (tint-68)*fade
            if d<.08 or abs(d-.24)<.025 and stroke>-.6:
                color = (215,255,242)
            else:
                color = gradient[max(0,min(255,int(tint)))]
            row.extend(color)
        rows.append(row)
    art.png(name,width,height,rows)
    mesh = art.Mesh(name)
    def spans(radius):
        grid = [(-48,0),(-radius,.001),(radius,.999),(48,1)]
        return zip(grid,grid[1:])
    for (x,u),(xx,uu) in spans(16):
        for (z,v),(zz,vv) in spans(12):
            mesh.face([(x,.70,z),(x,.70,zz),(xx,.70,zz),(xx,.70,z)],
                      uv=[(u,v),(u,vv),(uu,vv),(uu,v)])
    mesh.export(name,"Coastal depth chart and cross seas", normal_map="swell",finish_map="waterfinish")
    return name


def wind(art):
    """Tangent-space wavelets with long broken crests, shared between charts."""
    size = 512
    def rows():
        for j in range(size):
            row = bytearray()
            z = j*.64
            for i in range(size):
                x = i*.28
                a = sin(z*1.7+1.5*sin(x+z*.27)+.6*sin(x*2.7))
                b = cos(z*3.1+sin(x*1.9-z*.45))
                fade = min(1,i/20,(size-1-i)/20,j/20,(size-1-j)/20)
                row.extend((round(128+4*b*fade),round(128+(11*a+5*b)*fade),254))
            yield row
    art.png("swell",size,size,rows())
    art.png("waterfinish",2,2,[bytes((0,105,6))*2]*2)


def headlands(art, seed):
    """Two overlapping silhouettes of eroded stone out past the channel."""
    rng = Random(seed)
    for name,palette in [("cape",["305675","47798a","659890","619085"]),
                         ("ridge",["6889a1","85a6b0","9bbcc1","aecac8"])]:
        mesh = art.Mesh()
        last = None
        for i in range(121):
            x = (i-60)*.7
            h = max(.06,1.7+sin(x*.83)+1.4*cos(.37*x)+1.55*sin(.16*x)+rng.uniform(-.45,.45))
            r = rng.uniform(-.25,.25)
            strip = [(x,-1,0),(x,.62*h,-.8+r),(x,h,-1.45+r),(x,h+.07,-2.8+r)]
            if last:
                for j in range(3):
                    mesh.face([last[j],strip[j],strip[j+1],last[j+1]],palette[j+rng.randrange(2)])
            last = strip
        mesh.export(name,"Headlands in sea haze")


def gull(art):
    mesh = art.Mesh()
    for side in (-1,1):
        wing = [(0,.00,.065),(.10,.09,.078),(.23,.135,.048),(.34,.09,.028),(.42,.022,0)]
        last = None
        for i,(x,y,width) in enumerate(wing):
            z = .1*x
            edge = [(side*x, y, z-width),(side*x, y+.024, z+width)]
            if last:
                face = last+edge[::-1]
                if not width:
                    face.pop()
                for points in (face,face[::-1]):
                    mesh.face(points, "18334a" if i==4 else "fff5dc")
            last = edge
    mesh.export("gull","Gliding gull with ink-black wing tips")


def wakes(art):
    """Two tapered strips. The rule keeps them on the moving hull's waterline."""
    for side,name in ((-1,"port"),(1,"starboard")):
        mesh = art.Mesh()
        last = None
        for i in range(24):
            t = i/23
            x = .15-t*1.72
            z = .32+.33*t+.026*sin(27*t)
            width = (.012+.17*sin(3.1*t)**2)*(.72+.28*cos(i*2.7))
            edge = [(x,1,side*(z+delta*width)) for delta in (-.5,.5)]
            if last:
                face = last+edge[::-1]
                mesh.face(face if side<0 else face[::-1],
                          "dbfffa" if i%5 and i<17 else "6bd7df")
            last = edge
        mesh.export(name,"Curling bow wave and broken whitecaps")
