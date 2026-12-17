"""The wreck diver. All scale and fitting dimensions are in metres."""

from pathlib import Path

from cutter_arms import (cut_breaker, cut_launcher, cut_dart, cut_fist,
                         cut_left_glove, cut_upper, cut_guard, cut_pauldron)
from cutter_boot import (cut_gear, cut_flask, cut_scrip, cut_thigh,
                         cut_shank, cut_foot, cut_flap)
from cutter_dye import cut_dye
from cutter_mantle import cut_yoke, cut_gore
from cutter_shape import CutPlate
from cutter_suit import cut_hood, cut_visor, cut_gaze, cut_lids, cut_bodice, cut_cowl, cut_sling, cut_reel


def cut_pieces():
    yield 100,"bodice","Waxed sea jacket and iron keel breastplate",cut_bodice
    yield 101,"gear","Diver's double belt and deck fittings",cut_gear
    yield 102,"hood","Mended oilcloth storm hood",cut_hood
    yield 103,"visor","Short brow, slotted steel half-mask and paired pressure valves",cut_visor
    yield 162,"gaze","Paired green irises",cut_gaze
    yield 163,"lids","Upper lids below the brow",cut_lids
    yield 104,"cowl","Wrapped madder scarf and mantle clasp",cut_cowl
    yield 105,"reel","Eight-spoke revolving line winch",cut_reel
    yield 106,"sling","Shoulder baldric and coils of salted line",cut_sling
    yield 107,"flask","Glass drink flask and soldered cage",cut_flask
    yield 108,"scrip","Log pouch with a short marlinspike",cut_scrip
    yield 109,"yoke","Pleated shoulder of the divided sail",cut_yoke
    for id,name,side in ((110,"l",-1),(120,"r",1)):
        yield id,name+"_upper","Storm sleeve with a notched elbow guard",cut_upper,side
        yield id+4,name+"_cap","Scalloped shoulder guard",cut_pauldron,side
    yield 111,"gauntlet","Pressure cylinder, barrel, and hollow bronze muzzle",cut_launcher
    yield 112,"left_glove","Trigger mitt and two return springs",cut_left_glove
    yield 113,"dart","Salt iron harpoon with split barbs, point at origin",cut_dart
    yield 121,"guard","Ribbed right vambrace",cut_guard
    yield 122,"fist","Leather-gloved fingers wrapped around the blade hilt",cut_fist
    yield 123,"breaker","Ship-breaker with a hooked poll and single honed belly",cut_breaker
    for id,name,side in ((130,"l",-1),(140,"r",1)):
        yield id,name+"_thigh","Padded breeches, gusset, articulated knee cup",cut_thigh,side
        yield id+1,name+"_shank","Thrice buckled sea boot, plate and lacing",cut_shank,side
        yield id+2,"heel","Hobnailed boot heel and leather gusset",cut_foot,False
        yield id+3,"toe","Separate iron toe and cork tread",cut_foot,True
        yield id+4,name+"_flap","Split skirt and weathered leather hem",cut_flap,side
    for i in range(12):
        yield 150+i,"sail"+str(i),"Hand-sewn scarlet sail, torn mantle",cut_gore,i//4,i%4


def art(models: Path):
    cut_dye(models)
    done = set()
    for _,name,note,make,*args in cut_pieces():
        if name in done:
            continue
        part = CutPlate()
        make(part,*args)
        part.save(models,name,note)
        done.add(name)


def place(site):
    for id,name,*_ in cut_pieces():
        site.body(id,"cut_"+name)
    for field in ("live","x","y","z","yaw","clock","age","action","path","beat","pace","wheel"):
        site.lines.append("value.cut_"+field+" 0")
