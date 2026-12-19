"""Assemblies for this cast."""
from . import (arms, belts, coppice, gown, legs, mantle, palette, portrait,
               seams, steel, throne, torso, vigil)


def dress(b):
    seams.foundation(b)
    if b.hero:
        seams.hanging_mail(b)
        for design in (portrait, torso, arms, belts, legs, steel, mantle):
            design.grafter(b)
    elif b.warden:
        vigil.ensemble(b)
    elif b.cutter:
        coppice.ensemble(b)
    elif b.regent:
        throne.upper(b)
        gown.lower(b)
    palette.battle_wear(b)
