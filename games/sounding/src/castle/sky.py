"""Morning over the sound. Perspective cloud bands and a distant broken shore."""
import hashlib
from pathlib import Path
from math import pi, tau

import numpy as np
from castle.pigments import Field, png, rgb, sat, smooth, tint


def paint(width):
    height=width//4
    f=Field(width,height,761234)
    az=(f.u-.5)*tau
    el=(.763-f.v)*(pi/2)
    u=az/tau
    # Perspective compresses the storm deck close to the horizon.
    v=np.sqrt(sat((el+.185)/1.86))
    sunaz=33*pi/180
    sunel=27*pi/180
    sep=np.arccos(np.clip(np.cos(el)*np.cos(sunel)*np.cos(az-sunaz)+np.sin(el)*np.sin(sunel),-1,1))
    exposure=np.exp(-sep*1.22)
    low=np.exp(-np.abs(el)*3.67)
    high=smooth(.04,1.14,el)
    above=tint((204,218,216),(75,111,135),high)
    above=tint(above,(236,224,193),sat(.52*low+.75*exposure))
    def fbm(u,v,n,m,octaves):
        value=0.
        for i in range(octaves):
            value+=.575**i*f.warpnoise(u,v,n<<i,m<<i)
        return value
    warp=fbm(u,v,6,6,5)
    vapour=fbm(u+.008*warp,v+.012*warp,18,12,6)
    deck=fbm(u+.008*vapour+.036*v,v+.025*warp+.006*vapour,11,8,7)
    lower=fbm(u-.016*vapour,v*1.42+.021*warp+.009*vapour,17,12,7)
    d=deck+.18*vapour-.19+.32*high-.81*exposure
    shadow=smooth(-.21,1.31,d)
    cumulus=tint((221,223,215),(83,100,109),sat(shadow*.83+.16*deck+.12*high))
    silver=sat(.8*(np.roll(d,-6,0)-d)+.5*(np.roll(d,4,1)-d))
    cumulus+=rgb((44,40,31))*(silver*.6+exposure*.62)[...,None]
    sky=tint(above,cumulus,smooth(-.52,.04,d))
    underside=lower+.3*deck-.18-.62*exposure+.09*high
    scud=tint((184,196,197),(60,82,94),smooth(-.12,1.18,underside))
    scud+=rgb((89,76,58))*(exposure**1.3)[...,None]
    sky=tint(sky,scud,smooth(-.51,.06,underside)*.85)
    # Marine inversion. Thin gold near the cloud break, cold to the west.
    fog=tint((175,198,202),(245,227,198),sat(1.55*exposure))
    sky=tint(sky,fog,np.exp(-np.maximum(el,0)*5.3)*.84)
    sky+=rgb((101,84,57))*(np.exp(-sep*6.6)+.28*np.exp(-sep*11.8))[...,None]
    sky=tint(sky,(255,254,232),smooth(.019,.011,sep)*.84)
    # Four receding island ridges are only ever seen in silhouette.
    for layer in range(4):
        peak=fbm(u,layer*.202+.02,13+layer*4,2,7)
        ridge=(.118-layer*.026)*sat(.46+peak*.59)**1.43-.009
        coast=smooth(.002,-.001,el-ridge)
        bank=tint((108,137,150),(172,187,190),.15+.68*exposure+layer*.015)
        bank=bank+rgb((22,20,19))*np.exp(-np.maximum(el,0)*15)[...,None]-layer*3
        sky=tint(sky,bank,.26*coast)
    sky=tint(sky,(153,174,181),smooth(-.003,-.076,el))
    return sky+f.grain()[...,None]*.73


def prepare(dest,*,draft=False,force=False):
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    output=folder/"windward.png"
    stamp=folder.parent.parent/".windward.stamp"
    mark=hashlib.sha256(Path(__file__).read_bytes()+bytes([draft])).hexdigest()
    if not force and stamp.exists() and stamp.read_text()==mark and output.exists():
        return
    png(output,paint(2048 if draft else 4096))
    stamp.write_text(mark)


LIGHTING=[
    "world.horizon models/stone/windward.png 360 .763 0",
    "world.sun .486 .454 -.747 1 .871 .68 10300",
    "world.ambient .51 .68 .87 384",
    "world.skylight .74",
    "world.fog .56 .665 .709 .0045",
    "world.mist .624 .735 .75 .0115 -1 4.7 1.15 -.49",
    "world.halos .88",
    "world.particles soft",
]
