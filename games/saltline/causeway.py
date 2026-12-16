"""Surveyed bridge deck with salt stains, expansion joints and galvanized rails."""
from math import atan2, cos, hypot, sin, tau
from random import Random

import route
from workshop import Part, art, shift


DASH_LENGTH, HALF_STRIPE = 4.1, .25


def asphalt():
    # A twelve-metre repeat in the direction of travel. Keep the paint,
    # standing water, coarse aggregate and worn tyre tracks in registration.
    rng=Random(471)
    width,height=768,576
    colour,relief,finish=[],[],[]
    for j in range(height):
        row,bump,wear=bytearray(),bytearray(),bytearray()
        s=12*(1-(j+.5)/height)
        v=tau*s/12
        for i in range(width):
            x=16*((i+.5)/width-.5)
            u=tau*(x/16+.5)
            across=abs(x)
            tracks=abs(abs(across-2.16)-.94)
            grain=rng.uniform(-1,1)
            chip=grain**5
            hair=sin(9*u+3*v)+sin(17*u-7*v)+sin(29*u+9*v)
            cloud=sin(5*u+.8*hair+v)+.8*sin(7*u+3*v)+.4*sin(14*u-5*v+hair)
            puddle=max(0.,min(1.,(.94*cloud+.36*hair+.21*grain-.7)*3.2))
            tire=max(0.,1-tracks*3.1)
            light=round(4*hair+5*cloud+12*grain+23*chip-10*tire-12*puddle)
            rim=abs(across-4.45)
            # Grit in the lane paint and its dark primer breaks up the
            # sun's reflection. Leave the wheel tracks and puddles glossy.
            stripe=across<HALF_STRIPE and s%6<DASH_LENGTH
            paint=stripe or rim<.146
            if across>5.04:
                rgb=(85,85,81)
                rough=142
            elif paint:
                rgb=(40,41,40)
                rough=225
                if grain+.128*hair>-.823:
                    if stripe and .06<across<.218:
                        rgb=(241,171,54)
                    elif rim<.097:
                        rgb=(225,223,202)
                light=round(light*.63+8*grain)
                puddle*=.18
            elif s%6<.082 or abs(across-5.04)<.032:
                rgb=(20,21,23)
                rough=105
            else:
                rgb=(62,63,64)
                rough=112
            if across>4.75 and (x*2.7+s)%1.5<.114:
                light-=14
            row.extend(max(3,min(250,n+light)) for n in rgb)
            n=1-.91*puddle
            bump.extend((128+round(n*(15*chip+4*grain)),
                         128+round(n*rng.uniform(-13,13)),252))
            wear.extend((0,max(34,min(248,round(rough+20*grain-53*puddle-12*tire))),19))
        colour.append(row)
        relief.append(bump)
        finish.append(wear)
    art.png("asphalt",width,height,colour)
    art.png("aggregate",width,height,relief)
    art.png("rain",width,height,finish)


def section(s):
    dx=(route.centre(s+.02)-route.centre(s-.02))/.04
    width=11+5*route.blend(s,164,196)
    return art.unit((1,0,dx)),width*.5


