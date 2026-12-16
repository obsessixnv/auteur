"""The four orders guarding the road to Vesper Keep."""
from math import cos, pi, sin, tau
from pathlib import Path

from host_art import Host, art, bezier, paint, palm, swing


def _pairs(*names):
    return [name for name in names for _ in range(2)]


# The first four humanoid parts are chest, face and two palm anchors.
_PARTS={
    "votary": ["pilgrim","hood","writ_l","writ_r",*_pairs("sleeve","gaunt","shoe","knee","shin"),
               "relic","tatters","tatters"],
    "singer": ["lattice","veil","psalm_l","psalm_r",*_pairs("arm","reed"),
               *(["stole"]*6),*_pairs("caul","pennant"),"corona"],
    "beadle": ["gate","visor",*_pairs("fist","mantle","cuff","sabat","stock","greave"),
               "winder","crown",*_pairs("carillon","tabard")],
    "hound": ["ribs","snout","jaw","pelvis",*(["haunch"]*4),*(["shank"]*4),
              *(["pad"]*4),"tail","switch"],
}
_GLOW={
    "hood":(6,.12,.02),"relic":(4,.22,.03),
    "veil":(4,4.6,5.3),"psalm_l":(6,5,4),"psalm_r":(6,5,4),"lattice":(4,3.8,4),
    "snout":(11,.13,.024),"visor":(10,.72,.035),"gate":(4,.29,.02),
}


def _legs(heavy):
    name="sabat" if heavy else "shoe"
    h=.168 if heavy else .096
    r=.16 if heavy else .092
    m=Host()
    levels=[(-h,1.14,1.71,-.51),(-h*.73,1.17,1.75,-.53),(-h*.34,1.02,1.59,-.41),
            (.013,.96,1.4,-.23),(.077,.88,1.02,0),(.138,.91,.94,.062)]
    m.cut([(y,w*r,d*r,z*r) for y,w,d,z in levels],
          ["iron","brass","iron","brass","black"] if heavy else ["black","brass","night","silk","black"],9)
    for i in range(3 if heavy else 2):
        z=(-1.73+.54*i)*r
        m.thread([(-r*.76,-.22*h,z),(0,.031*i,z-r*.18),(r*.76,-.22*h,z)],
                 .021 if heavy else .012,"gold" if heavy else "brass")
    m.save(name,"A battered sabaton with a rolled welt")
    for j in range(2):
        m=Host()
        length=(.602,.581)[j] if heavy else (.457,.441)[j]
        width=(.174,.132)[j] if heavy else (.092,.071)[j]
        m.cut([(v*length,width*d,width*d,0) for v,d in
               ((-1.071,.86),(-.913,1),(-.84,.93),(-.613,.87),(-.32,1.15),(-.182,1.21),(.063,.94))],
              (["iron","gold","brass","iron","edge","brass"] if heavy else
               ["night","silk","black","silk","night","black"]),9)
        if heavy:
            m.orb((0,-.09,-width*.88),(.102,.133,.066),"brass",7,4)
        m.save((("stock","greave") if heavy else ("knee","shin"))[j],
               "An articulated layer of the walking habit")


