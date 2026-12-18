"""Read the actual exported surfaces for tread and tool checks."""
from functools import lru_cache
import json
from pathlib import Path
import numpy as np

BUILD=Path('scratch/cast')
FOLDER=BUILD/'models'/'cast'

@lru_cache(maxsize=32)
def vertices(model):
    name=FOLDER/model
    data=json.loads(name.with_suffix('.gltf').read_text())
    attr=data['meshes'][0]['primitives'][0]['attributes']
    pos=data['accessors'][attr['POSITION']]
    view=data['bufferViews'][pos['bufferView']]
    assert pos['type']=='VEC3' and pos['componentType']==5126
    offset=view.get('byteOffset',0)+pos.get('byteOffset',0)
    buffer=(name.parent/data['buffers'][view['buffer']]['uri']).read_bytes()
    return np.frombuffer(buffer,dtype='<f4',count=3*pos['count'],offset=offset).reshape(-1,3)

def surface(pose,points):
    """Transform a local set of glTF vertices by a batch of rig transforms."""
    q=pose[:,None,3:6]
    w=pose[:,None,6:7]
    rot=np.cross(q,points)
    return points+pose[:,None,:3]+2*np.cross(q,rot)+2*w*rot

@lru_cache(maxsize=32)
def triangles(model):
    name=FOLDER/model
    data=json.loads(name.with_suffix('.gltf').read_text())
    attr=data['meshes'][0]['primitives'][0]['indices']
    ia=data['accessors'][attr]
    assert ia['type']=='SCALAR' and ia['componentType']==5125
    view=data['bufferViews'][ia['bufferView']]
    offset=view.get('byteOffset',0)+ia.get('byteOffset',0)
    buffer=(name.parent/data['buffers'][view['buffer']]['uri']).read_bytes()
    return np.frombuffer(buffer,dtype='<u4',count=ia['count'],offset=offset).reshape(-1,3)
