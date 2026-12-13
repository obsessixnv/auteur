"""Generate this music box's geometry, original PCM samples and rehearsal takes."""
from pathlib import Path
from math import sin, cos, pi, exp, hypot
import base64, json, struct, random, wave

root=Path(__file__).parent.parent
parts=[]
def put(s):
    parts.append(s)
def nums(*xs):
    return " ".join(f"{x:.8g}" for x in xs)
def unit(z):
    return (24-z)/960
def xyz(x,y,z):
    return nums((x-320)*unit(z),(180-y)*unit(z),z)

# Bevels are part of the mesh, so a light edge follows the mallets as they turn.
generated={}
def mould(style,w,h,d,r,z):
    key=(style,w,h,d,r,z)
    if key in generated: return generated[key]
    name="die"+str(len(generated)+1)
    generated[key]=name
    profile=[]
    if style=="wheel":
        for i in range(12):
            for frac,radius in [(0,.83),(.2,1),(.62,1),(.82,.83)]:
                t=2*pi*(i+frac)/12
                profile.append((.5*w*radius*cos(t),.5*h*radius*sin(t)))
    elif style=="disk":
        profile=[(.5*w*cos(2*pi*i/32),.5*h*sin(2*pi*i/32)) for i in range(32)]
    elif style=="bell":
        profile=[(-.5,-.5),(.5,-.5),(.5,-.38),(.4,-.23),(.3,.27),(.17,.43),(0,.5),(-.17,.43),(-.3,.27),(-.4,-.23),(-.5,-.38)]
        profile=[(x*w,y*h) for x,y in profile]
    elif style=="oct":
        profile=[(.5*w*cos(pi/8+pi*i/4),.5*h*sin(pi/8+pi*i/4)) for i in range(8)]
    else:
        for i in range(4):
            cx=(w/2-r)*(1 if i in (0,3) else -1)
            cy=(h/2-r)*(1 if i in (0,1) else -1)
            for k in range(5):
                t=pi/2*(i+k/4)
                profile.append((cx+r*cos(t),cy+r*sin(t)))
    n=len(profile)
    pos=[];norm=[];tri=[]
    scale=unit(z)
    def vertex(x,y,dz,nx,ny,nz):
        pos.extend([scale*x,scale*y,scale*dz])
        mag=(nx*nx+ny*ny+nz*nz)**.5
        norm.extend([nx/mag,ny/mag,nz/mag])
    bevel=min(d*.35,h*.12,w*.12,1.3)
    vertex(0,0,-d/2,0,0,-1)
    for sz,depth,slope in [(bevel,-d/2,-1),(0,-d/2+bevel,0),(0,d/2-bevel,0),(bevel,d/2,1)]:
        for i,(x,y) in enumerate(profile):
            a=profile[i-1];b=profile[(i+1)%n]
            dx=b[1]-a[1];dy=a[0]-b[0];length=hypot(dx,dy)
            vertex(x*(1-2*sz/w),y*(1-2*sz/h),depth,dx/length*(.20 if slope else 1),dy/length*(.20 if slope else 1),slope)
    vertex(0,0,d/2,0,0,1)
    for i in range(n):
        a,b=i+1,(i+1)%n+1
        tri.extend([0,b,a,4*n+1,a+3*n,b+3*n])
        for ring in range(3):
            c=a+n*ring;f=b+n*ring
            tri.extend([c,f,f+n,c,f+n,c+n])
    data=struct.pack("<"+"f"*(len(pos)+len(norm))+"H"*len(tri),*pos,*norm,*tri)
    gltf={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],"nodes":[{"mesh":0}],
        "meshes":[{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1},"indices":2}]}],
        "buffers":[{"uri":"data:application/octet-stream;base64,"+base64.b64encode(data).decode(),"byteLength":len(data)}],
        "bufferViews":[{"buffer":0,"byteOffset":i,"byteLength":size} for i,size in [(0,len(pos)*4),(len(pos)*4,len(norm)*4),(len(pos)*8,2*len(tri))]],
        "accessors":[{"bufferView":0,"componentType":5126,"count":len(pos)//3,"type":"VEC3",
                     "min":[min(pos[i::3]) for i in range(3)],"max":[max(pos[i::3]) for i in range(3)]},
                     {"bufferView":1,"componentType":5126,"count":len(norm)//3,"type":"VEC3"},
                     {"bufferView":2,"componentType":5123,"count":len(tri),"type":"SCALAR"}]}
    path=root/"models"/name
    path.with_suffix(".gltf").write_text(json.dumps(gltf,separators=(',',':')))
    path.with_suffix(".recipe").write_text(f"provider fixture\nprompt Bevelled {style} for a clockwork quartet\nseed 0\nscale 1\ntriangles {len(tri)//3}\n")
    return name

