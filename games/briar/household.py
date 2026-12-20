"""Initial positions shared by the castle and the performance."""

import math
import actors
from castle import ascent, garden, site, wax, winter

WARDEN = dict(kind="warden",base=200,at=(1.03,site.LANDING,1.81),yaw=math.pi)
CAST = (actors.GRAFTER, WARDEN,
        dict(kind="cutter",base=300,at=(17.917,winter.Y,-18.919),yaw=-1.349),
        dict(kind="cutter",base=400,at=(18.792,winter.Y,-28.792),yaw=2.733),
        dict(kind="warden",wardrobe="miller",base=500,at=(28.339,winter.Y,-30.077),yaw=-2.652),
        dict(kind="sealer",base=600,at=(35.516,ascent.HIGH,-35.619),yaw=1.527),
        dict(kind="warden",wardrobe="cantor",base=700,at=(23.579,ascent.HIGH,-43.358),yaw=2.971),
        dict(kind="sealer",base=800,at=(wax.X-.714,wax.Y,wax.Z+.389),yaw=1.493),
        dict(kind="cutter",base=900,at=(wax.X+5.011,wax.Y,wax.Z+5.784),yaw=.494),
        dict(kind="cutter",base=1000,at=(wax.X-5.828,wax.Y,wax.Z-6.193),yaw=1.879),
        dict(kind="cutter",base=1100,at=(-34.44,0,9.31),yaw=0),
        dict(kind="warden",wardrobe="reeve",base=1200,at=(-39.66,0,13.39),yaw=.57),
        dict(kind="sealer",base=1300,at=(-27.224,0,14.81),yaw=-1.233),
        dict(kind="regent",base=1400,at=garden.REGENT,yaw=math.pi))
