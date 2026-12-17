"""Finite pools of posed, collision-free combat effects."""
from functools import lru_cache
from pathlib import Path
import shutil

from rite_art import art, geometry
from rite_light import glint, wake

HISTORY=6

# Only airborne light is additive. Solid chips and the edges painted
# on the ground keep their definition over a bright reflecting surface.
STROKES={"quick":2.27,"final":2.74,"heavy":3.55,"small":2.86,"large":3.18,"great":4.08}
LIGHT={**STROKES,"gold":3.4,"scar":3.4,"frost":2.28,"hand":2.82,
       "swell":3.15,"grace":1.79,"pulse":2.95,"charge":2.34,
       "chorus":4.78,"shower":3.85,"glint":3.15}
FADES=set(STROKES)|{"gold","scar","frost","swell","grace","chorus","glint"}
SEALS={
    "rim":"1.267 .646 .46 2.92 .96 0 0 1024 512",
    "arrow":".449 .515 .53 3.26 .95 0 512 512 512",
    "sigil":"1.737 1.737 .54 2.21 .834 512 512 512 512",
}


@lru_cache(None)
def _make(directory):
    art.MODELS=directory
    geometry()
    glint()
    for i in range(2*HISTORY):
        wake(i,2*HISTORY)
    shutil.copyfile(Path(__file__).with_name("rite_seals.png"),directory/"rite_seals.png")


def threads(lines):
    # Use the first slab as a fixed coordinate frame. Each pair of spans
    # joins two recorded positions through a smoothed half-tick sample.
    lines.append(f"value.wake_length {HISTORY}")
    pieces=2*HISTORY
    for side,first in (("l",160),("r",180)):
        base=f"light_{side}_"
        lines.append(f"value.{base}heat 0")
        for i in range(pieces+1):
            lines.extend(f"value.{base}{i}{axis} 0" for axis in "xyz")
        def drive(i):
            return " ".join(f"{axis} {base}{i}{axis}" for axis in "xyz")
        for i in range(pieces):
            n=first+i
            heat=1.64*(1-i/pieces)**1.39
            lines.extend([f"{n}.mount 4000",f"{n}.span 4000 0 0 0",
                          f"{n}.slide {drive(i)}",f"{n}.end_slide {drive(i+1)}",
                          f"{n}.model models/rite_wake{i}.gltf",
                          f"{n}.emission {heat:.5g} {heat:.5g} {heat:.5g} mask",
                          f"{n}.additive on",f"{n}.show {base}heat",f"{n}.fade {base}heat"])


def build(site):
    directory=(site.root/"models").resolve()
    directory.mkdir(exist_ok=True,parents=True)
    _make(directory)
    threads(site.lines)
    site.lines.append("world.decals models/rite_seals.png")
    boss=site.index==5
    # At most two household attacks overlap. The Cantor can mark six rain
    # circles, or advance a wave with two edges all the way to nine metres.
    banks=[
        ("rim",96 if boss else 32,8), ("arrow",20,7),
        ("crest",16 if boss else 0,11), ("charge",2 if boss else 4,10),
        ("sigil",6 if boss else 2,7), ("lock",6 if boss else 2,12),
        ("shower",6 if boss else 2,11), ("pillar",5 if boss else 2,13),
        ("quick",1,15), ("final",1,16), ("heavy",1,17), ("chorus",1,16),
        ("small",0 if boss else 2,11), ("large",0 if boss else 2,11), ("great",1 if boss else 0,12),
        ("hand",2,15), ("pulse",1,4), ("grace",4,9), ("swell",6,8),
        ("gold",8,15), ("scar",6,13), ("frost",3,11), ("ash",12,5),
        ("glint",4,5),
    ]
    lights={
        "pillar":(1,.133,.079,7600,4.7), "hand":(1,.698,.26,950,2.1),
        "chorus":(1,.71,.24,9200,5.6), "grace":(.18,.84,1,1180,2.1),
        "charge":(1,.15,.082,1530,2.4), "swell":(1,.105,.034,2400,3.8), "gold":(1,.615,.25,2480,3.2),
        "scar":(1,.111,.057,1830,2.4), "pulse":(1,.18,.07,510,1.42),
    }
    start=13000
    ident=start
    for name,count,emission in banks:
        site.lines += [f"value.rite_{name} {ident}",f"value.rite_{name}_end {ident+count}"]
        for j in range(count):
            site.emit("rite_"+name,(0,-97,0),key=ident,size=(.01,.01,.01),
                      glow=(LIGHT.get(name,emission),)*3,light=lights.get(name) if j<2 else None)
            if name in SEALS:
                site.lines.append(f"{ident}.decal {SEALS[name]}")
            if name in LIGHT:
                site.lines.append(f"{ident}.additive on")
            if name in FADES:
                site.lines.extend([f"{ident}.fade spark_{ident}",f"value.spark_{ident} 0"])
            ident+=1
    words=(ident-start+23)//24
    site.lines.append(f"value.rite_words {words}")
    for i in range(words):
        site.lines.append(f"value.rite_mask{i} 0")
    # Keep the last few contacts in the world. Hit stop, pause and replay
    # then all see the same flash without relaunching the particle burst.
    capacity=12
    site.lines.extend(["value.rite_next 0",f"value.rite_capacity {capacity}"])
    for i in range(capacity):
        for suffix in ("start","type","x","y","z","yaw","power"):
            site.lines.append(f"value.rite_{i}_{suffix} 0")