def _votary():
    _legs(False)
    m=Host()
    m.cut([(-.643,.346,.278,.046),(-.472,.301,.238,.024),(-.323,.21,.174,.017),
           (-.264,.216,.188,.014),(-.19,.201,.154,0),(.077,.245,.173,0),
           (.228,.286,.179,.048),(.333,.207,.166,.024),(.411,.118,.128,-.035)],
          ["silk","silk","night","brass","silk","silk","night","black"],23,9)
    for j in range(3):
        path=[(.233*sin(tau*i/19),-.251+j*.025+.042*sin(tau*i/19+1.4),.183*cos(tau*i/19))
              for i in range(20)]
        m.thread(path,.013,"brass" if j==2 else "black")
    for side in (-1,1):
        m.thread([(side*.19,.28,.132),(side*.249,.137,.141),(side*.04,-.233,.178),
                  (-side*.181,-.372,.192)],.021,"night")
        m.thread([(side*.081,.292,-.116),(side*.138,.061,-.175),
                  (side*.097,-.166,-.168),(side*.153,-.493,-.181)],.016,"night")
    for j in range(5):
        x=(j-2)*.084
        m.thread([(x*.8,.174,.149),(x,-.211,.191),(x*1.27,-.408,.254),
                  (x*1.55,-.702+.038*sin(j),.346)],[.018,.027,.014,.006],"night")
        m.gem((x*1.27,-.411,.251),.023,.047,"brass")
    m.save("pilgrim","Grey penitential habit with crossed cords")
    m=Host()
    m.cut([(-.271,.213,.183,.034),(-.199,.263,.236,.043),(-.093,.218,.193,.058),
           (.041,.191,.179,.081),(.189,.147,.129,.117),(.266,.071,.089,.198),(.304,.019,.027,.29)],
          ["night","silk","silk","silk","silk","night"],16,7)
    m.orb((0,-.016,-.095),(.154,.204,.137),"jet",11,7)
    for s in (-1,1):
        m.thread(bezier((s*.005,.211,.024),(s*.261,.128,-.123),
                        (s*.137,-.13,-.246),(s*.131,-.258,-.168),9),.033,"silk",6)
        # Two little pinpricks of light between the cloth and crumbling jaw.
        m.gem((s*.062,-.023,-.226),.009,.022,"ember")
        m.thread([(s*.121,-.054,-.171),(s*.086,-.073,-.209),
                  (s*.054,-.103,-.211),(s*.012,-.093,-.237)],
                 [.029,.018,.032,.024],"bone",6)
        for k in range(4):
            x=s*(.012+.019*k)
            z=-.231+.008*k
            m.thread([(x,-.099,z),(x+.003,-.129-.016*(k==2),z-.004)],
                     [.011,.007],"ivory",4)
        m.thread([(s*.111,-.093,-.172),(s*.077,-.174,-.209),(s*.01,-.196,-.209)],
                 [.013,.019,.012],"bone")
        m.thread([(s*.104,-.041,-.183),(s*.091,-.084,-.217),(s*.097,-.203,-.164)],
                 [.014,.009,.003],"lacquer")
    m.thread([(0,-.013,-.225),(0,-.073,-.251),(0,-.103,-.239)],
             [.008,.025,.013],"bone")
    for j in range(4):
        # Water-stained winding sheet pulled taut over both eyes.
        def binding(u,v):
            x=u*2-1
            return (.161*x,-.018+.046*j+.067*v+.033*x*sin(3*j)+.016*sin(7*u),
                    -.228+.123*x*x+.026*j+.012*cos(v*5+u))
        m.grid(binding,9,3,"silk",back=True)
        m.thread([binding(i/12,.05) for i in range(13)],.007,"night",4)
        for k in range(4):
            x=.16+.215*k
            m.thread([binding(x,.21),binding(x+.039,.56)],.005,"brass",4)
    for k in range(5):
        x=(k-2)*.034
        m.thread([(x,.154,-.153),(x+.011,.133,-.177),
                  (x-.012,.067,-.233),(x+.009,-.031-.034*(k%2),-.241)],
                 [.009,.006,.003,.002],"night",4)
    m.save("hood","A slumped hood and three dirty blindfolds over the hollows")
    m=Host()
    m.cut([(-.485,.157,.147,0),(-.459,.161,.158,0),(-.418,.149,.143,0),
           (-.26,.092,.098,0),(-.118,.114,.13,0),(.024,.146,.133,0),(.106,.061,.057,0)],
          ["night","brass","silk","silk","silk","night"],13,5)
    m.save("sleeve","Fluted sleeve with a taut iron binding")
    m=Host()
    m.cut([(-.51,.059,.054,0),(-.413,.052,.054,.013),(-.319,.043,.045,.009),
           (-.164,.061,.058,0),(-.084,.07,.07,0),(.042,.071,.071,0)],
          ["iron","silk","bone","night","black"],8)
    for k in (-1,1):
        m.thread([(k*.047,-.076,0),(k*.039,-.31,-.025),(k*.032,-.489,-.032)],.014,"bone")
    m.save("gaunt","Exposed forearm bones between black bindings")
    palm("writ_l",-1)
    palm("writ_r",1)
    m=Host()
    m.orb((0,0,0),(.14,.223,.118),"ivory",11,7)
    for i in range(2):
        m.thread([((.137+.015*i)*sin(tau*j/21),(.211+.021*i)*cos(tau*j/21),-.055+.05*i)
                  for j in range(22)],.014,"gold" if i else "brass")
    for s in (-1,1):
        m.thread([(s*.025,.197,-.064),(s*.011,.144,-.091),
                  (s*.014,.063,-.117),(s*.009,-.071,-.125),(s*.016,-.167,-.079)],
                 [.004,.01,.016,.009,.004],"ember")
        m.orb((s*.059,.046,-.108),(.034,.027,.011),"jet",7,4)
        m.thread([(s*.059,.039,-.112),(s*.041,-.044,-.117),(s*.065,-.098,-.098)],
                 [.014,.008,.003],"lacquer")
    m.gem((0,.241,0),.026,.079,"brass")
    m.save("relic","Cracked porcelain reliquary with a glowing cleft")
    m=Host()
    m.rag(.235,.793,-.188,"silk",13)
    for j in range(3):
        x=(j-1)*.059
        m.thread([(x*.42,-.01,-.031),(x*.87,-.264,-.105),(x,-.511,-.174),
                  (x*1.1,-.697-.075*cos(3*j),-.216)],
                 [.009,.007,.006,.003],"night")
    m.gem((.073,-.453,-.135),.022,.058,"brass")
    m.save("tatters","One torn front of the penitent's habit")


