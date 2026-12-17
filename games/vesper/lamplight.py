"""Light in the air and contact with the street, independent of collision shapes."""
from pathlib import Path

# Radius, maximum occlusion and two endpoints in the part's local frame.
SHADE = {
    "pil_coat":".32 .78 0 -.19 0 0 .24 0",
    "pil_boot_l":".081 .91 0 -.017 .014 0 -.042 -.157",
    "pil_boot_r":".081 .91 0 -.017 .014 0 -.042 -.157",
    "pil_greave":".106 .67 0 -.077 0 0 -.388 0",
    "pil_breeches":".125 .59 0 -.026 0 0 -.395 0",
    "host_shoe":".102 .92 0 -.025 .04 0 -.024 -.181",
    "host_shin":".108 .77 0 -.058 0 0 -.36 0",
    "host_pilgrim":".341 .78 0 -.354 0 0 .206 0",
    "host_gate":".52 .81 0 -.57 0 0 .287 0",
    "host_sabat":".189 .94 0 -.031 .08 0 -.045 -.29",
    "host_greave":".138 .78 0 -.12 0 0 -.49 0",
    "host_pad":".079 .87 0 -.016 .024 0 -.016 -.094",
    "host_ribs":".264 .79 0 0 .292 0 0 -.27",
    "host_lattice":".32 .58 0 -.46 0 0 .2 0",
    "can_foot":".26 .95 0 .19 .086 0 .149 -.297",
    "can_palm":".235 .62 0 .09 0 0 -.242 0",
}

# The road drops five metres toward the first landing. The higher
# terraces emerge above the mist. The indoor chancel has still air.
BANDS = [
    (".342 .387 .449 .033 -3.69 1.87 -.875 .161",.961),
    (".334 .377 .403 .023 -.75 2.17 -.72 .25",1.24),
    (".347 .33 .442 .014 -.53 1.48 .057 -.021",.84),
    (".328 .407 .441 .037 -2.05 2.25 -.92 .384",1.11),
    (".389 .401 .462 .027 -6.03 4.12 .67 .162",1.38),
    (".445 .383 .411 .025 -.529 1.28 .47 .31",.97),
]
ROAD = {
    "world.fog":".191 .227 .265 .0116",
    "world.ambient":".607 .727 .924 736",
    "world.skylight":".649",
    "world.sun":".359 .317 -.824 .805 .87 1 2320",
}

# The road spans twice the reach of a lantern in the stair galleries.
STREET_LAMP = ((6.11,3.18,1.25),(1,.553,.243,57840,11.76))
GALLERY_LAMP = ((9.2,5.3,2.41),(1,.453,.137,19834,7.36))


def contact(lines):
    marks=[]
    for row in lines:
        if ".model models/" not in row:
            continue
        key,file=row.split(".model ")
        value=SHADE.get(Path(file).stem)
        if value:
            marks.append(f"{key}.capsule_shadow {value}")
    lines.extend(marks)


def drift(site):
    band,lights=BANDS[site.index]
    site.lines.extend([f"world.mist {band}",f"world.halos {lights}"])
    if site.index==0:
        for i,row in enumerate(site.lines):
            field=row.partition(" ")[0]
            if field in ROAD:
                site.lines[i]=f"{field} {ROAD[field]}"
    contact(site.lines)