auto=10
ink="0.015 0.024 0.038"
base="0.126 0.176 0.263"
enamel="0.09 0.225 0.23"
jade="0.13 0.42 0.42"
gold="1 0.61 0.15"
brass="0.66 0.32 0.072"
edge="0.68 0.325 0.083"
ivory="1 0.925 0.68"
silver="0.65 0.77 0.81"
red="1 0.065 0.06"
teal="0.10 0.96 0.76"
lanecol=["1 0.28 0.2","1 0.74 0.13","0.1 0.94 0.79","0.63 0.49 1"]
laneink=["0.26 0.078 0.082","0.25 0.16 0.05","0.026 0.21 0.185","0.142 0.105 0.267"]
def piece(x,y,w,h,z,col,style="",d=1.6,r=4,id=None,deg=0):
    global auto
    if id is None: id=auto;auto+=1
    s=unit(z)
    put(f"{id}.body static\n{id}.shape box {nums(w*s,h*s,d*s)}\n{id}.position {xyz(x,y,z)}\n{id}.colour {col}\n{id}.roughness 0.43")
    if style: put(f"{id}.model models/{mould(style,w,h,d,r,z)}.gltf")
    if deg: put(f"{id}.rotation 0 0 "+nums(sin(deg*pi/360),cos(deg*pi/360)))
    return id
def disk(x,y,w,z,col,**kw):
    return piece(x,y,w,w,z,col,"disk",**kw)
label=5000
def text(x,y,h,msg,z=1.4):
    global label
    put(f"{label}.label {msg}\n{label}.position {xyz(x,y,z)}\n{label}.size {nums(h*unit(z))}")
    label+=1

put("""# Clockwork Quartet
world.gravity 0 0 0
1.view 21.239311
1.position 0 0 24
1.target 0 0 0
value.started 0
value.playhead 0
value.curtain 0
value.phrase 1
value.bpm 100
value.hits 0
value.misses 0
value.streak 0
value.best 0
value.perfect 0
value.resolved_a 0
value.resolved_b 0
value.verdict 0
value.hold 0
value.limit 4
value.rail 208
value.switch_at 648
value.lead 2
value.slow_beat 36
value.fast_beat 24
value.slow_speed 1.4
value.fast_speed 1.85
value.radius 14""")
for i in range(4):
    put(f"value.hammer{i} 0\nvalue.light{i} 0")
for name in ["drum","wood","bell","pipe","tick","clash","bow","halt"]:
    put(f"sound.{name} audio/{name}.wav")

# Lacquer, inlaid brass strips and the master clock on the left.
piece(320,180,680,400,-1,ink)
piece(320,180,634,354,-.82,brass,"panel",r=12)
piece(320,180,629,349,-.72,enamel,"panel",r=10)
piece(100,180,181,338,-.56,edge,"panel",r=8)
piece(100,180,176,333,-.45,ink,"panel",r=7)
piece(100,43,162,51,.88,ivory,"panel",r=5)
text(100,34,17,"CLOCKWORK")
text(100,55,13,"QUARTET")
for x in [36,164]: disk(x,55,5,1.02,brass)
for x in [15,185,203,625]:
    for y in [16,344]:disk(x,y,5,-.15,gold)

# The conductor's escapement, face, cap, bow tie, and baton.
for i,(x,y,sz) in enumerate([(55,135,67),(137,119,69)]):
    piece(x,y,sz,sz,-.22,edge,"wheel",id=800+i)
    disk(x,y,sz*.68,-.13,ink)
    disk(x,y,sz*.47,-.05,brass)
piece(98,171,89,44,.03,jade,"panel",r=10)
piece(98,173,68,31,.14,enamel,"panel",r=6)
piece(98,179,6,24,.25,gold)
for xp,deg in [(88,14),(108,-14)]:
    piece(xp,167,20,13,.4,lanecol[0],"panel",r=3,deg=deg)
