"""The four orders guarding the road to Vesper Keep."""
from pathlib import Path

from host_votary import votary as _votary
from host_beadle import beadle as _beadle
from host_hound import hound as _hound
from host_art import art, paint
from host_singer import singer as _singer


def _pairs(*names):
    return [name for name in names for _ in range(2)]


# The first four humanoid parts are chest, face and two palm anchors.
_PARTS={
    "votary": ["pilgrim","hood","writ_l","writ_r",*_pairs("sleeve","gaunt","shoe","knee","shin"),
               "relic","tatters","tatters","mandible","train","fringe","fringe",
               *(["censer_chain"]*4),"thurible","maniple"],
    "singer": ["lattice","veil","psalm_l","psalm_r",*_pairs("arm","reed"),
               *(["stole","shred"]*3),*_pairs("caul","pennant"),"corona",
               "harp_l","harp_r","fan_l","fan_r","lip","chime"],
    "beadle": ["gate","visor","fist_l","fist_r",*_pairs("mantle","cuff","sabat","stock","greave"),
               "winder","crown",*_pairs("carillon","tabard"),
               "cuirass_l","cuirass_r","clasp","sanctus","hammer","hammer"],
    "hound": ["ribs","snout","jaw","pelvis","hound_arm_l","hound_arm_r","haunch_l","haunch_r",
              *_pairs("radius","shank"),*(["pad"]*4),"tail","switch",
              "pastern_l","pastern_r","hock","hock","collar"],
}
_GLOW={
    "hood":(8,.46,.045),"relic":(5,.24,.062),
    "censer_chain":(3.21,.586,.104),"thurible":(7.5,1.48,.24),
    "veil":(1.63,4.17,6.42),"lip":(1.26,3.48,5.61),"lattice":(.81,2.77,3.87),
    "psalm_l":(1.74,4.39,6.06),"psalm_r":(1.74,4.39,6.06),
    "harp_l":(.93,2.57,3.99),"harp_r":(.93,2.57,3.99),
    "fan_l":(1.48,3.42,5.11),"fan_r":(1.48,3.42,5.11),
    "corona":(1.57,3.79,5.26),"chime":(1.63,4.63,7.41),
    "snout":(10,.19,.037),"visor":(8,.69,.077),"gate":(5.3,.58,.087),
    "sanctus":(9.74,1.43,.197),"clasp":(2.4,.42,.059),
}


def build(root:Path,lines:list[str],enemies:list[dict]):
    """Share one generated model of each part across every district."""
    if not enemies:
        return
    art.MODELS=root/"models"
    art.MODELS.mkdir(exist_ok=True,parents=True)
    if not all((art.MODELS/("host_pall"+s+".png")).exists() for s in ("","-relief","-finish")):
        paint()
    for kind,sculpt in (("votary",_votary),("singer",_singer),("hound",_hound),("beadle",_beadle)):
        if any(e["kind"]==kind for e in enemies):
            if not all((art.MODELS/("host_"+name+".gltf")).exists() for name in _PARTS[kind]):
                sculpt()
    for i,e in enumerate(enemies):
        lines.append(f"value.e{i}_light 1")
        for j,name in enumerate(_PARTS[e["kind"]]):
            ident=10000+100*i+j
            lines += [f"{ident}.body static",f"{ident}.collision off",f"{ident}.shape ball .035",
                      f"{ident}.position 0 -29 0",f"{ident}.model models/host_{name}.gltf"]
            if name in _GLOW:
                lines.append(f"{ident}.emission {art.numbers(_GLOW[name])} mask")
                lines.append(f"{ident}.fade e{i}_light")
