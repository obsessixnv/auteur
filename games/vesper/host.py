"""The four orders guarding the road to Vesper Keep."""
from math import cos, pi, sin, tau
from pathlib import Path

from host_votary import votary as _votary
from host_beadle import beadle as _beadle
from host_hound import hound as _hound
from host_art import Host, art, bezier, paint, palm, swing, bead


def _pairs(*names):
    return [name for name in names for _ in range(2)]


# The first four humanoid parts are chest, face and two palm anchors.
_PARTS={
    "votary": ["pilgrim","hood","writ_l","writ_r",*_pairs("sleeve","gaunt","shoe","knee","shin"),
               "relic","tatters","tatters","mandible","train","fringe","fringe",
               *(["censer_chain"]*4),"thurible","maniple"],
    "singer": ["lattice","veil","psalm_l","psalm_r",*_pairs("arm","reed"),
               *(["stole"]*6),*_pairs("caul","pennant"),"corona"],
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
    "veil":(4,4.6,5.3),"psalm_l":(6,5,4),"psalm_r":(6,5,4),"lattice":(4,3.8,4),
    "snout":(10,.19,.037),"visor":(8,.69,.077),"gate":(5.3,.58,.087),
    "sanctus":(9.74,1.43,.197),"clasp":(2.4,.42,.059),
}


