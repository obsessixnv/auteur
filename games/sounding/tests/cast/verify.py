"""Rebuild, validate the actual glTF and compare the edge to its socket."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import numpy as np
from PIL import Image
import cast
from shape import BUILD, FOLDER, vertices

def validate():
    names={name for kind in cast.KINDS for _,name in cast.parts(kind)}
    actual={f.stem for f in FOLDER.glob('*.gltf')}
    assert actual==names, actual^names
    total=0
    atlases={}
    for name in sorted(names):
        model=FOLDER/(name+'.gltf')
        gltf=json.loads(model.read_text())
        profile=dict(line.split(' ',1) for line in model.with_suffix('.recipe').read_text().splitlines())
        v=vertices(name)
        assert np.isfinite(v).all()
        assert len(v)==gltf['accessors'][0]['count']
        assert np.allclose(v.max(0),gltf['accessors'][0]['max'])
        assert np.allclose(v.min(0),gltf['accessors'][0]['min'])
        n=gltf['accessors'][3]['count']//3
        assert n==int(profile['triangles']) and 0<n<=20000,name
        total+=n
        for img in gltf['images']:
            path=FOLDER/img['uri']
            if path in atlases: continue
            with Image.open(path) as image:
                assert image.mode=='RGB'
                assert image.width>=896 and image.height>=896
                atlases[path]=image.size
                image.verify()
    print(f'{len(names)} models, {total:,} triangles, {len(atlases)} distinct PBR images')
    # A sharpened tip is a short bevel running across the weapon thickness.
    # Average the vertices along that edge in the model's rest frame.
    for kind,length in [('diver',1.165),('thrall',1.022),('warden',1.038),('pike',2.145),('ora',1.555),('smith',1.025),('cantor',1.88)]:
        pts=vertices(kind+'_tool')
        ends=pts[np.abs(pts[:,2]-pts[:,2].min())<1.e-6]
        tip=np.unique(ends,axis=0).astype(float).mean(0)
        err=np.linalg.norm(tip-np.array([0,0,-length*cast.SIZES[kind]]))
        assert err<1.e-5,(kind,err)
        print(f'{kind:8} edge centre deviation {err*1000:.5f} mm')
    for role,aim,limit in [('diver_lower_l',[-.069,-.397,-.012],.0001),('warden_offhand',[0,.03,-.225],.005)]:
        pts=vertices(role)
        diff=pts-np.array(aim)*cast.SIZES[role.split('_')[0]]
        gap=np.linalg.norm(diff,axis=1).min()
        assert gap<limit,role
        print(f'{role:16} nearest vertex {gap*1000:.3f} mm')
    # The native importer checks manifoldness, material bindings and parts.
    world=BUILD/'import.world'
    rows=['1.view 31','1.position 3 3 4','1.target 0 .4 0']
    for i,kind in enumerate(cast.KINDS):
        rows.extend(cast.figure(1000+i*200,kind,2.5*i,0,0,.2))
    world.write_text('\n'.join(rows+['world.complete','']))
    sp.run([os.environ['AUTEUR_ENGINE'],'run',str(world),'--ticks','1','--hashes',str(BUILD/'import.hashes')],check=True)
    sp.run(['node','tests/cast/contacts.mjs'],check=True)

def hashes(output):
    files=sorted((output/'models'/'cast').iterdir())+[output/'rules'/'cast.ts']
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files}

def cold():
    # Use an independent authoring cache to catch a stale atlas or random seed.
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        target=Path(tmp)
        previous=cast.WORK
        try:
            cast.WORK=target
            cast.build(target)
        finally:
            cast.WORK=previous
        a,b=hashes(BUILD),hashes(target)
        assert a==b,sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
        print(f'Reproducible cold build of all {len(a)} files')

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--cold',action='store_true')
    options=args.parse_args()
    cast.build(BUILD)
    validate()
    if options.cold: cold()
