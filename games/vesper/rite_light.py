"""Three colours of incandescent dust, painted and swept through local space."""
from math import cos, exp, pi, sin, tau
from random import Random

from cantor_art import art

WIDTH,HEIGHT=768,128


def maps():
    """A repeating hot filament with softer, disconnected flecks on either side."""
    rng=Random(73994)
    dust=[[0.]*WIDTH for _ in range(HEIGHT)]
    for _ in range(112):
        i=rng.randrange(WIDTH)
        j=round(rng.triangular(4,HEIGHT-6,.61*HEIGHT))
        length=rng.randrange(5,73)
        angle=rng.uniform(-.13,.13)
        peak=rng.uniform(.27,.96)
        for k in range(length):
            span=k/length
            height=j+angle*k
            for y in range(round(height)-2,round(height)+3):
                if 0<=y<HEIGHT:
                    energy=peak*sin(pi*span)**.52*exp(-1.6*(height-y)**2)
                    dust[y][(k+i)%WIDTH]+=energy
    tones=[[],[],[]]
    coverage=[]
    for j in range(HEIGHT):
        scar,amber,silver,mask=bytearray(),bytearray(),bytearray(),bytearray()
        for i in range(WIDTH):
            u,v=tau*(i+.5)/WIDTH,(j+.5)/HEIGHT
            wobble=.017*sin(6*u)+.009*sin(13*u+.75)+.006*sin(23*u+.13)
            d=v-.46-wobble
            smoke=.51+.12*sin(12*u+25*v)+.19*sin(6*u-16*v)+.13*sin(3*u+4*v)
            grain=rng.uniform(.68,1.)
            wake=exp(-19*d*d)*(.15+.18*smoke)*grain
            streak=exp(-316*d*d)*(.26+.19*smoke)
            core=exp(-2520*d*d)*(.66+.19*smoke)
            edge=exp(-2387*(d-.11-.036*sin(4*u-.3))**2)*max(0.,.16+.42*sin(6*u+49*v))
            flakes=dust[j][i]*grain
            energy=min(1.,wake+streak+core+edge+flakes)
            fire=min(1.,(core+flakes)*1.13)
            scar.extend((255,round(10+84*fire),round(28+37*fire)))
            amber.extend((255,round(83+127*fire),round(18+106*fire)))
            silver.extend((round(37+154*fire),round(121+123*fire),255))
            mask.extend((round(255*energy),208,0))
        tones[0].append(scar)
        tones[1].append(amber)
        tones[2].append(silver)
        coverage.append(mask)
    art.png("rite_carmine",WIDTH,HEIGHT,tones[0])
    art.png("rite_amber",WIDTH,HEIGHT,tones[1])
    art.png("rite_silver",WIDTH,HEIGHT,tones[2])
    art.png("rite_dust",WIDTH,HEIGHT,coverage)
    art.png("rite_flat",2,2,[bytes((128,128,255))*2]*2)


def strand(mesh,point,index,segments):
    """Turn a curved brush stroke into a ribbon visible from either side."""
    for k in range(segments):
        for m in range(2):
            uv=[(x/segments,y/2) for x,y in ((k,m),(k+1,m),(k+1,m+1),(k,m+1))]
            pts=[point(u,v) for u,v in uv]
            tex=[(.194*index+u*.88,v) for u,v in uv]
            for ids in ((0,1,2),(0,2,3)):
                p=[pts[i] for i in ids]
                t=[tex[i] for i in ids]
                mesh.face(p,uv=t)
                mesh.face(p[::-1],uv=t[::-1])


def wake(index,count):
    """A cross section of the gold thread drawn out by a moving tine."""
    m=art.Mesh("rite_amber")
    # Three crossed strands retain some width on a vertical stroke.
    # Continue the dust pattern from one length to the next. Keep its
    # bright centre on the axis even as the last embers spread and cool.
    for lane in range(3):
        angle=pi*lane/3
        x,y=cos(angle),sin(angle)
        for i in range(3):
            points=[]
            uv=[]
            for along,j in ((0,i),(1,i),(1,i+1),(0,i+1)):
                u=(index+along)/count
                v=(0,.37,.55,1)[j]
                width=(.211+.193*sin(pi*u)**.77)*(1-.66*u**3)
                radius=width*(v-.46)
                points.append((x*radius,y*radius,-along))
                uv.append((u*1.319+.277*lane,v))
            for ids in ((0,1,2),(0,2,3)):
                p=[points[j] for j in ids]
                t=[uv[j] for j in ids]
                m.face(p,uv=t)
                m.face(p[::-1],uv=t[::-1])
    m.export("rite_wake"+str(index),"Amber filaments at a tuning fork's tip",
             normal_map="rite_flat",finish_map="rite_dust",assembly=True)


