"""The Widow in the Hull, an articulated solo encounter for Shroudtide.

All dimensions are metres. The matching rig and same-frame attachments live
in widow.ts. Models used by several limbs share geometry and material maps.
"""
from functools import partial as widPartial
from widow_bodice import (
    widHaunch, widBodice, widNiche, widHeart, widLatch, widSabot, widApron,
)
from widow_dye import widPatina
from widow_limbs import (
    widHaunchBone, widShank, widToe, widShoulder, widForearm, widClasp, widPincer, widOar,
)
from widow_mask import widMask, widJaw, widLens, widReef, widCowl, widDiadem
from widow_wreck import widKeel, widHull, widDrape, widVeil, widSleeve


# The first ID is always the primary placement. Use the same origin in all
# instances of each long bone, including the opposite side of the body.
widPieces = (
    ((600,), "haunch", widHaunch, "Salt crust on a crab carapace"),
    ((601,), "bodice", widBodice, "Black fluted corset and pleated ruff"),
    ((602,), "niche", widNiche, "Exposed valves below the whalebone"),
    ((603,), "heart", widHeart, "Salt crystals caught in a dark iron tow ring"),
    ((604,), "latch_port", widPartial(widLatch,-1), "Port ribs of the reliquary"),
    ((605,), "latch_star", widPartial(widLatch,1), "Starboard ribs of the reliquary"),
    ((606,), "sabot_port", widPartial(widSabot,-1), "Broken port stays of the corset"),
    ((607,), "sabot_star", widPartial(widSabot,1), "Broken starboard stays of the corset"),
    ((608,), "apron", widApron, "An embroidered mourning gown"),
    ((609,), "hem", widPartial(widApron,True), "Split hem with frayed lower edge"),
    ((610,), "mask", widMask, "Slipped porcelain with a fractured glaze"),
    ((611,), "jaw", widJaw, "Hinged chin and baleen filter"),
    ((612,), "lens", widLens, "Two sea glass pupils"),
    ((613,), "reef", widReef, "A brittle star and a colony of barnacles"),
    ((614,), "cowl", widCowl, "The gathered peak of a funeral veil"),
    ((615,), "diadem", widDiadem, "Pierced comb made of whale jaw and iron"),
    ((616,), "veil_port", widPartial(widVeil,-1), "Port hem of the torn veil"),
    ((617,), "veil_star", widPartial(widVeil,1), "Starboard hem of the torn veil"),
    ((620,625), "upper", widShoulder, "Spiny mantle and upper arm"),
    ((621,626), "lower", widForearm, "Flukes on a lacquered gauntlet"),
    ((622,), "grip", widClasp, "Four segmented fingers around the shaft"),
    ((623,), "oar", widOar, "Whalebone sounding hook bound onto a broken oar"),
    ((624,629), "sleeve", widSleeve, "Split funeral sleeve"),
    ((627,), "palm", widPincer, "Fixed side of the crusher claw"),
    ((628,), "thumb", widPartial(widPincer,True), "Moving side of the crusher claw"),
    (range(630,648,3), "coxa", widHaunchBone, "Toothed arch of a walking leg"),
    (range(631,648,3), "stilt", widShank, "Curved stilt with a reverse spur"),
    (range(632,648,3), "toe", widToe, "Two pointed toes and a heel spur"),
    ((650,), "keel", widKeel, "Vertebrae growing through a split oak keel"),
    ((651,), "hull_port", widPartial(widHull,-1), "Port frames from the wreck of a whaler"),
    ((652,), "hull_star", widPartial(widHull,1), "Starboard frames from the wreck of a whaler"),
    ((653,), "drape_port", widPartial(widDrape,-1), "The torn sail hanging to port"),
    ((654,), "drape_star", widPartial(widDrape,1), "The torn sail hanging to starboard"),
)


def art(models):
    widPatina(models)
    for _, name, make, description in widPieces:
        make().write(models,"wid_"+name,description)


def place(site):
    for ids,name,_,_ in widPieces:
        for i in ids:
            options = {}
            if name=="heart":
                options = dict(glow=(1.68,3.03,4.59),mask=True,light=(.32,.81,1,510,1.83))
            elif name=="lens":
                options = dict(glow=(1.1,2.4,2.8),mask=True)
            site.body(i,"wid_"+name,**options)
            if name=="toe":
                site.lines.append(f"{i}.capsule_shadow .081 .73 0 -.062 .087 0 -.091 -.163")
