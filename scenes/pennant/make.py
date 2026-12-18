"""A wind-driven skinned pennant. All inputs are generated offline."""
from base64 import b64encode
from math import atan2, cos, exp, floor, hypot, sin, sqrt, tau
from pathlib import Path
from random import Random
import json
import shutil
import struct
import sys
import zlib


def png(path, width, height, rgb):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data))
    scan = b"".join(b"\0"+row for row in rgb)
    assert len(scan) == height*(1+3*width)
    data = struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", data)
                     + chunk(b"IDAT", zlib.compress(scan, 4)) + chunk(b"IEND", b""))


def byte(a):
    return min(255, max(0, round(a)))


def horizon(out):
    """Fractal cloud banks and a line of distant headlands in the dusk."""
    w, h = 1536, 560
    random = Random(82).random
    noise = [random()-.5 for _ in range(1024*1024)]

    def field(x, y):
        i, j = floor(x), floor(y)
        a, b = x-i, y-j
        a, b = a*a*(3-2*a), b*b*(3-2*b)
        i, j = (i&1023)+((j&1023)<<10), ((i+1)&1023)+((j&1023)<<10)
        return (1-b)*((1-a)*noise[i]+a*noise[j])+b*(
            (1-a)*noise[(i+1024)&1048575]+a*noise[(j+1024)&1048575])

    rows = []
    ridges = [[sum(19*.58**k*field((x+231*z)*2**k/78,12.5*z) for k in range(7))
               for x in range(w)] for z in range(3)]
    for j in range(h):
        row = bytearray()
        y = h*.54-j
        for i in range(w):
            x = i-w*.37
            u,v = i/184, y/92
            bank = field(u+12,v+3)*1.25+.49*field(u*2.7, v*3)+.21*field(v*5, u*4.3)
            for f,m in [(9,.16),(18,.085),(36,.042),(72,.021),(144,.011)]:
                bank += m*field(f*(u+.3*bank),f*(v+.44*bank))
            beam = exp(-hypot(x,y-38)/153)
            line = exp(-abs(y)/85)
            gap = max(0,min(1,.32+bank*1.6+.65*line))
            light = (.4+gap*.6)*beam
            floor_light = gap*line
            c = [24+41*gap+120*floor_light+166*light,
                 33+54*gap+103*floor_light+111*light,
                 48+69*gap+88*floor_light+58*light]
            for z in range(3):
                height = (1+sin(.019*i+1.6*z))*(13-2*z)+ridges[z][i]-4*z
                if y < height:
                    c = [60-15*z+97*light,80-18*z+62*light,101-20*z+47*light]
            if y < 0:
                broken=field(x/28,y*1.4)+field(x/7,y*2.8)
                sheen = max(0,1.3-abs(x)/(77-.5*y))*max(0,broken+.36)
                c = [21+154*sheen+7*broken,39+106*sheen+10*broken,50+71*sheen+13*broken]
            row.extend(byte(ch) for ch in c)
        rows.append(row)
    png(out/"sound.png",w,h,rows)


