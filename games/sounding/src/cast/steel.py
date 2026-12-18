"""Forged silhouettes, sockets, bindings and guards."""
from .tailor import *

def haft(m,length,butt,rad,mat='oak',n=10):
    m.shaft(mat,(0,0,butt),(0,0,-length),rad,n)
    for z in (butt,-length):
        m.shaft('bronze',(0,0,z-.023),(0,0,z+.023),rad*1.38,n,lip=.004)

def wrap(m,length=.147,butt=.184,rad=.017,count=10):
    haft(m,length,butt,rad,'soot')
    for z in np.linspace(-length+.015,butt-.015,count):
        with m.at((0,0,z),rx(1.465)):
            band(m,'leather',0,rad+.003,rad+.003,.013,8)
    m.dome('brass',(0,0,butt+.035),(rad*1.84,rad*1.84,rad*2.15),10,6)

def blade(m,form,material='iron',edge='silver',thick=.03,bevel=.004):
    """The smith's drawing is a side view, along the blade toward its tip."""
    with m.at(r=ry(pi/2)):
        m.plate(material,form,0,thick,edge,bevel)

def breaker(m):
    wrap(m,.126,.198,.017,13)
    # A bent beak at the tip catches copper sheathing. Three backing teeth
    # cut cable and a brass heel carries the old shipwright's tidal gauge.
    form=[(.123,.041),(.221,.067),(.316,.053),(.326,.038),
          (.703,.047),(.736,.069),(.778,.045),(.817,.075),(.862,.039),(.907,.063),
          (.942,.033),(1.136,.069),(1.165,0),(1.096,-.118),(.992,-.08),
          (.62,-.059),(.419,-.054),(.346,-.086),(.231,-.083),(.177,-.036),(.123,-.033)]
    blade(m,form,thick=.043,bevel=.009)
    with m.at(r=ry(pi/2)):
        for s in (-1,1):
            # Thin silver cutting bevel and a sunk fuller.
            m.plate('silver',[(.31,-.066),(.363,-.033),(.639,-.034),(.993,-.052),
                               (1.091,-.083),(1.149,-.036),(1.091,-.105),(.991,-.071),
                               (.626,-.052),(.417,-.047),(.347,-.068)],s*.0214,.0025)
            m.plate('soot',[(.33,.012),(.378,.03),(.966,.016),(1.088,.032),
                             (1.028,.002),(.431,-.012),(.334,.002)],s*.0215,.0029)
            m.plate('bronze',[(.14,.026),(.229,.056),(.282,.049),(.394,.015),(.519,.006),
                               (.342,-.002),(.317,-.037),(.224,-.054),(.174,-.026),(.141,-.023)],
                               s*.025,.011,'brass',.0028)
            m.shaft('brass',(.449,.009,s*.023),(.984,.009,s*.023),.0032,5)
            for i in range(13):
                x=.444+.036*i
                m.shaft('brass',(x,.014,s*.022),(x,.022+.009*(i%3==0),s*.022),.0025,4)
            for i in range(3):
                x=.77+.069*i
                snap(m,(x,.033,s*.022),.007,'silver',Z*s,5)
            with m.at((.258,.001,s*.032),ry(pi if s==1 else 0)):
                sigil(m,ORIGIN,.042,'brass','iron',8)
        m.hoop('brass',(1.071,.009,0),(.032,.032,.032),.007,16,6,Z)
        for s in (-1,1):
            m.shaft('soot',(1.071,.009,s*.021),(1.071,.009,s*.023),.023,12)
            m.hoop('brass',(1.071,.009,s*.024),.023,.004,14,5,Z)
    # The crossing guard turns back past the lower fingers.
    m.tube('bronze',[(0,.155,-.139),(0,.118,-.152),(0,.068,-.128),(0,.024,-.115),
                    (0,-.045,-.115),(0,-.096,-.089),(.013,-.118,-.038),
                    (.029,-.122,.017),(.016,-.097,.088),(.006,-.047,.118)],
           [.007,.019,.018,.026,.026,.018,.014,.013,.012,.006],8)
    m.shaft('brass',(0,0,-.108),(0,0,-.163),.05,10,r2=.046,lip=.007)
    for q in (-1,1):
        m.hoop('brass',(q*.008,.005,.258),.032,.008,14,5,X if q<0 else Z)

