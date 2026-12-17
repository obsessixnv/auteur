"""The four orders guarding the road to Vesper Keep."""
from math import cos, pi, sin, tau
from pathlib import Path

from host_votary import votary as _votary
from host_walk import legs as _legs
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
    "beadle": ["gate","visor",*_pairs("fist","mantle","cuff","sabat","stock","greave"),
               "winder","crown",*_pairs("carillon","tabard")],
    "hound": ["ribs","snout","jaw","pelvis","hound_arm_l","hound_arm_r","haunch_l","haunch_r",
              *_pairs("radius","shank"),*(["pad"]*4),"tail","switch",
              "pastern_l","pastern_r","hock","hock","collar"],
}
_GLOW={
    "hood":(8,.46,.045),"relic":(5,.24,.062),
    "censer_chain":(3.21,.586,.104),"thurible":(7.5,1.48,.24),
    "veil":(4,4.6,5.3),"psalm_l":(6,5,4),"psalm_r":(6,5,4),"lattice":(4,3.8,4),
    "snout":(10,.19,.037),"visor":(8,.69,.077),"gate":(4,.39,.042),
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


def _beadle():
    _legs(True)
    m=Host()
    m.cut([(-.615,.411,.328,.016),(-.516,.371,.282,.037),(-.457,.373,.296,.043),
           (-.406,.382,.318,.041),(-.218,.466,.329,.031),(.043,.521,.37,.036),
           (.112,.552,.39,.051),(.269,.587,.361,.057),(.321,.544,.323,.078),(.412,.251,.193,.026)],
          ["night","gold","brass","black","iron","brass","iron","brass","iron"],32,8)
    # A ribbed portcullis with a banked furnace set behind it.
    m.orb((0,-.034,-.311),(.259,.291,.073),"jet",16,7)
    for k in range(5):
        x=(k-2)*.064
        m.gem((x,-.017,-.364),.042,.193-.032*abs(k-2),"ember")
    for i in range(7):
        x=(i-3)*.071
        m.thread([(x,.22,-.324),(x,.105,-.392),(x,-.126,-.408),(x,-.254,-.349)],
                 [.027,.019,.021,.029],"brass" if i%2 else "iron")
    for s in (-1,1):
        for j in range(4):
            path=bezier((s*.201,.136-.099*j,-.346),(s*.316,.158-.09*j,-.355),
                        (s*.434,.18-.091*j,-.268),(s*.49,.244-.085*j,-.074),5)
            m.thread(path,.027,"gold" if j%2 else "brass")
        m.thread([(s*.247,.283,.294),(s*.337,.067,.361),(s*.129,-.368,.352)],.049,"brass")
    for s in (-1,1):
        chain=bezier((s*.427,.06,-.194),(s*.53,-.351,-.223),
                     (s*.169,-.432,-.466),(0,-.341,-.373),12)
        m.thread(chain,.017,"brass")
        for pos in chain[1::2]:
            m.orb(pos,(.027,.041,.027),"gold",6,4)
        m.thread([(s*.174,.208,-.338),(s*.211,-.157,-.412),(s*.081,-.297,-.394)],
                 [.036,.029,.017],"iron")
    m.circlet((0,-.335,-.368),.084,.019,"gold",n=13,sides=5)
    m.gem((0,-.341,-.383),.043,.061,"iron")
    for s in (-1,1):
        # Paired lancets above the grate, scalloped below the boss.
        for j in range(4):
            w=.253+.061*j
            m.thread([(s*w,.297,-.28+.012*j),(s*w,.211,-.33+.019*j),
                      (s*(w+.023),.177,-.351+.027*j)],
                     [.022,.018,.008],"patina",5)
            bead(m,(s*w,.258,-.326+.021*j),.017,"gold")
        m.thread([(s*.371,.166,.295),(s*.329,.042,.401),
                  (s*.216,-.214,.379),(0,-.315,.382)],.025,"patina")
    m.ring(-.459,.407,.343,.066,"braid",z=.032,n=24,edge="gold")
    m.ring(-.566,.412,.341,.052,"leather",z=.028,n=24,edge="brass")
    m.save("gate","The gate keeper's cage breastplate with embers behind a grille")
    m=Host()
    m.cut([(-.234,.184,.182,.036),(-.139,.223,.223,0),(.141,.221,.213,0),
           (.171,.262,.241,0),(.213,.228,.218,.019),(.273,.136,.152,.04),(.297,.074,.079,.042)],
          ["brass","iron","gold","patina","brass","edge"],24)
    for s in (-1,1):
        m.thread([(s*.018,.045,-.208),(s*.091,.052,-.214),(s*.177,.088,-.138)],
                 [.023,.033,.013],"jet",6)
        m.thread([(s*.039,.049,-.229),(s*.091,.048,-.239),(s*.151,.071,-.175)],
                 [.009,.014,.004],"ember")
        m.thread([(s*.051,.063,-.223),(s*.109,.099,-.22),(s*.209,.134,-.101)],
                 [.019,.031,.014],"gold")
    for k in range(5):
        x=(k-2)*.054
        m.thread([(x,.014,-.221),(x,-.071,-.233),(x,-.172,-.182)],
                 [.014,.026,.014],"brass")
    for s in (-1,1):
        m.thread([(s*.126,.214,-.154),(s*.215,.104,-.049),
                  (s*.226,-.083,-.116),(s*.111,-.19,-.163)],.022,"gold")
        m.thread([(s*.209,.093,-.112),(s*.238,.261,.011),(s*.116,.349,.062)],
                 [.045,.024,.004],"brass")
        for j in range(3):
            x=s*(.036+.059*j)
            m.thread([(x,.133,-.238+.028*j),(x*.87,.238,-.192+.027*j),
                      (x*.47,.304,-.067)],[.015,.026,.011],"iron")
        for j in range(4):
            bead(m,(s*(.212-.008*j),-.035-.026*j,-.087-.013*j),.011,"edge")
        m.thread([(s*.221,.027,-.058),(s*.216,-.084,-.092),(s*.153,-.211,-.116)],
                 [.026,.036,.01],"iron",6)
    m.ring(.171,.261,.24,.047,"braid",n=24,edge="gold")
    m.gem((0,.127,-.23),.029,.056,"patina")
    m.save("visor","A low iron visor cut with two glowing slots")
    m=Host()
    m.cut([(-.198,.161,.156,.019),(-.116,.201,.198,.013),(.074,.21,.206,.029),
           (.146,.164,.158,.019),(.184,.111,.108,0)],["brass","iron","brass","black"],15)
    for i in range(4):
        x=(i-1.5)*.103
        m.thread([(x,.098,-.103),(x,.016,-.171),(x,-.124,-.142),(x,-.187,-.072),(x,-.11,.066)],
                 [.046,.066,.059,.053,.039],"brass" if i%2 else "gold",7)
        m.gem((x,-.027,-.219),.021,.046,"iron")
        bead(m,(x,.037,-.229),.017,"patina")
        m.thread([(x-.039,-.093,-.201),(x,-.101,-.218),
                  (x+.039,-.093,-.201)],.009,"iron",4)
    m.save("fist","A fist of four overlapping bronze knuckle plates")
    for i,name in enumerate(("mantle","cuff")):
        m=Host()
        length=(.673,.719)[i]
        m.cut([(v*length,w,w*.96,0) for v,w in
               ((-1.04,.121),(-.917,.138),(-.821,.173),(-.78,.197),(-.657,.178),
                (-.34,.138),(-.15,.161),(.051,.143))],
              ["iron","brass","gold","iron","brass","night","iron"],20,5)
        m.ring(-length*.783,.201,.194,.054,"braid",n=18,edge="brass")
        for k in range(6):
            x,z=swing(tau*k/6)
            m.thread([(.168*x,-length*.21,.169*z),(.163*x,-length*.51,.164*z),
                      (.203*x,-length*.745,.192*z)],.019,"patina" if i else "brass",5)
        m.save(name,"Folded arm plates under the bell harness")
    m=Host()
    m.cut([(-.324,.341,.351,0),(-.287,.361,.364,0),(-.246,.359,.36,0),(-.203,.304,.301,0),
           (.056,.247,.251,.014),(.216,.229,.237,.016),(.289,.148,.129,.019),(.348,.062,.059,.03)],
          ["iron","edge","gold","patina","brass","gold","brass"],28)
    for i in range(8):
        x,z=swing(tau*i/8)
        m.thread([(.317*x,-.228,.317*z),(.253*x,.037,.253*z),(.223*x,.184,.223*z)],
                 [.023,.016,.022],"gold" if i%2 else "brass")
        m.gem((.293*x,-.113,.293*z),.036,.073,"iron")
    for s in (-1,1):
        m.thread(bezier((0,.297,-.124),(s*.163,.206,-.184),
                        (s*.168,-.28,-.306),(0,-.192,-.313),7),.014,"gold")
    m.gem((0,-.092,-.304),.061,.132,"iron")
    m.gem((0,-.092,-.357),.021,.067,"brass")
    for y,r,h in ((-.202,.316,.034),(.167,.241,.029),(-.294,.374,.013)):
        m.ring(y,r,r,h,"braid",n=28,edge="gold")
    for k in range(10):
        a,b=tau*k/10,tau*(k+1)/10
        curve=[]
        for j in range(7):
            t=j/6
            x,z=swing(a+(b-a)*t)
            y=-.186+.232*sin(t*pi)
            r=.315-.208*(y+.186)
            curve.append((r*x,y,r*z))
        m.thread(curve,.008,"iron",4)
        bead(m,curve[3],.019,"gold")
    m.save("carillon","A broad tolling bell with a frieze of pointed arches")
    for i,name in enumerate(("winder","crown")):
        m=Host()
        r=.172 if i==0 else .088
        m.thread([(0,0,0),(0,.82*r,0),(0,2.4*r,0)],[r*.36,r*.29,r*.31],"gold",7)
        for s in (-1,1):
            m.circlet((s*.947*r,2.849*r,0),r,r*.22,"brass",n=13,sides=5)
        m.gem((0,1.091*r,0),.32*r,.62*r,"edge")
        m.circlet((0,3.54*r,0),.554*r,.151*r,"gold",n=11,sides=4)
        for s in (-1,1):
            m.thread([(0,3.99*r,0),(s*1.47*r,3.844*r,0),(s*2.084*r,2.104*r,0)],
                     [.21*r,.143*r,.035*r],"gold")
            m.gem((s*1.46*r,3.816*r,0),.271*r,.394*r,"iron")
        m.save(name,"A double-bowed winding key")
    m=Host()
    m.rag(.231,.728,-.144,"ruby")
    m.save("tabard","A red silk tasset under the heavy gate")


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