def embroider(out):
    """Raised gold thread over uneven madder silk. A ring of twelve rays
    around a diving tern. All three textures use the same pattern."""
    w, h = 896, 640
    maps = [[], [], []]
    for j in range(h):
        rows = [bytearray() for _ in maps]
        for i in range(w):
            u, v = (i+.5)/w, (j+.5)/h
            x, y = (u-.421)*1.4, .5-v
            r = hypot(x,y)
            a = atan2(y,x)
            edge = min(1.4*min(u,1-u),v,1-v)
            ring = abs(r-.294)
            rays = abs(cos(6*a))
            wing = abs(x)
            tern = (.02 < wing < .244 and
                    .18-2.7*(wing-.273)**2-.07*(1-wing/.244) < y < .205-2.3*(wing-.29)**2)
            tail = (-.218 < y < .055 and abs(x) < .024-.079*y and
                    y > -.1 - 3.4*abs(x))
            crown = (-.055 < x < .026 and abs(y-.068) < .016+.29*(x+.035))
            crest = (tern or tail or crown or ring < .009 or abs(r-.276)<.0025
                     or (.303 < r < .32+.072*rays**16 and rays > .965)
                     or (.309 < r < .326 and abs(sin(30*a)) > .90))
            braid = (.022 < edge < .035 or .052 < edge < .056
                     or (.035 < edge < .049 and sin((x+y)*265) > .3))
            stitch = .065 < edge < .067 and sin(tau*57*(x+y)) > 0
            gold = crest or braid or stitch
            noise = sin(i*133.145+j*16.671)*4111
            grain = noise-floor(noise)-.5
            ripple = sin(17*x+2*sin(12*y)) + .4*sin(46*x-15*y)
            thread = sin(1.83*(i+(.74 if gold else -.3)*j))
            hem = exp(-30*edge)
            light = 1+.08*thread+.08*ripple+.22*grain-.33*hem
            base = (238,177,71) if gold else (139,18,29)
            rows[0].extend(byte(c*light) for c in base)
            # Fine, oblique threads in tangent space. Rebuild positive Z.
            nx = .131*thread+.12*grain
            ny = .12*sin(j*2.7+.3*i)+.14*grain
            if ring < .012:
                nx += .37*x/.294*sin((r-.294)*210)
                ny += .37*y/.294*sin((r-.294)*210)
            rows[1].extend(byte(127.5+127.5*c) for c in (nx,ny,sqrt(1-nx*nx-ny*ny)))
            rows[2].extend((0,byte((77 if gold else 167)+21*grain+10*thread),175 if gold else 0))
        for table,row in zip(maps,rows):
            table.append(row)
    for name,pixels in zip(("silk","weave","finish"),maps):
        png(out/(name+".png"), w, h, pixels)


def write_flag(out):
    # Joint order runs left to right, then bottom to top. Pivots sit at
    # 40 cm intervals and the cloth lies on the XY plane facing +Z.
    pivots = [(i*.4-1.4, j*.4+1, 0.) for j in range(6) for i in range(8)]
    p, normals, uv, bones, amounts, faces = [], [], [], [], [], []
    w,h = 98,70
    for j in range(h+1):
        for i in range(w+1):
            u,v = i/w,j/h
            notch = .38*(1-abs(2*v-1))**2 + .049*abs(sin(j*2.156))**18
            x = 2.8*u - notch*u**6
            y = 2*v
            wave = 7*y+sin(5*x)
            z = .021*sin(wave)*sin(x*4)
            dx = .105*cos(wave)*cos(x*5)*sin(x*4)+.084*sin(wave)*cos(x*4)
            dy = .147*cos(wave)*sin(x*4)
            length = hypot(1,dx,dy)
            p.append((x-1.4, y+1, z))
            normals.append((-dx/length,-dy/length,1/length))
            uv.append((u,1-v))
            a,b = min(6,int(x/.4)), min(4,int(y/.4))
            f,g = x/.4-a, y/.4-b
            k = 8*b+a
            bones.append((k,k+1,k+8,k+9))
            amounts.append(((1-f)*(1-g),f*(1-g),(1-f)*g,f*g))
            if i and j:
                k=len(p)-1
                faces.extend((k-w-2,k-w-1,k,k-w-2,k,k-1))
    inverse = [(1,0,0,0, 0,1,0,0, 0,0,1,0, -x,-y,-z,1) for x,y,z in pivots]
    views, accessors, data = [],[],bytearray()

    def pack(rows,kind,component=5126):
        while len(data)%4:
            data.append(0)
        code = {5123:"H",5126:"f"}[component]
        chunk = b"".join(struct.pack("<"+code*len(row),*row) for row in rows)
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(chunk)))
        accessors.append(dict(bufferView=len(views)-1,componentType=component,count=len(rows),type=kind))
        data.extend(chunk)
        return len(accessors)-1

    attrs=dict(POSITION=pack(p,"VEC3"), NORMAL=pack(normals,"VEC3"), TEXCOORD_0=pack(uv,"VEC2"),
               JOINTS_0=pack(bones,"VEC4",5123), WEIGHTS_0=pack(amounts,"VEC4"))
    accessors[0].update(min=list(map(min,zip(*p))),max=list(map(max,zip(*p))))
    primitive=dict(attributes=attrs, material=0, indices=pack([(i,) for i in faces],"SCALAR",5123))
    count=len(pivots)
    skeleton=dict(skeleton=0,joints=list(range(count)),inverseBindMatrices=pack(inverse,"MAT4"))
    nodes=[dict(translation=pivots[0],children=list(range(1,count)))]
    for point in pivots[1:]:
        nodes.append(dict(translation=[v-b for v,b in zip(point,pivots[0])]))
    nodes.append(dict(mesh=0,skin=0))
    pbr=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=2))
    material=dict(pbrMetallicRoughness=pbr,normalTexture=dict(index=1))
    doc=dict(asset=dict(version="2.0"),scene=0,scenes=[dict(nodes=[0,count])],nodes=nodes,
             skins=[skeleton],meshes=[dict(primitives=[primitive])],materials=[material],
             textures=[dict(source=i) for i in range(3)],
             images=[dict(uri=name+".png") for name in ("silk","weave","finish")],
             buffers=[dict(uri="data:application/octet-stream;base64,"+b64encode(data).decode(),
                           byteLength=len(data))],bufferViews=views,accessors=accessors)
    (out/"tern.gltf").write_text(json.dumps(doc,separators=(",",":"))+"\n")
    (out/"tern.recipe").write_text(
        "provider fixture\nprompt Gold thread tern pennant in red silk\nseed 412\n"
        "scale 1\ntriangles 14000\ncost 0\n")
    return pivots


