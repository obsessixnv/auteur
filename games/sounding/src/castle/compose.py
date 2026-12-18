"""Batched production construction of Saltwake."""
from pathlib import Path
import time

from castle import pigments,sky,fabric,skyline,coast,wreck,instruments,glass,heart,chapels,weathering,foundry,cloister,yard,ramparts,squall,facing,gatehouse,harbour,register
from castle.finishes import MATERIALS
from castle.rigging import wind_rule
from castle.stonework import Yard


def compose(dest,*,draft=False,batch=True):
    started=time.perf_counter()
    pigments.prepare(dest,draft=draft)
    sky.prepare(dest,draft=draft)
    glass.prepare(dest)
    weathering.prepare(dest)
    squall.prepare(dest)
    facing.prepare(dest,draft=draft)
    harbour.prepare(dest)
    register.prepare(dest)
    g=Yard(dest,{**MATERIALS,**glass.MATERIALS,**weathering.MATERIALS,**squall.MATERIALS,**facing.MATERIALS,**harbour.MATERIALS,**register.MATERIALS},batch=batch)
    g.world.extend(sky.LIGHTING)
    g.world.append("world.projections models/stone/shafts.png")
    g.world.append("world.decals models/stone/scars.png")
    coast.ocean(g)
    coast.horizon(g)
    coast.shoreline(g)
    coast.distant_stacks(g)
    wreck.build(g)
    fabric.construction(g)
    skyline.architecture(g)
    instruments.build(g)
    heart.build(g)
    chapels.build(g)
    foundry.build(g)
    cloister.build(g)
    yard.build(g)
    ramparts.build(g)
    weathering.deposits(g)
    squall.build(g)
    gatehouse.build(g)
    harbour.build(g)
    register.build(g)
    g.package()
    wind_rule(dest,g.folds)
    # The source fragment has no camera. Both game and survey add their own.
    Path(dest,"castle.world").write_text("\n".join(g.world)+"\n")
    print(f"{g.counts} in {time.perf_counter()-started:.1f} s")
    return g


if __name__=="__main__":
    import sys
    compose(sys.argv[1],draft="--draft" in sys.argv,batch="--raw" not in sys.argv)
