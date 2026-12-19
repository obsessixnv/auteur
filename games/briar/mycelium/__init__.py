"""Old sap runs under the keep and into the wall of the Lower Root."""

from pathlib import Path

from castle import cellar, procession
from grove.carve import Yard
from . import banks, censer, coats, notch


ORIGIN = (cellar.X,0,cellar.Z)
APSE = (cellar.CUP,0,cellar.N+.387)
SOUTH = (cellar.X,0,cellar.S-.387)
WEST = (cellar.W+.387,0,cellar.Z)
PIER = (cellar.X-cellar.U/2+.446,0,cellar.Z+cellar.V/2)


class Garden(Yard):
    start=35700
    limit=35851


def install(t):
    x,_,z=APSE
    t.box((x,1.173,z+.144),(4.36,2.346,.308),'wood')
    t.box((x+.199,1.857,z+.45),(.603,.614,.381),'wood')
    x,_,z=SOUTH
    t.box((x-1.771,.627,z-.129),(13.37,1.254,.296),'stone')
    t.box((x-1.17,1.949,z-.122),(11.86,1.391,.304),'wood')
    t.light((x-1.834,2.263,z-.265),(1,.348,.212),1510,2.413)
    x,_,z=WEST
    t.box((x+.126,.613,z+3.031),(.309,1.226,7.879),'stone')
    t.box((x+.131,1.97,z+3.468),(.321,1.49,6.795),'wood')
    t.light((x+.241,2.173,z+5.009),(1,.348,.212),867,2.156)
    censer.install(t)


def bake(dest:Path, *, draft:bool) -> str:
    """The wall faces and the guard volumes share the crypt's coordinates."""
    folder=dest/'mycelium'
    folder.mkdir(parents=True,exist_ok=True)
    yard=Garden(folder,draft)
    yard.place(ORIGIN,APSE,0,1)
    notch.apse(yard)
    yard.finish()
    yard.place(ORIGIN,SOUTH,180,1)
    banks.south(yard)
    yard.finish()
    yard.place(ORIGIN,WEST,90,1)
    banks.west(yard)
    yard.place(ORIGIN,PIER,90,1)
    banks.pier(yard)
    yard.finish()
    # Keep the two small passage stands in their own batches, clear of the
    # engaged columns and their sconces at the end of each ribbed bay.
    pitch=(procession.SEAM-.642-procession.END)/3
    for sign,offset in [(1,pitch-1.141),(-1,2*pitch+1.437)]:
        at=(procession.END+offset,0,procession.Z+sign*(procession.WIDE/2-.003))
        yard.place(ORIGIN,at,180 if sign>0 else 0,1)
        banks.passage(yard,sign)
    yard.finish()
    censer.lamps(yard)
    coats.bake(yard)
    return yard.mounts()