def make(out):
    out.mkdir()
    pivots=write_flag(out)
    embroider(out)
    horizon(out)
    (out/"rules").mkdir()
    shutil.copyfile(Path(__file__).with_name("wind.ts"),out/"rules"/"wind.ts")
    rows = [
        "world.horizon sound.png 180 .54 0",
        "world.sun -.82 .47 .36 1 .82 .56 9600", "world.ambient .45 .64 1 410",
        "world.skylight 1.56", "world.fog .52 .64 .73 .013",
        "world.weather rain .12 4.2 -.3",
        "world.grade ev chroma", "value.ev 0", "value.chroma 1", "value.stretch 0",
        "1.view 34", "1.position 1.24 1.57 6.72", "1.target -.1 2.08 0",
        "2.body static", "2.shape capsule .048 4.1", "2.collision off",
        "2.position -1.455 1.16 0", "2.colour .19 .113 .059", "2.roughness .29",
        "3.body static", "3.shape ball .103", "3.collision off",
        "3.position -1.455 3.24 0", "3.colour .94 .64 .27", "3.roughness .2",
        "10.deform tern.gltf "+" ".join(str(i) for i in range(11,58)),
    ]
    for ring in range(6):
        i=60+ring
        rows.extend([f"{i}.body static",f"{i}.shape capsule .018 .1",f"{i}.collision off",
                     f"{i}.rotation 0 0 .70710678 .70710678",f"{i}.position -1.431 {1+.4*ring:.1f} .045",
                     f"{i}.colour .69 .48 .24",f"{i}.roughness .25"])
    # Brass collars and taut rigging below the finial.
    for i, (height, radius) in enumerate(((3.085,.067),(3.134,.072),(.929,.074),(.884,.081)),70):
        rows.extend([f"{i}.body static",f"{i}.shape box {2*radius} .031 {2*radius}",
                     f"{i}.rotation 0 .3428978 0 .9393727",f"{i}.collision off",
                     f"{i}.position -1.455 {height} 0",f"{i}.colour .71 .48 .23",f"{i}.roughness .26"])
    for i,(dx,dz) in enumerate(((-2.51,.64),(-3.64,-.97),(3.07,-5.7)),80):
        length=hypot(dx,4.78,dz)
        # Turn local +Y toward the top of the stay.
        n=hypot(dx,dz,length+4.78)
        rows.extend([f"{i}.body static",f"{i}.shape capsule .009 {length:.7f}",f"{i}.collision off",
                     f"{i}.rotation {-dz/n:.8f} 0 {dx/n:.8f} {(length+4.78)/n:.8f}",
                     f"{i}.position {-1.455+dx/2:.6f} .74 {dz/2:.6f}",f"{i}.colour .085 .06 .047"])
    for i,coords in enumerate(pivots,10):
        rows.extend([f"{i}.body static",f"{i}.shape ball .018",f"{i}.collision off",
                     f"{i}.position "+" ".join(f"{n:.6f}" for n in coords)])
        if (i-10)%8:
            rows.extend(f"value.p{key}{i} {v:.6f}" for key,v in zip("xyz",coords))
    (out/"game.world").write_text("\n".join(rows)+"\nworld.complete\n")


if __name__=="__main__":
    make(Path(sys.argv[1]))
