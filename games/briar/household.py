"""Initial positions shared by the castle and the performance."""

import math
import actors
from castle import ascent, site, winter

WARDEN = dict(kind="warden",base=200,at=(1.03,site.LANDING,1.81),yaw=math.pi)
CAST = (actors.GRAFTER, WARDEN,
        dict(kind="cutter",base=300,at=(17.917,winter.Y,-18.919),yaw=-1.349),
        dict(kind="cutter",base=400,at=(18.792,winter.Y,-28.792),yaw=2.733),
        dict(kind="warden",wardrobe="miller",base=500,at=(28.339,winter.Y,-30.077),yaw=-2.652),
        dict(kind="sealer",base=600,at=(35.516,ascent.HIGH,-35.619),yaw=1.527),
        dict(kind="warden",wardrobe="cantor",base=700,at=(23.579,ascent.HIGH,-43.358),yaw=2.971))