def cutlass(m):
    wrap(m,.088,.089,.014,7)
    # Curve the belly around the actual grip-to-tip chord. Both contact
    # points coincide with the ends of the segment exported to combat.
    def bias(profile):
        return [(x,y-.33*max(0.,x-.089)/.933) for x,y in profile]
    blade(m,bias([(.087,.039),(.237,.046),(.499,.084),(.734,.158),(.934,.287),
             (1.022,.33),(.954,.199),(.823,.086),(.598,.004),(.409,-.034),
             (.27,-.054),(.166,-.044),(.124,-.069),(.099,-.064)]),
            'silver','iron',.026,.004)
    with m.at(r=ry(pi/2)):
        for s in (-1,1):
            m.plate('iron',bias([(.114,.033),(.242,.035),(.499,.07),(.731,.14),
                            (.941,.265),(.789,.115),(.537,.028),(.256,-.013),(.154,-.027)]),
                   s*.013,.003)
            for x,y in bias([(.159,.019),(.209,.025),(.257,.024)]):
                snap(m,(x,y,s*.015),.007,'bronze',s*Z,5)
    m.tube('bronze',[(0,.085,-.106),(0,-.04,-.087),(.023,-.113,-.043),(.022,-.107,.046),
                      (0,-.037,.091),(0,.013,.096)],.019,7)
    m.dome('brass',(0,0,-.104),(.034,.04,.031),8,4)

def mace(m):
    wrap(m,.175,.1,.019,8)
    haft(m,.733,-.169,.024,'oak')
    for j in range(6):
        z=.242+.087*j
        m.shaft('bronze',(0,0,-z),(0,0,-z-.035),.033,8)
    m.shaft('iron',(0,0,-.677),(0,0,-.884),.069,10,r2=.121,lip=.017)
    m.shaft('bronze',(0,0,-.898),(0,0,-1.038),.08,9,r2=.009)
    m.hoop('brass',(0,0,-.855),.12,.017,12,5,Z)
    for k in range(7):
        with m.at(r=rz(TAU*k/7)):
            blade(m,[(.621,0),(.697,.089),(.824,.174),(.902,.183),(.959,.107),
                     (.947,.063),(.881,0)],'iron','silver',.042,.009)
            snap(m,(0,.164,-.865),.019,'brass',Y,6)
    m.hoop('bronze',(0,0,.182),.045,.013,12,5,X)

def pike(m):
    # Both hands ride the same straight staff.
    haft(m,1.589,.486,.021,'oak',12)
    m.shaft('iron',(0,0,.481),(0,0,.617),.025,8,r2=.009)
    for z in (-.442,-.318,-.131,.186,.265,.351,.479,.901,1.173,1.267,1.386,1.494):
        m.shaft('silver' if z>1 else 'bronze',(0,0,-z),(0,0,-z-.038),.025,10,lip=.004)
    blade(m,[(1.511,.0),(1.645,.072),(1.715,.091),(1.811,.054),(2.145,0),(1.811,-.054),
            (1.715,-.091),(1.645,-.072)],'silver','iron',.04,.011)
    m.shaft('iron',(0,0,-1.523),(0,0,-2.131),.048,6,r2=.005)
    for s in (-1,1):
        with m.at(scale=(1,s,1)):
            blade(m,[(1.546,.004),(1.483,.115),(1.497,.145),(1.723,.141),
                     (1.569,.103),(1.609,.052)],'bronze','brass',.025,.004)
    m.shaft('brass',(0,0,-1.521),(0,0,-1.613),.054,9,lip=.006)

