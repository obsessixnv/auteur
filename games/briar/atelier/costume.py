"""Assemblies for this cast."""
from . import arms, belts, coppice, legs, mantle, palette, portrait, seams, steel, torso, vigil


def dress(b):
    seams.foundation(b)
    if b.cutter:
        coppice.ensemble(b)
    if b.warden:
        vigil.ensemble(b)
    if b.hero:
        seams.hanging_mail(b)
        for design in (portrait, torso, arms, belts, legs, steel, mantle):
            design.grafter(b)
    palette.battle_wear(b)