def paint_deck(mesh,top,a,b):
    # A thin stripe seen along its length gets filtered into the road's
    # reflection. Cut the dashes into the surface, and sample the gritty
    # paint at a shorter repeat so it retains contrast at shallow angles.
    ha,hb=section(a)[1],section(b)[1]
    def row(s):
        t=(s-a)/(b-a)
        edge=ha+(hb-ha)*t
        # The two original deck triangles meet along the 0--2 diagonal.
        origin=art.lerp(top[0],top[2],t)
        axis=(ha+hb)*t-ha
        cells=[]
        for x in (-edge,-HALF_STRIPE,HALF_STRIPE,edge):
            tangent=art.sub(top[1],top[0]) if x>axis else art.sub(top[2],top[3])
            scale=2*(ha if x>axis else hb)
            point=shift(origin,(tangent,(x-axis)/scale))
            cells.append((point,.5+x/16))
        return cells
    cuts={a,(a+b)*.5,b}
    for start in range(a-a%6,b,6):
        cuts.update(s for s in (start,start+DASH_LENGTH) if a<s<b)
    ordered=sorted(cuts)
    for lo,hi in zip(ordered,ordered[1:]):
        front,back=row(lo),row(hi)
        for i in range(3):
            s,t=lo,hi
            if i==1 and (lo+hi)*.5%6<DASH_LENGTH:
                s=.39+(lo%6)*.24
                t=s+.24*(hi-lo)
            corners=[front[i],front[i+1],back[i+1],back[i]]
            mesh.face([p for p,u in corners],uv=[(u,1-v/12) for (_,u),v in zip(corners,(s,s,t,t))])


def deck(name,a,b,mid,cross,normal):
    # Connect the exact surveyed end sections without overlap between
    # adjacent visual slabs. Each collider keeps its own full contact area.
    origin=route.offset(mid,normal,-.27)
    axes=(cross,normal,art.cross(cross,normal))
    def local(p):
        return tuple(sum((v-u)*d for v,u,d in zip(p,origin,axis)) for axis in axes)
    mesh=art.Mesh("asphalt")
    top,uv=[],[]
    for s,side in [(a,-1),(a,1),(b,1),(b,-1)]:
        across,half=section(s)
        top.append(local(route.offset(route.station(s),across,side*half)))
        uv.append((.5+side*half/16,1-s/12))
    foot=[art.sub(p,(0,.54,0)) for p in top]
    if 0<=a<195:
        paint_deck(mesh,top,a,b)
    else:
        mesh.face(top,uv=uv)
    mesh.face(foot[::-1],uv=uv[::-1])
    for k in range(4):
        mesh.face([top[k],top[k-1],foot[k-1],foot[k]],
                  uv=[(.022,0),(.09,0),(.09,1),(.022,1)])
    mesh.export(name,"Weathered bridge asphalt with painted lanes and rain-polished ruts",
                normal_map="aggregate",finish_map="rain")


def guard(name,length):
    m=Part()
    m.box((0,-.40,0),(.38,.25,length),"concrete")
    m.box((0,-.289,0),(.402,.056,length),"zinc")
    m.box((0,.091,0),(.199,.26,length),"zinc")
    for x in (-.11,.11):
        for y in (.018,.16):
            m.box((x,y,0),(.07,.078,length),"alum")
        m.box((x,-.379,0),(.203,.051,length),"yellow")
    m.pipe((0,.446,-length/2),(0,.446,length/2),.042,"alum",8)
    n=round(length/2)
    for i in range(n):
        z=length*((i+.5)/n-.5)
        m.box((0,-.023,z),(.14,.94,.13),"zinc")
        m.box((0,-.237,z),(.237,.093,.267),"frame")
        m.box((0,.416,z),(.17,.178,.177),"dark")
        for sign in (-1,1):
            m.box((.09*sign,.421,z),(.026,.11,.14),"lamp" if i==0 else "ceramic")
            m.box((.157*sign,.097,z),(.036,.065,.066),"edge")
    m.export(name,"Folded steel traffic barrier on a concrete shoe, road studs and a tubular hand rail")


def pier():
    m=Part()
    for x in (-3.82,3.82):
        m.box((x,-5.7,0),(1.2,9.3,1.8),"stone")
        m.box((x,-3.14,0),(1.28,3.7,1.885),"concrete")
        m.box((x,-1.62,0),(1.39,.14,1.981),"dark")
        m.box((x,-4.75,0),(1.35,.17,2.025),"zinc")
        for z in (-.7,.7):
            m.span((x,-3.37,z),(x*.4,-1.24,z),.38,.54,"stone")
    m.box((0,-1.26,0),(10.9,.61,2.04),"concrete")
    for i in range(-2,3):
        m.box((i*2.1,-.77,0),(.61,.71,1.27),"stone")
    m.export("bent","Salt stained concrete bridge piers with splayed shoulders")