def gate_hook(m):
    wrap(m,.196,.254,.017,13)
    haft(m,1.014,-.183,.025,'iron',12)
    for i in range(7):
        z=-.257-.096*i
        m.shaft('silver',(0,0,z),(0,0,z-.019),.032,12,lip=.004)
    # Gate lifting hook. An inner crescent, open counterweight and six
    # square soundings tell its edge from the haft in a distant shot.
    profile=[(.823,-.033),(.918,.104),(1.034,.166),(1.127,.163),(1.137,.111),
             (1.317,.086),(1.555,0),(1.455,-.123),(1.382,-.266),
             (1.195,-.348),(1.061,-.313),(.853,-.141),(1.123,-.234),(1.239,-.209),
             (1.281,-.142),(1.254,-.066),(1.188,-.037),(1.015,-.09),(.962,-.071)]
    blade(m,profile,'iron','silver',.064,.014)
    with m.at(r=ry(pi/2)):
        for s in (-1,1):
            m.plate('silver',[(1.54,.014),(1.438,-.119),(1.368,-.253),(1.196,-.334),
                     (1.073,-.303),(.91,-.178),(1.14,-.262),(1.242,-.246),(1.317,-.19),
                     (1.365,-.047)],s*.032,.004)
            m.plate('bronze',[(.914,.033),(1.046,.137),(1.108,.125),(1.117,.086),
                      (1.313,.062),(1.444,.011),(1.304,-.012),(1.124,.01),(1.017,-.052)],
                      s*.034,.012,'brass',.004)
            with m.at((1.061,.042,s*.042),ry(pi if s==1 else 0)):
                sigil(m,ORIGIN,.079,'silver','iron',10)
            for j in range(6):
                snap(m,(1.187+.037*j,.028,s*.038),.009,'brass',s*Z,5)
        for i in range(3):
            x=.927+i*.061
            m.shaft('silver',(x,.054,0),(x-.013,.167+.021*i,0),.023,7,r2=.006)
    m.hoop('silver',(0,0,.331),.062,.014,15,6,X)
    m.hoop('silver',(0,0,.408),.041,.009,12,5,Y)
    m.shaft('bronze',(0,.0,-.907),(0,0,-.99),.069,12,lip=.015)

def shield(m):
    # The warden wears a section of floodgate as a hinged pavise.
    shape=[(-.328,-.39),(-.319,.365),(-.226,.459),(-.145,.47),(-.091,.555),(0,.587),
           (.091,.555),(.145,.47),(.226,.459),(.319,.365),(.328,-.39),(.281,-.502),
           (.144,-.556),(0,-.606),(-.144,-.556),(-.281,-.502)]
    def cut(f): return [(x*f,y*f) for x,y in shape]
    m.plate('bronze',cut(1),-.118,.067,'brass',.013)
    m.plate('iron',cut(.954),-.157,.024,'silver',.007)
    m.plate('oak',cut(.865),-.17,.018,'bronze',.004)
    for sign in (-1,1):
        with m.at(scale=(sign,1,1)):
            m.plate('iron',[(.045,-.46),(.154,-.43),(.224,-.345),(.218,.302),(.153,.381),
                            (.069,.391),(.032,.218)],-.184,.015,'bronze',.004)
            m.block('bronze',(.236,0,-.178),(.036,.747,.031),bevel=.006)
            for j in range(6):
                snap(m,(.238,-.323+j*.13,-.197),.014,'brass',-Z)
            m.plate('pall',[(.062,.034),(.076,.268),(.151,.344),(.162,.181),
                          (.146,.264),(.102,.167),(.082,.043)],-.195,.005)
    m.plate('brass',[(-.045,.422),(0,.519),(.045,.422),(.023,.126),
                 (.029,-.326),(0,-.51),(-.029,-.326),(-.023,.126)],-.193,.027,'silver',.004)
    sigil(m,(0,.027,-.206),.198,'brass','iron',10,detail=True)
    m.shaft('leather',(0,-.119,0),(0,.119,0),.016,8)
    for y in (-.105,.105):m.shaft('iron',(0,y,.003),(0,y,-.101),.016,8)

def tool(m,d):
    grip(m,d)
    {'diver':breaker,'thrall':cutlass,'warden':mace,'pike':pike,'ora':gate_hook}[d.key](m)

def offhand(m,d):
    if d.key=='warden':
        with m.at(r=rx(pi/2)):grip(m,d,-1)
        shield(m)
    elif d.key=='pike': grip(m,d,-1)
    else: hand(m,d)