disk(98,167,10,.52,red)
piece(98,128,108,31,.05,brass,"panel",r=6)
piece(98,128,91,57,.2,gold,"panel",r=11,d=4)
piece(98,129,81,44,.32,base,"panel",r=10)
piece(98,129,75,38,.44,ink,"panel",r=9)
for i,x in enumerate((79,117)):
    piece(x,126,12,16,.55,teal,"panel",r=5,id=810+i)
    piece(730,126,13,4,.62,red,"panel",r=1,id=812+i)
piece(98,142,17,3,.6,ivory,"panel",r=1)
piece(98,93,54,31,.66,base,"panel",r=6)
piece(98,95,54,8,.75,lanecol[0])
piece(98,103,87,7,.82,gold,"panel",r=3)
disk(98,94,10,.87,gold)
disk(98,94,5,.95,edge)
piece(151,159,5,54,.7,ivory,"panel",r=2,id=820)
disk(151,132,7,.79,gold,id=821)
disk(151,180,18,.84,brass)
disk(151,180,11,.95,gold)
disk(45,180,18,.84,brass)
disk(45,180,11,.95,gold)
piece(100,268,163,143,.95,ivory,"panel",r=6)
text(100,212,14,"PHRASE {phrase}/2")
text(100,232,12,"{bpm} BPM")
piece(100,244,142,2,1.08,brass)
text(100,259,13,"HITS {hits}/32")
text(100,279,13,"MISSES {misses}/4")
for i in range(4):
    x=55+30*i
    disk(x,301,19,1.08,brass)
    disk(x,301,14,1.15,ink)
    disk(730,301,14,1.23,red,id=830+i)
text(100,325,10,"4 MISSES = OUT")

# Four rolls. All moving pieces use projected 640 x 360 coordinates.
piece(413,180,430,338,-.54,brass,"panel",r=8)
piece(413,180,425,333,-.44,ink,"panel",r=7)
centres=(260,362,464,566)
for i,x in enumerate(centres):
    color=lanecol[i]
    piece(x,142,98,208,-.29,laneink[i])
    piece(x,143,80,209,-.17,base)
    for dx in [-44,44]:
        piece(x+dx,138,2,170,-.05,edge)
    for y in [71,98,125,152,179]:
        for dx in [-35,35]:
            piece(x+dx,y,4,8,-.01,ink,"panel",r=1)
    piece(x,208,87,30,.02,gold,"panel",r=5)
    piece(x,208,81,24,.1,ink,"panel",r=4)
    piece(x,208,99,3,.18,"1 0.8 0.25")
    piece(730,208,81,24,.25,teal,"panel",r=4,id=840+i)
    piece(730,208,81,24,.25,red,"panel",r=4,id=850+i)
    # Three reusable slots for the moving notes in this lane.
    for j in range(3):
        n=1000+30*i+5*j
        piece(735,80,64,19,.4,color,"panel",r=6,d=3,id=n)
        piece(735,80,34,5,.51,ink,"panel",r=2,id=n+1)
        for k in [0,1]:
            disk(735,80,6,.58,ivory,id=n+2+k)
    piece(x,244,86,30,.89,brass,"panel",r=5)
    piece(x,244,82,26,1.02,color,"panel",r=4)
    text(x,244,17,"DFJK"[i])
    # Each player has its own articulated arm.
    piece(x,291,94,55,-.12,laneink[i],"panel",r=5)
    piece(x+16,284,4,35,.44,gold,"panel",r=1,id=900+3*i)
    disk(x+3,272,11,.56,ivory,id=901+3*i)
    disk(x+31,303,14,.62,brass)
    disk(x+31,303,8,.71,gold)

# Coral bass drum, amber wood blocks, mint bell, lilac pipes.
for width,z,col in [(48,.01,lanecol[0]),(41,.1,brass),(36,.18,ivory),(12,.26,edge)]:
    disk(250,289,width,z,col)
for i in range(3):
    piece(351,275+14*i,58-8*i,11,.04,lanecol[1],"panel",r=3,deg=-5)
    for s in [-1,1]:
        disk(351+s*(21-4*i),275+14*i+s*1.6,4,.14,edge)