def foil(m,points,thickness,mat):
    # Mitre adjoining strokes so every chevron has a single sharp tip.
    z=.103
    normals=[]
    for (x,y),(u,v) in zip(points,points[1:]):
        scale=1/hypot(u-x,v-y)
        normals.append(((v-y)*scale,(x-u)*scale))
    previous=None
    for (x,y),a,b in zip(points,normals[:1]+normals,normals+normals[-1:]):
        w=.5*thickness/(1+a[0]*b[0]+a[1]*b[1])
        dx,dy=(a[0]+b[0])*w,(a[1]+b[1])*w
        edge=((x+dx,y+dy,z),(x-dx,y-dy,z))
        if previous:
            m.face([previous[0],edge[0],edge[1],previous[1]],mat)
        previous=edge


def gap_plate(m):
    # A traffic stencil in metres cut into reflective foil.
    m.box((0,1.748,.087),(1.095,.546,.021),"lamp")
    for path in [
        [(-.254,1.832),(-.254,1.88),(-.304,1.923),(-.393,1.923),(-.457,1.868),(-.457,1.621),
         (-.407,1.57),(-.293,1.57),(-.254,1.617),(-.254,1.71),(-.351,1.71)],
        [(-.126,1.532),(-.028,1.921),(.028,1.921),(.126,1.532)],
        [(-.077,1.679),(.077,1.679)],
        [(.237,1.535),(.237,1.922),(.389,1.922),(.447,1.876),(.447,1.781),(.401,1.725),(.245,1.725)],
    ]:
        foil(m,path,.071,"dark")
    for path in [
        [(-.133,.944),(-.133,1.31),(-.206,1.31),(-.401,1.06),(-.035,1.06)],
        [(.07,.944),(.07,1.19),(.201,1.19),(.237,1.157),(.237,.944)],
        [(.237,1.157),(.288,1.19),(.369,1.19),(.412,1.148),(.412,.944)],
    ]:
        foil(m,path,.073,"lamp")


def marker(name,direction,landing=False):
    m=Part()
    m.box((0,.49,0),(.096,.98,.096),"zinc")
    m.box((0,1.46,0),(1.22,1.27,.1),"edge")
    m.box((0,1.46,.06),(1.149,1.199,.045),"frame")
    if landing:
        for x,mat in ((-.454,"head"),(-.026,"lamp")):
            foil(m,[(x*direction,1.025),((x+.406)*direction,1.46),(x*direction,1.895)],.131,mat)
        m.box((0,.445,0),(.282,.825,.151),"tire")
        for y in (.178,.437,.696):
            m.box((0,y,.079),(.264,.128,.045),"head")
    elif direction:
        foil(m,[(-.304*direction,.964),(.248*direction,1.46),(-.304*direction,1.956)],.151,"lamp")
    else:
        gap_plate(m)
    for x in (-.526,.526):
        for y in (.918,1.995):
            m.pipe((x,y,.081),(x,y,.119),.022,"zinc",6)
    m.box((0,2.18,0),(.33,.145,.213),"frame")
    m.pipe((0,2.25,0),(0,2.44,0),.116,"lamp",12,tip=.088)
    for x in (-.105,.105):
        m.span((x,2.211,.064),(x,2.432,.064),.02,.024,"frame")
    m.box((0,2.426,0),(.231,.027,.221),"frame")
    m.export(name,"Reflective warning board with a caged amber beacon")