def glint():
    """Two cool lines crossing on the edge that can meet the player's fork."""
    m=art.Mesh("rite_silver")
    for j,(length,radius) in enumerate(((.57,.097),(.249,.082),(.15,.081),(.15,.081))):
        x,y=cos(j*pi/2 if j<2 else (j-2.5)*pi/2),sin(j*pi/2 if j<2 else (j-2.5)*pi/2)
        def point(u,v):
            t=2*u-1
            w=radius*(.016+.984*(1-abs(t))**2.7)*(v-.46)*2
            return length*t*x-w*y,length*t*y+w*x,0
        strand(m,point,j,24)
    m.export("rite_glint","A silver catch on the striking edge",normal_map="rite_flat",
             finish_map="rite_dust",assembly=True)


def halo(name,colour,radius):
    """Wrap short, tapering filaments around a wrist or a passing foot."""
    mesh=art.Mesh("rite_"+colour)
    for j in range(5):
        a=j*2.399963
        span=2.16+.42*sin(a)
        def point(u,v):
            taper=sin(pi*u)**.66
            width=(.018+(.41 if j%2 else .56)*taper)*(v-.46)
            angle=a+span*u+.075*sin(tau*u+2*a)
            twist=2.8*u+a
            r=radius*(.71+.245*taper+.115*cos(tau*u+a)+width*sin(twist))
            y=radius*(.27*sin(4.5*u+a)+.43*(u-.5)+.165*sin(a)+width*cos(twist))
            return r*sin(angle),y,-r*cos(angle)
        strand(mesh,point,j,24)
    mesh.export("rite_"+name,"Five curling threads of light",normal_map="rite_flat",
                finish_map="rite_dust",assembly=True)


def release():
    """Fine wisps rise around the vacant space left by a departing voice."""
    mesh=art.Mesh("rite_carmine")
    for j in range(7):
        a=j*2.399963
        high=j%3==0
        radius=.594+.058*j
        height=1.36 if high else .79
        spread=2.304 if high else 1.94
        def point(u,v):
            angle=a+spread*u+.098*sin(9*u+a)
            width=.009+(.243 if high else .151)*sin(u*pi)**.682
            curl=sin(5.81*u+.72*j)
            r=radius*(.663+.372*sin(u*pi)+.073*curl)
            r+=cos(6.6*u+a)*width*(v-.46)
            y=height*(u-.47)+.153*curl+.253*sin(a)
            y+=(.88+.261*sin(9*u+a))*width*(v-.46)
            return r*sin(angle),y,-r*cos(angle)
        strand(mesh,point,j,36)
    mesh.export("rite_swell","Seven disintegrating trails of light",normal_map="rite_flat",
                finish_map="rite_dust",assembly=True)


def trail(name,radius,span,hostile):
    mesh=art.Mesh("rite_carmine" if hostile else "rite_amber")
    count=68 if radius<3 else 94
    def point(u,v,layer):
        taper=.019+.981*sin(pi*u)**.69
        angle=span*(1-2*u)
        r=radius*(.771+.214*sin(pi*(.048+.843*u))+.04*u)
        h=radius*(.128-.249*u+.043*sin(pi*u*2))
        w=v-.46
        if layer==0:
            # One stroke goes across the plane of the hand. A furrow
            # bends its trailing edge to skim the outside of the turn.
            q=.74 if radius<2.6 else .85
            r+=q*w*taper
            h+=.071*w+.13*w*w*taper
        else:
            # The narrow curl remains visible from the side.
            h+=(.378*w+.029*sin(7*u))*taper
            r+=(-.061+.045*w+.061*sin(4.5*u))*taper
        return r*sin(angle),h,-r*cos(angle)
    for layer in (0,1):
        across=4 if layer==0 else 2
        for i in range(count):
            for j in range(across):
                coords=[(s/count,t/across) for s,t in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
                points=[point(u,v,layer) for u,v in coords]
                tex=[(u*(1.+.32*layer)+.287*layer,v) for u,v in coords]
                # The two sides use the same diagonal even on the curled fringe.
                for ids in ((0,1,2),(0,2,3)):
                    p=[points[k] for k in ids]
                    t=[tex[k] for k in ids]
                    mesh.face(p,uv=t)
                    mesh.face(p[::-1],uv=t[::-1])
    mesh.export("rite_"+name,"Two curved strokes of glowing dust",normal_map="rite_flat",
                finish_map="rite_dust",assembly=True)