def _singer():
    m=Host()
    m.cut([(-.563,.243,.198,.047),(-.391,.126,.133,.063),(-.318,.086,.092,.076),
           (.052,.061,.068,.107),(.239,.223,.096,.051),(.437,.082,.107,.041)],
          ["brocade","gold","bone","ivory","brocade"],12)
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
    m.gem((0,.032,-.109),.056,.184,"fire")
    m.save("lattice","Open ribs of a death choir with a pale chime inside")
    m=Host()
    m.cut([(-.316,.171,.133,.091),(-.167,.203,.146,.062),(-.014,.196,.163,.054),
           (.183,.19,.196,.041),(.278,.127,.121,.011),(.319,.051,.041,0)],
          ["brocade","brocade","brocade","brocade","gold"],16,6)
    m.orb((0,.023,-.113),(.127,.218,.102),"fire",13,8)
    for s in (-1,1):
        m.thread(bezier((0,.276,-.076),(s*.23,.148,-.16),
                        (s*.183,-.057,-.199),(s*.056,-.251,-.11),11),.027,"ivory",6)
        for k in range(4):
            x=(k+.39)*.033
            m.thread([(s*x,.204,-.154),(s*x,.077,-.218),(s*x,-.069,-.212),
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
    m.save("veil","A luminous blank behind a blindfold of drawn metal")
    for i,(name,length) in enumerate((("arm",.493),("reed",.548))):
        m=Host()
        for s in (-1,1):
            m.thread([(s*.031,.038,0),(s*.046,-.071,0),(s*.024,-.272,.014),
                      (s*.029,-length+.055,0),(s*.022,-length,0)],
                     [.034,.031,.019,.033,.021],"bone" if i else "ivory",6)
        m.cut([(-length,.071,.068,0),(-length+.04,.08,.079,0),(-length+.068,.068,.065,0)],
              ["brass","gold"],8)
        m.save(name,"A double reed with gold cuffs")
    palm("psalm_l",-1,True)
    palm("psalm_r",1,True)
    for name,w,h,d in (("stole",.171,1.087,-.227),("caul",.149,1.55,.38),("pennant",.133,.692,.131)):
        m=Host()
        m.rag(w,h,d,"brocade")
        m.gem((0,-h+.069,d),.024,.103,"gold")
        m.save(name,"Frayed white silk falling from a band of gilt")
    m=Host()
    m.circlet((0,0,0),.354,.016,"gold",n=29,sides=5)
    for i in range(13):
        x,y=swing(tau*i/13)
        m.thread([(.286*x,.286*y,0),(.362*x,.362*y,0),(.442*x,.442*y,0)],
                 [.008,.027,.003],"ivory",4)
    m.save("corona","Thirteen wicks in a narrow golden circlet")


def _hound():
    m=Host()
    m.thread([(0,.011,-.428),(0,.121,-.278),(0,.172,-.074),(0,.119,.133),(0,.021,.409)],
             [.129,.128,.081,.072,.054],"lacquer",8)
    for i in range(8):
        z=-.327+.086*i
        y=.176-.052*(i-3)**2/12
        w=.222-.012*i
        m.orb((0,y,z),(.066,.067,.053),"ivory",7,4)
        for s in (-1,1):
            path=bezier((0,y,z),(s*(w+.113),y-.027,z-.044),(s*w,-.213+.013*i,z),
                        (s*.034,-.226+.031*i,z+.124),8)
            m.thread(path,[.015+.016*(1-k/8) for k in range(9)],
                     "bone" if i%3 else "ivory",5)
    m.thread([(0,-.165,-.284),(0,-.187,-.117),(0,-.105,.085),(0,.021,.239)],
             [.067,.067,.052,.021],"lacquer",6)
    for j in range(6):
        z=-.292+j*.102
        m.thread([(0,.137,z),(0,.229,z+.038),(.018*sin(j),.302-.019*j,z+.126)],
                 [.039,.027,.005],"bone")
    for side in (-1,1):
        for k in range(3):
            path=bezier((side*.178,.127,-.256+k*.067),(side*.289,.003,-.127),
                        (side*.168,-.201,.206),(side*.107,.104,.382-.027*k),8)
            m.thread(path,.009+.003*k,"lacquer" if k%2 else "iron")
    m.save("ribs","An arched wet spine beneath eight exposed pairs of ribs")
    m=Host()
    m.cut([(-.096,.114,.139,-.04),(-.038,.171,.221,-.067),(.041,.177,.212,-.031),
           (.139,.156,.162,-.022),(.196,.081,.079,.011)],
          ["bone","ivory","ivory","bone"],11)
    # Two cracked nasal ridges and a pair of receding voids. The tongue
    # hangs beneath them on its own hinge, visible even at mid-distance.
    m.thread([(0,.036,-.074),(0,.021,-.207),(0,-.009,-.323),(0,-.041,-.451)],
             [.116,.099,.087,.051],"bone",8)
    for s in (-1,1):
        m.thread([(s*.047,-.044,-.452),(s*.039,-.021,-.428),(s*.047,.019,-.346)],
                 [.024,.028,.007],"jet",6)
        m.thread([(s*.109,.108,-.128),(s*.072,.082,-.219),
                  (s*.047,.059,-.376),(s*.017,-.024,-.486)],
                 [.027,.041,.016,.005],"ivory",6)
        m.thread([(s*.103,.094,.016),(s*.159,.151,.096),(s*.183,.124,.244)],
                 [.063,.042,.006],"bone",6)
        m.thread([(s*.126,.104,.013),(s*.158,.204,.079),(s*.141,.219,.176)],
                 [.032,.022,.004],"ivory",5)
        m.orb((s*.116,.047,-.165),(.061,.077,.054),"jet",9,5)
        m.thread([(s*.12,.063,-.218),(s*.114,.049,-.224),(s*.106,.027,-.215)],
                 [.003,.009,.004],"ember",6)
        m.thread(bezier((s*.036,.113,-.165),(s*.084,.159,-.224),
                        (s*.181,.146,-.129),(s*.172,.023,-.096),7),.018,"ivory")
        m.thread([(s*.137,.034,-.157),(s*.123,-.008,-.211),
                  (s*.118,-.104,-.218),(s*.108,-.163,-.243)],
                 [.016,.012,.007,.003],"lacquer")
        m.thread([(s*.151,.01,-.041),(s*.164,-.064,-.127),(s*.093,-.086,-.273)],
                 [.027,.023,.013],"bone",6)
        for j in range(9):
            x=s*(.098-.007*j)
            z=-.136-.037*j
            tip=-.137-.049*(j in (2,7))+.016*sin(j*2.7+s)
            m.thread([(x,-.049,z),(x,-.098,z-.007),(x*.91,tip,z+.009)],
                     [.022,.017,.002],"bone" if j%3 else "ivory",5)
    for j in range(3):
        m.thread([(0,.146,.039),(0,.211-.035*j,-.076-j*.083),
                  (0,.163-.035*j,-.182-j*.083)],[.029,.026,.004],"bone")
    m.save("snout","A starved porcelain hound with red pinprick eyes")
    m=Host()
    for s in (-1,1):
        m.thread([(s*.108,.028,0),(s*.081,-.092,-.069),(s*.046,-.108,-.284),(0,-.113,-.319)],
                 [.034,.043,.027,.02],"bone",6)
        for j in range(5):
            x=s*(.082-.008*j)
            z=-.098-.047*j
            m.thread([(x,-.096,z),(x,-.064,z),(x*.9,-.041+.026*(j%2),z-.011)],
                     [.018,.017,.002],"ivory",4)
    m.thread([(0,-.019,0),(0,-.088,-.217),(.027,-.081,-.337),(.042,-.13,-.362)],
             [.052,.035,.025,.007],"lacquer",6)
    m.save("jaw","Lower jaw and tongue on a separate hinge")
    m=Host()
    m.orb((0,0,0),(.129,.123,.193),"lacquer",9,5)
    for s in (-1,1):
        m.thread([(0,.082,-.129),(s*.149,.137,-.098),(s*.18,.017,0),(s*.113,-.021,.113),(0,.061,.137)],
                 [.032,.052,.051,.035,.031],"bone",6)
    m.save("pelvis","A forked pelvis and a knot of scarlet sinew")
    for j,length in enumerate((.446,.434)):
        m=Host()
        m.cut([(-length,.046,.048,0),(-length+.041,.06,.053,0),(-.197,.033,.031,.011),
               (-.105,.052,.053,.024),(-.026,.073,.064,.021),(.046,.044,.037,.016)],
              ["iron","bone","ivory","bone","ivory"],8)
        m.thread([(.042,.014,.028),(.03,-.21,.037),(.033,-length,.016)],
                 [.026,.013,.012],"lacquer")
        m.thread([(-.044,-.035,-.028),(-.048,-.187,-.023),(-.04,-length+.026,-.036)],.016,"bone")
        m.save(("haunch","shank")[j],"A long carved bone and drawn tendon")
    m=Host()
    m.orb((0,.002,-.016),(.062,.041,.087),"iron",7,4)
    for j in range(4):
        x=(j-1.5)*.036
        m.thread([(x*.66,.019,-.026),(x,-.006,-.089),
                  (x*1.36,-.043,-.132),(x*1.26,-.063,-.168+.019*abs(j-1.5))],
                 [.017,.019,.016,.004],"bone",5)
    m.save("pad","Four narrow toes of a crawling hand")
    for j in (0,1):
        m=Host()
        m.thread([(0,0,0),(0,0,.207),(0,.061,.431)],[.044,.03,.021],"lacquer",6)
        for k in range(4):
            m.orb((0,.014*max(0,k-1),.101*k),(.035,.035,.043),"bone",6,4)
        if j:
            m.gem((0,.061,.431),.047,.098,"brass")
        m.save(("tail","switch")[j],"Vertebrae strung on a cord of dark cartilage")


def _beadle():
    _legs(True)
    m=Host()
    m.cut([(-.615,.411,.328,.016),(-.516,.371,.282,.037),(-.457,.373,.296,.043),
           (-.406,.382,.318,.041),(-.218,.466,.329,.031),(.043,.521,.37,.036),
           (.112,.552,.39,.051),(.269,.587,.361,.057),(.321,.544,.323,.078),(.412,.251,.193,.026)],
          ["night","gold","brass","black","brass","gold","iron","brass","iron"],18,8)
    # A ribbed portcullis with a banked furnace set behind it.
    m.orb((0,-.034,-.311),(.259,.291,.073),"jet",11,6)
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
    m.save("gate","The gate keeper's cage breastplate with embers behind a grille")
    m=Host()
    m.cut([(-.234,.184,.182,.036),(-.139,.223,.223,0),(.141,.221,.213,0),
           (.171,.262,.241,0),(.213,.228,.218,.019),(.273,.136,.152,.04),(.297,.074,.079,.042)],
          ["brass","iron","gold","brass","brass","edge"],13)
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
    m.save("visor","A low iron visor cut with two glowing slots")
    m=Host()
    m.cut([(-.198,.161,.156,.019),(-.116,.201,.198,.013),(.074,.21,.206,.029),
           (.146,.164,.158,.019),(.184,.111,.108,0)],["brass","iron","brass","black"],9)
    for i in range(4):
        x=(i-1.5)*.103
        m.thread([(x,.098,-.103),(x,.016,-.171),(x,-.124,-.142),(x,-.187,-.072),(x,-.11,.066)],
                 [.046,.066,.059,.053,.039],"brass" if i%2 else "gold",7)
        m.gem((x,-.027,-.219),.021,.046,"iron")
    m.save("fist","A fist of four overlapping bronze knuckle plates")
    for i,name in enumerate(("mantle","cuff")):
        m=Host()
        length=(.673,.719)[i]
        m.cut([(v*length,w,w*.96,0) for v,w in
               ((-1.04,.121),(-.917,.138),(-.821,.173),(-.78,.197),(-.657,.178),
                (-.34,.138),(-.15,.161),(.051,.143))],
              ["iron","brass","gold","iron","brass","night","iron"],12,5)
        m.save(name,"Folded arm plates under the bell harness")
    m=Host()
    m.cut([(-.324,.341,.351,0),(-.287,.361,.364,0),(-.246,.359,.36,0),(-.203,.304,.301,0),
           (.056,.247,.251,.014),(.216,.229,.237,.016),(.289,.148,.129,.019),(.348,.062,.059,.03)],
          ["iron","edge","gold","brass","brass","gold","brass"],15)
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
    m.save("carillon","A broad tolling bell worn over the shoulder")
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
    if not all((art.MODELS/(name+".png")).exists() for name in ("host_pall","host_tool","host_leaf")):
        paint()
    for kind,sculpt in (("votary",_votary),("singer",_singer),("hound",_hound),("beadle",_beadle)):
        if any(e["kind"]==kind for e in enemies):
            if not all((art.MODELS/("host_"+name+".gltf")).exists() for name in _PARTS[kind]):
                sculpt()
    for i,e in enumerate(enemies):
        for j,name in enumerate(_PARTS[e["kind"]]):
            ident=10000+100*i+j
            lines += [f"{ident}.body static",f"{ident}.collision off",f"{ident}.shape ball .035",
                      f"{ident}.position 0 -29 0",f"{ident}.model models/host_{name}.gltf"]
            if name in _GLOW:
                lines.append(f"{ident}.emission {art.numbers(_GLOW[name])} mask")