def termini(lines):
    # The road has low physical end stops. Place the panels on their
    # actual faces, including the submerged end of the launch ramp.
    for ident,width,height,name in [(295,16,1.4,"sill"),(296,11,1,"shut")]:
        m=Part()
        count=round(width/2)
        for i in range(count):
            w=width/count
            x=w*(i+.5)-width/2
            m.box((x,-.06,0),(w-.015,height-.12,.6),"concrete")
            m.box((x,.5*height-.079,0),(w-.025,.158,.49),"stone")
            m.box((x,.5*height-.33,-.31),(w-.073,.244,.04),"tire")
            for j in range(5):
                x0=x+(j-2)*(w-.18)/5
                m.span((x0-.072,.5*height-.424,-.34),(x0+.072,.5*height-.23,-.34),.018,.162,"yellow")
            for sign in (-1,1):
                m.box((x+sign*(.5*w-.162),-.284,-.312),(.152,.136,.03),"frame")
            if i%2==1 or i==0:
                m.box((x,.5*height,-.06),(.28,.071,.168),"pad")
                m.box((x,.5*height+.056,-.06),(.145,.084,.085),"tail")
        m.export(name,"Weathered end stop with reflective black and amber plates")
        lines.extend([f"{ident}.model models/{name}.gltf",f"{ident}.emission 1.8 .88 .65 mask"])


def staging(lines,body):
    m=Part()
    # Local +Z faces the driver. This length of deck is flat, from
    # station 195 to the top of the ramp at 213.
    for sign in (-1,1):
        m.box((sign*3.13,.009,-.34),(.129,.012,8.517),"yellow")
        for z in (-4.6,3.89):
            m.box((sign*2.18,.012,z),(2.018,.013,.224),"stripe")
        for z in (-4.10,-3.22,-2.34,-1.46,-.58,.30,1.18,2.06,2.94):
            m.span((sign*3.28,.013,z+.362),(sign*4.15,.013,z-.36),.245,.013,"yellow")
        # Broad keep-clear bars on both sides of the break in the ramp.
        for i in range(5):
            m.span((sign*(4.85+.568*i),.012,-7.75),
                   (sign*(4.54+.568*i),.012,-7.09),.204,.014,"stripe")
        for i in range(3):
            m.box((sign*(1.9+i*.35),.016,-5.27),(.207,.018,.235),"yellow")
        for z in (-3.88,-1.45,.98,3.41):
            m.box((sign*5.87,.018,z),(1.05,.024,.72),"pad")
            for j in range(5):
                m.box((sign*5.87,.034,z+j*.119-.238),(.94,.017,.041),"zinc")
        for i in range(5):
            m.box((sign*7.61,.14,-6.12+i*3.4),(.676,.28,2.88),"concrete")
            m.box((sign*7.61,.259,-6.12+i*3.4),(.616,.05,2.92),
                  "yellow" if i%2==0 else "frame")
    # Stencilled letters on the asphalt at station 199.
    letters=[
        (31,16,16,31,1,1,31),(31,4,4,4,4,4,4),
        (14,17,17,17,17,17,14),(30,17,17,30,16,16,16)]
    for k,glyph in enumerate(letters):
        for j,row in enumerate(glyph):
            for i in range(5):
                if row & (16>>i):
                    m.box(((k*6+i-11)*.178,.014,5.99+(j-3)*.361),(.174,.012,.357),"stripe")
    m.export("stand","Winch box and dry road markers on the flat approach to the slipway")
    body(560,(16,.03,17.92),(0,route.height(205),-205))
    lines.extend(["560.collision off","560.model models/stand.gltf"])
    # Short reflectors show depth from the driver's side of the ramp.
    post=Part()
    post.pipe((0,-.52,0),(0,.44,0),.116,"yellow",12,tip=.091)
    post.pipe((0,-.12,0),(0,.042,0),.113,"frame",12)
    post.pipe((0,.176,0),(0,.3,0),.109,"stripe",12)
    post.pipe((0,.433,0),(0,.504,0),.12,"pad",12)
    post.pipe((0,.501,0),(0,.592,0),.087,"lamp",12,tip=.058)
    post.box((0,-.456,0),(.277,.142,.27),"frame")
    post.export("bollard","Amber slip markers with reflective bands")
    for i,s in enumerate((197,205,212.7,218.8,224.9,231)):
        for sign in (-1,1):
            ident=561+i*2+(sign==1)
            y=route.height(s)+(.79 if s<213 else .52)
            body(ident,(.254,1.11,.254),(sign*7.58,y,-s))
            lines.extend([f"{ident}.model models/bollard.gltf",f"{ident}.emission 3 2 .8 mask"])