disk(453,305,13,.02,gold)
disk(453,271,11,.03,brass)
piece(453,287,53,35,.13,lanecol[2],"bell",d=3)
piece(453,302,54,6,.26,gold,"panel",r=2)
for i in range(4):
    x=532+i*15;y=266+i*5
    piece(x,(y+309)/2,11,309-y,.01,lanecol[3],"panel",r=3)
    piece(x,y+3,13,6,.12,silver)
    piece(x,y+11,7,3,.15,ink)
piece(555,309,62,6,.23,brass,"panel",r=2)
piece(413,27,415,31,1.03,ivory,"panel",r=4)
text(413,27,14,"TAP ON THE GOLD LINE")
for x in [226,600]:
    disk(x,27,12,1.12,brass)
    disk(x,27,6,1.24,gold)
piece(413,335,414,31,.85,brass,"panel",r=5)
put("world.complete")
(root/"game.world").write_text("\n".join(parts)+"\n")
(root/"play.keys").write_text("d drum\nf wood\nj bell\nk pipe\nspace conduct\n")

# Short additive percussion voices, each in a different register.
rand=random.Random(47)
def sample(name,duration,fn):
    rate=24000
    with wave.open(str(root/"audio"/(name+".wav")),"wb") as track:
        track.setparams((1,2,rate,0,"NONE","not compressed"))
        raw=bytearray()
        for i in range(int(duration*rate)):
            t=i/rate
            v=fn(t,rand.uniform(-1,1))*min(1,t*1200,(duration-t)*55)
            raw.extend(struct.pack("<h",int(max(-1,min(1,v))*26000)))
        track.writeframes(raw)
def note(hz,t):
    return sin(2*pi*hz*t)
sample("drum",.54,lambda t,n:.80*exp(-9*t)*sin(2*pi*(82.4*t+2.25*(1-exp(-38*t))))+.3*n*exp(-92*t))
sample("wood",.28,lambda t,n:.57*exp(-21*t)*note(329.63,t)+.28*exp(-34*t)*note(921,t)+.24*n*exp(-100*t))
sample("bell",.87,lambda t,n:.37*exp(-4*t)*note(493.88,t)+.20*exp(-5*t)*note(992,t)+.21*exp(-8*t)*note(1342,t)+.1*n*exp(-100*t))
sample("pipe",.49,lambda t,n:min(1,70*t)*exp(-6*t)*(.52*note(659.25,t)+.16*note(1318.5,t)+.11*note(1977.75,t)+.055*n))
sample("tick",.08,lambda t,n:exp(-64*t)*(.14*note(1270,t)+.085*n))
sample("clash",.28,lambda t,n:.36*exp(-15*t)*(n+note(134,t)+.4*note(151,t)))
def fanfare(t,notes):
    return sum(.24*exp(-5*(t-k*.088))*(note(hz,t-k*.088)+.26*note(2*hz,t-k*.088)) for k,hz in enumerate(notes) if t>=k*.088)
sample("bow",1.3,lambda t,n:fanfare(t,[329.63,415.3,493.88,659.25,987.76]))
sample("halt",.96,lambda t,n:fanfare(t,[246.94,233.08,220,110]))

# The second take keeps the first tempo at the change and falls behind.
phrase_a=[(0,0),(1,1),(2,2),(3,3),(4,0),(5,1),(6,2),(6.5,1),(8,0),(9,2),(10,3),(11,2),(12,0),(13,1),(14,2),(15,3)]
phrase_b=[(0,0),(1,1),(2,2),(3,3),(4,0),(5,2),(5.5,1),(6,3),(8,0),(8.5,1),(9,2),(10,3),(12,2),(13,1),(14,3),(15,0)]
for victory in [True,False]:
    actions=["drum","wood","bell","pipe"]
    initial=120
    events=[(initial,"+conduct"),(initial+5,"-conduct")]
    for phrase,offset,beat in [(phrase_a,72,36),(phrase_b,696,24 if victory else 36)]:
        for j,(at,lane) in enumerate(phrase):
            if not victory and phrase is phrase_b and j>=3:break
            jitter=[0,2,-3,1,6,-2,0,1,-1,4,0,-1,-5,1,0,1][j]
            when=int(initial+offset+beat*at+jitter)
            events.extend([(when,"+"+actions[lane]),(when+5,"-"+actions[lane])])
    (root/("win.log" if victory else "lose.log")).write_text("".join(f"{time} 1 {key}\n" for time,key in sorted(events)))
print("Generated",auto-10,"fixed parts and",len(generated),"dies")
