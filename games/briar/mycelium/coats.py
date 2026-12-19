"""Surface stock for the Lower Root. The brickwork keeps its own finish."""

from pathlib import Path
import subprocess

from authoring.architecture.materials import png
from grove.carve import Surface


RIND = Surface('soak',1.72,relief=.0061)
CORD = Surface('soak',.721,(.718,.596,.526),relief=.0036)
GILL = Surface('shelf',.261,emission=(.064,.052,.044))
PEAR = Surface('brine',.694,emission=(.231,.093,.076))
PLUG = Surface('cut',.628)
IRON = Surface('clasp',.367)
SIZES = dict(soak=1024, shelf=512, brine=512, cut=768, clasp=384)


def bake(yard):
    species=sorted(yard.want)
    sizes={name:min(SIZES[name],256) if yard.draft else SIZES[name] for name in species}
    script=Path(__file__).with_name('brine.mjs')
    tiles=subprocess.check_output(['node',script,*(f'{k}={v}' for k,v in sizes.items())])
    first=0
    for name,n in sizes.items():
        channels=[('albedo',3),('normal',3),('finish',3)]
        if name=='soak':
            channels.append(('cavity',1))
        for kind,count in channels:
            stop=first+n*n*count
            target=yard.path/f'{name}-{kind}.png'
            target.write_bytes(png(n,n,tiles[first:stop],count))
            first=stop
    if first!=len(tiles):
        raise ValueError('Unexpected Lower Root texture data')