def _singer():
    m=Host()
    m.cut([(-.563,.243,.198,.047),(-.391,.126,.133,.063),(-.318,.086,.092,.076),
           (.052,.061,.068,.107),(.239,.223,.096,.051),(.437,.082,.107,.041)],
          ["brocade","gold","bone","ivory","brocade"],18)
    for s in (-1,1):
        for j in range(7):
            y=.263-.071*j
            w=.309-.036*j
            path=bezier((s*.017,y,.102),(s*(w+.15),y+.009,.069),
                        (s*(w+.016),y-.094,-.217),(s*(.035+.016*cos(j)),y-.125,-.184+.009*j),9)
            m.thread(path,[.02+.012*sin(pi*k/9) for k in range(10)],
                     "gold" if j in (0,6) else "ivory",5)
        m.thread([(s*.169,.263,.029),(s*.31,.282,.004),(s*.294,.149,-.039)],
                 [.087,.102,.049],"brocade",7)
    # Seven gold strings run between an open breastbone and a narrow waist.
    for j in range(7):
        x=(j-3)*.031
        m.thread([(x*1.3,.16,-.183),(x*.86,-.096,-.192),(x*.58,-.313,-.052)],.005,
                 "gold" if j%2==0 else "brass",4)
    for s in (-1,1):
        m.thread(bezier((s*.276,.21,.019),(s*.397,-.193,-.043),
                        (s*.194,-.311,-.093),(s*.037,-.364,-.103)),.009,"gold")
        m.gem((s*.196,-.239,-.063),.024,.071,"brass")
    # Seven rising pitches under a length of tied mourning cord.
    for j in range(7):
        x=(j-3)*.031
        length=.142+.039*j
        m.thread([(x,.208,.122),(x,.117,.141),(x,-length,.17)],.006,"brass",4)
        m.gem((x,-length,.17),.012,.024,"edge")
    m.gem((0,.032,-.109),.056,.184,"fire")
    m.save("lattice","Open ribs of a death choir with a pale chime inside")
    m=Host()
    m.pleat([(-.316,.171,.133,.091),(-.231,.192,.157,.068),(-.167,.203,.146,.062),
             (-.094,.208,.159,.053),(-.014,.196,.163,.054),(.061,.198,.172,.051),
             (.122,.203,.191,.047),(.183,.19,.196,.041),(.248,.162,.148,.023),
             (.278,.127,.121,.011),(.319,.051,.041,0)],"brocade",26,depth=.009)
    # A mouth sealed behind seven strings. Fired porcelain catches
    # the blue light, leaving the skin above the upper lip unlit.
    m.cut([(-.194,.036,.041,-.137),(-.168,.069,.061,-.141),
           (-.123,.091,.069,-.143),(-.086,.096,.073,-.147),(-.049,.116,.077,-.141),
           (.009,.129,.072,-.133),(.051,.131,.079,-.131),(.11,.137,.077,-.125),
           (.169,.115,.062,-.117),(.189,.068,.051,-.096)],"china",20)
    m.orb((0,-.093,-.206),(.039,.071,.023),"jet",11,6)
    m.orb((0,-.097,-.219),(.025,.055,.011),"fire",9,5)
    m.thread([(0,.114,-.194),(0,.018,-.224),(0,-.024,-.236)],
             [.009,.014,.021],"ivory",7)
    for s in (-1,1):
        m.thread([(s*.021,.052,-.217),(s*.057,.056,-.207),
                  (s*.109,.063,-.176)],[.01,.018,.006],"jet",6)
        m.thread([(s*.031,.052,-.224),(s*.056,.054,-.224),
                  (s*.093,.059,-.196)],[.004,.006,.003],"fire",5)
        m.thread([(s*.067,.04,-.203),(s*.054,.008,-.199),
                  (s*.061,-.047,-.207),(s*.041,-.089,-.218)],
                 [.004,.002,.003,.001],"gold",4)
    for s in (-1,1):
        m.thread(bezier((0,.276,-.076),(s*.23,.148,-.16),
                        (s*.183,-.057,-.199),(s*.056,-.251,-.11),11),.027,"ivory",6)
        for k in range(4):
            x=(k+.39)*.033
            m.thread([(s*x,.204,-.154),(s*x,.077,-.233),(s*x,-.069,-.241),
                      (s*(x+.032),-.292-.089*sin(k*2),-.146)],
                     [.008,.006,.007,.004],"brass" if k%2 else "silk",4)
    m.thread([(-.203,.153,-.013),(0,.181,-.214),(.203,.153,-.013)],.019,"gold")
    for j in range(7):
        a=(j-3)*.045
        m.thread([(a*.87,.186,-.197),(a,.236,-.112),(a*1.173,.297,.008)],
                 [.017,.011,.009],"gold" if j%2 else "ivory")
        m.gem((a*.87,.19,-.201),.019,.031,"brass")
    for side in (-1,1):
        for j in range(2):
            path=bezier((side*.136,.114,-.146),(side*(.21+.047*j),-.17,-.132),
                        (side*.226,-.261,-.043),(side*.23,-.369-.107*j,.114),8)
            m.thread(path,.009,"brass",4)
            m.gem(path[-1],.017,.041,"ivory")
    m.save("veil","A silent porcelain mouth behind strings of drawn metal")
    for i,(name,length) in enumerate((("arm",.493),("reed",.548))):
        m=Host()
        for s in (-1,1):
            m.thread([(s*.031,.038,0),(s*.046,-.071,0),(s*.024,-.272,.014),
                      (s*.029,-length+.055,0),(s*.022,-length,0)],
                     [.034,.031,.019,.033,.021],"bone" if i else "ivory",6)
        m.cut([(-length,.071,.068,0),(-length+.04,.08,.079,0),(-length+.068,.068,.065,0)],
              ["brass","gold"],12)
        m.ring(-length*.411,.051,.043,.039,"braid",n=10,edge="gold")
        m.save(name,"A double reed with gold cuffs")
    palm("psalm_l",-1,True)
    palm("psalm_r",1,True)
    for name,w,h,d in (("stole",.171,1.087,-.227),("caul",.149,1.55,.38),("pennant",.133,.692,.131)):
        m=Host()
        m.rag(w,h,d,"brocade")
        m.gem((0,-h+.069,d),.024,.103,"gold")
        m.save(name,"Frayed white silk falling from a band of gilt")
    m=Host()
    m.circlet((0,0,0),.354,.011,"gold",n=39,sides=5)
    m.circlet((0,0,0),.321,.008,"brass",n=39,sides=4)
    for i in range(13):
        x,y=swing(tau*i/13)
        m.thread([(.286*x,.286*y,0),(.362*x,.362*y,0),(.442*x,.442*y,0)],
                 [.008,.023,.003],"ivory",5)
        bead(m,(.329*x,.329*y,-.013),.013,"edge")
    m.save("corona","Thirteen wicks in a narrow golden circlet")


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