def fracture(lines,body):
    # Torn edge of the deck leaves the actual gap unobstructed.
    rng=Random(311)
    for k,s in enumerate((84,88)):
        m=Part()
        x=-5.4
        while x<5.4:
            width=rng.uniform(.25,.68)
            a=x+width*.5
            m.box((a,rng.uniform(-.42,-.22),rng.uniform(-.12,-.06)),
                  (width,.26,rng.uniform(.114,.27)),rng.choice(("concrete","stone","zinc")))
            m.pipe((a,-.27,.09),(a+.07,rng.uniform(-.64,-.14),rng.uniform(-.69,-.32)),.032,"rust",7)
            x+=width
        # A gritty black bed under the amber takeoff and ivory landing tape.
        for sign in (-1,1):
            m.box((sign*2.85,.005,.5),(4.34,.006,.96),"tire")
            for i in range(6):
                x=.88+.632*i
                m.span((sign*(x+.44),.014,.92),(sign*x,.014,.205),.238,.01,
                       "head" if k else "lamp")
            for i in range(3):
                x=sign*(.39+2.18*i)
                m.box((x,.01,.095),(.206,.012,.111),"frame")
                m.box((x,.017,.089),(.147,.004,.064),"head")
        name="fracture"+str(k)
        m.export(name,"Exposed aggregate and torn steel beneath a severed roadway")
        across,_=section(s)
        a=atan2(-across[2],across[0])
        if k:
            a+=tau*.5
        body(575+k,(11,.45,.6),route.station(s),(0,sin(.5*a),0,cos(.5*a)))
        lines.extend([f"{575+k}.collision off",f"{575+k}.model models/{name}.gltf",
                      f"{575+k}.emission .91 .53 .12 mask"])


def build(lines,body):
    asphalt()
    termini(lines)
    staging(lines,body)
    fracture(lines,body)
    pier()
    marker("right",1)
    marker("left",-1)
    marker("gap",0)
    marker("landright",1,True)
    marker("landleft",-1,True)
    rails={}
    for index,(a,b,mid,cross,normal,q,width,length) in enumerate(route.surveys()):
        key=f"slab{index:02}"
        deck(key,a,b,mid,cross,normal)
        lines.append(f"{100+index}.model models/{key}.gltf")
        if a>=195:
            continue
        size=round((length+.11)*4)/4
        if size not in rails:
            name=f"rail{len(rails)}"
            guard(name,size)
            rails[size]=name
        for sign in (-1,1):
            if 72<=a<100 and sign>0:
                continue
            ident=200+index*2+(sign==1)
            lines.extend([f"{ident}.model models/{rails[size]}.gltf",
                          f"{ident}.emission 1.7 1.5 .91 mask"])
        if index%2==0 or a==88:
            key=500+index
            body(key,(10.9,10,2),mid,q)
            lines.extend([f"{key}.collision off",f"{key}.model models/bent.gltf"])
    for j,s in enumerate((55,67,78,91)):
        across,half=section(s)
        for side in (-1,1):
            key=550+j*2+(side==1)
            target="right" if side<0 else "left"
            if s==78:
                target="gap"
            elif s==91:
                target="land"+target
            body(key,(1.2,2,.2),route.offset(route.station(s),across,side*(half-.17)))
            lines.extend([f"{key}.collision off",f"{key}.model models/{target}.gltf",
                          f"{key}.emission 2.8 2.3 1 mask"])
