"""The inventory for one export, or placements for one game world."""
from seawall_shapes import SeaJoin, sea_turn


class SeaYard:
    def __init__(self,models=None,site=None):
        self.models = models
        self.site = site
        self.built = {}
        self.number = 1000

    def set(self, code, kind, at, builder, *args, yaw=0, colour=None, rough=None,
            relief=None, glow=None, light=None):
        name='sea_'+code
        if self.models is not None and name not in self.built:
            mesh=SeaJoin(kind)
            builder(mesh,*args)
            n=mesh.cloth.count
            if not 0<n<=19980:
                raise ValueError(f'Check {name} with {n} triangles')
            mesh.cloth.write(self.models,name,'Shroudtide '+code.replace('_',' '))
            self.built[name]=(kind,n)
        if self.site is not None:
            if self.number>5999:
                raise ValueError('Sea fortress body range exhausted')
            self.site.body(self.number,name,p=at,q=sea_turn(yaw),colour=colour,
                           rough=rough,relief=relief,glow=glow,light=light)
            self.number+=1


def sea_calls(m, items, origin):
    x,y,z=origin
    for p,yaw,build,args in items:
        a,b,c=p
        build(m.frame((a-x,b-y,c-z),yaw),*args)


def sea_batches(yard, code, kind, items, *, group=4, length=53, relief=None):
    """Group adjacent fittings by district without moving the local origin far away."""
    left=sorted(items,key=lambda row:row[0][2])
    index=0
    while left:
        items=[]
        pts=[]
        for row in left[:group]:
            coords=list(zip(*pts,row[0]))
            if max(max(line)-min(line) for line in coords)>length:
                break
            pts.append(row[0])
            items.append(row)
        left=left[len(items):]
        at=tuple((min(line)+max(line))*.5 for line in zip(*pts))
        yard.set(code+'_'+str(index),kind,at,sea_calls,items,at,relief=relief)
        index+=1
