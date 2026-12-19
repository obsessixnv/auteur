"""Castle Ilex, eastern wing. The Winter Press."""

from . import drive, frame
from .stock import ARM, BEAM, LAMP, SPACING


def install(t, at):
    """Place one machine, with its running gear at phase zero.

    The press mark is the floor pivot. At positive yaw, +X sweeps toward
    -Z. Rotate both offsets about the pivot. The lamp follows the beam,
    while the two smaller axes stay at their respective world positions.
    """
    def world(delta):
        return tuple(v+d for v,d in zip(at,delta,strict=True))

    for angle,material in ((0,'wood'),(45,'metal')):
        t.box(world((0,3.126,0)),(2.332,6.252,2.332),material,yaw=angle)

    arm = t.box(world(ARM),BEAM,'wood')
    t.mark('press',at,body=arm,offset=ARM,size=BEAM)
    offset = (SPACING,0,0)
    shaft = t.hook(world(offset),'press_shaft',ratio=4)
    crown = t.hook(at,'press_crown',ratio=-4/3)

    t.geometry('mill_frame',frame.bed()+frame.timber()+frame.pulp(),at=at)
    # Scenery stores its origin relative to the arm body. Keeping the drawing
    # at the spindle puts the ring and the arm on the very same rotating body.
    t.geometry('mill_sweep',drive.capstan()+drive.beam(),at=at,parent=arm)
    t.geometry('mill_shaft',drive.shaft(),at=world(offset),parent=shaft)
    t.geometry('mill_screw',drive.crown(),at=at,parent=crown)
    t.light(world(LAMP),(1,.532,.209),6511,3.57,'press_lamp')
