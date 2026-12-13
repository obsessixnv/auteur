"""Small turned parts for the tabletop, axis through the middle of each part."""
from math import *
import struct, base64, json
from pathlib import Path
def turned(name, profile, prompt, axis='z', sides=40):
    p=[]; n=[]; ids=[]
    for i,(r,h) in enumerate(profile):
        for j in range(sides):
            a=2*pi*j/sides
            rad=cos(a),sin(a)
            def vec(r,h):
                return [r*rad[0],r*rad[1],h] if axis=='z' else [r*rad[0],h,-r*rad[1]]
            p+=vec(r,h)
            r1,z1=profile[max(0,i-1)];r2,z2=profile[min(len(profile)-1,i+1)]
            norm=hypot(z2-z1,r2-r1)
            n+=vec((z2-z1)/norm,(r1-r2)/norm)
            if i:
                a=(i-1)*sides+j;b=(i-1)*sides+(j+1)%sides
                if profile[i-1][0]>0: ids += [a,b,a+sides]
                if r>0: ids += [a+sides,b,b+sides]
    data=b''; views=[]; ac=[]
    for idx,arr in enumerate((p,n,ids)):
        typ='H' if idx==2 else 'f'
        raw=struct.pack('<'+str(len(arr))+typ,*arr)
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw),target=34963 if idx==2 else 34962))
        data+=raw
        a=dict(bufferView=idx,componentType=5123 if idx==2 else 5126,count=len(arr) if idx==2 else len(arr)//3,type='SCALAR' if idx==2 else 'VEC3')
        if idx==0:
            a['min']=[min(p[i::3]) for i in range(3)];a['max']=[max(p[i::3]) for i in range(3)]
        ac.append(a)
    scale=max(a-b for a,b in zip(ac[0]['max'],ac[0]['min']))
    o=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes={'POSITION':0,'NORMAL':1},indices=2)])],accessors=ac,bufferViews=views,buffers=[dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+base64.b64encode(data).decode())])
    Path(name+'.gltf').write_text(json.dumps(o,separators=(',',':')))
    Path(name+'.recipe').write_text('provider fixture\nprompt %s\nseed 0\nscale %g\ntriangles %d\n'%(prompt,scale,len(ids)//3))
for name,r in [('rim',.5),('dial',.437),('glow',.553),('button',.168)]:
    turned(name,[(0,-.045),(r-.018,-.045),(r,-.025),(r,.012),(r-.014,.031),(r-.033,.04),(0,.04)],'Beveled circular '+name)
turned('bell',[(0,-.196),(.277,-.196),(.306,-.174),(.299,-.145),(.255,-.112),(.211,-.014),(.195,.126),(.155,.205),(.072,.253),(.056,.265),(.056,.29),(.035,.31),(0,.31)],'Flared bronze clock bell with a raised crown','y')
