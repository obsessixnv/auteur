"""Measure tread contact and the counter-swing of opposite arms and legs."""
import json
from pathlib import Path
import numpy as np
from subprocess import check_output
import cast
from shape import BUILD, vertices, surface

cast.build(BUILD)
src=Path('src/cast/cast.ts').read_text()+Path('tests/cast/walk.mjs').read_text()
rows=json.loads(check_output(['node','--input-type=module-typescript'],input=src,text=True))
for i in range(0,len(rows),120):
    group=rows[i:i+120]
    sample=group[0]
    speed=sample['speed']
    direction=sample['direction']
    grade=sample['grade']
    bones=np.array([[row['bones'][str(k)] for k in range(22)] for row in group])
    def low_point(bone,model):
        xyz=surface(bones[:,bone],vertices(model))
        return (xyz[:,:,1]+xyz[:,:,2]*grade).min(axis=1)
    low=low_point(8,'diver_boot_l')
    other=low_point(5,'diver_boot_r')
    plant=np.abs(low)<.006
    # Flat contact requires a fixed angle and height above the slope.
    # A slow sideways shuffle levels the boot just before touchdown.
    incremental=np.abs(np.diff(bones[:,8,3:7],axis=0)).max(axis=-1)
    flat=plant[1:]&plant[:-1]&(incremental<.00001)&(np.abs(np.diff(low))<.00001)
    slide=np.linalg.norm(np.diff(bones[:,8,:3],axis=0),axis=-1)[flat].sum()
    reach=low_point(11,'diver_tool').min()
    swing=np.corrcoef((bones[:,8,2]-bones[:,0,2]),(bones[:,11,2]-bones[:,0,2]))[0,1]
    elbow=np.max(bones[:,10,1]-bones[:,9,1])
    air=((low>.006)&(other>.006)).mean()
    print(f'{speed:4.2f} {direction:3d} grade {grade:+.2f} floor {low.min():+.4f} lifted {low.max():.2f} stance {plant.mean():.3f} double air {air:.3f} slip {slide:.3f} blade {reach:.3f} opposite {swing:.3f} elbow {elbow:.3f}')
    assert abs(low.min())<.006 and abs(other.min())<.006
    assert flat.sum()>12 and slide<.005
    if speed<1.7: assert air==0
    if direction==0 and grade==0:
        assert swing>.7 and elbow<0
    assert reach>.04
