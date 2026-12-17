"""The drowned court, from the intact upper landing to the ruined altar."""

import inundation_arch as stone
import inundation_flags as flags
import inundation_mosaic as mosaic
import inundation_swell as tide
import inundation_quay as quay
import inundation_copper as copper
import inundation_ark as ark
import inundation_lament as lament
import inundation_procession as procession
import inundation_wrack as wreck
import inundation_lock as lock
import inundation_mask as mask
import inundation_belfry as belfry
from keep_march_stone import install


def place(s,name,model,x,y,z,yaw=0,glow=0,light=None):
    k=s.keep
    return k._emit((x,y,z,yaw),(0,0,0),'flood_'+name,model,glow=glow,light=light)


def opening(s,z,foot,half,broken=False):
    for side in (-1,1):
        ruined=broken and side>0
        x=side*half
        variant={104:'high',122:'high',79:'tide',36:'lock'}.get(z,'slip')
        form=('stump_' if ruined else 'pier_')+variant
        place(s,form,lambda:stone.pier(ruined,variant),x,foot,z)
        s.exclude(x,z,3.257,3.257,23,y=foot-2.021)
    if z==36:
        place(s,'sluice',lambda:lock.bridge(half),0,foot,z)
        depth=stone.SPRING+half*1.241-4.674
        place(s,'ferryman',lambda:mask.ferryman(depth),0,foot+depth,z,
              glow=2.1,light=(1,.549,.214,123000,15))
        return
    place(s,('remnant' if broken else 'rib')+str(int(half*100)),
          lambda:stone.rib(half,broken),0,foot,z)
    if not broken:
        h=foot+stone.SPRING+half*1.241-4.674
        place(s,'storm',stone.lantern,0,h,z,glow=2.1,light=(1,.549,.214,123000,15))


def flood(s):
    """Dress stage three after furnishing the site, without modifying its floors."""
    for i,line in enumerate(s.lines):
        if line.startswith('world.fog '):
            s.lines[i]='world.fog .226 .219 .292 .0143'
        if line.startswith('world.sun '):
            s.lines[i]='world.sun .616 .31 -.724 1 .582 .453 4150'
        if line.startswith('world.ambient '):
            s.lines[i]='world.ambient .536 .689 .904 851'
    install(s.keep.models,'patina')
    install(s.keep.models,'stone')
    copper.install(s)
    mosaic.install(s)
    flags.pave(s)
    tide.place(s)
    ark.fleet(s,place)
    lament.court(s,place)
    procession.furnish(s,place)
    wreck.ridge(s,place)
    quay.lay(s,place)
    stone.skyline(s,place)
    place(s,'gates',stone.door,0,1,0)
    place(s,'apse',stone.apse,0,1,0,glow=1.392)
    for side in (-1,1):
        s.keep.sconce(5.2*side,1.161,1.302)
    for z,foot,half,broken in ((122,1,13.86,True),(104,1,13.86,False),
                               (92,0,6.949,True),(79,-2,6.949,False),
                               (46,-2,8.094,True),(36,-2,8.094,False),
                               (13,-2,8.072,True)):
        opening(s,z,foot,half,broken)
    for side in (-1,1):
        belfry.tower(s,place,side)
