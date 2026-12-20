"""Assemblies for this cast."""
from . import (arms, belts, coppice, gown, legs, mantle, palette, portrait,
               seams, steel, throne, torso, vigil)


def dress(b):
    if b.kind == "sealer":
        from . import sealer
        sealer.ensemble(b)
        palette.battle_wear(b)
        return
    seams.foundation(b)
    if b.hero:
        seams.hanging_mail(b)
        for design in (portrait, torso, arms, belts, legs, steel, mantle):
            design.grafter(b)
    elif b.kind == "miller":
        from . import miller
        miller.ensemble(b)
    elif b.kind == "cantor":
        from . import cantor
        cantor.ensemble(b)
    elif b.kind == "reeve":
        from . import reeve
        reeve.ensemble(b)
    elif b.warden:
        vigil.ensemble(b)
    elif b.cutter:
        coppice.ensemble(b)
    elif b.regent:
        throne.upper(b)
        gown.lower(b)
    palette.battle_wear(b)
    if b.hero:
        from . import temper
        temper.grafter(b)
