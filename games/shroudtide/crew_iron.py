"""Implements of the harbour watch. The cutting direction is local minus Z."""
from math import sin

from crew_mask import constellation
from foundry import X,Z,plus


def hook(m,veteran=False):
    # A bent wrecking pike with a back-facing barb and a broken guard.
    m.pin("oak",(0,0,.266),(0,0,-.898),.032,.024,n=11)
    m.pin("wrought",(0,0,.21),(0,0,.309),.039,.014,n=10)
    m.wrap("linen",(0,0,.139),(0,0,-.372),.034,.006,15,steps=9,n=4)
    for i in (.171,-.282,-.41,-.712,-.839):
        m.torus("brass",(0,0,i),Z,.03,.008,13,6)
    if veteran:
        for z in (-.58,-.656):
            m.pin("coal",(0,0,z),(0,0,z-.045),.032,n=10)
    m.pin("wrought",(0,0,-.79),(0,0,-.988),.04,.046,n=9)
    m.tube("edge",[(0,0,-.926),(0,.003,-1.082),(0,-.013,-1.237),
             (0,-.002,-1.318)],[(.016,.047),(.026,.079),(.015,.048),(.002,.003)],
             7,smooth=False)
    m.tube("wrought",[(0,.021,-1.038),(0,.164,-1.082),(0,.218,-1.016),
           (0,.183,-.926)],[(.023,.053),(.018,.04),(.013,.029),(.002,.002)],8)
    m.tube("patina",[(0,.015,-.283),(.063,.02,-.209),(.077,.01,-.104),
               (0,.006,-.03)],[.016,.013,.012,.007],7)
    braid="ochre" if veteran else "indra"
    for i in range(4):
        x=.016*i-.021
        m.ribbons(braid if i%2 else "sail",[(x,0,-.771),(x,-.047,-.751),(x+.014,-.122,-.73),
             (x+.023,-.157-i*.03,-.698)],[.013,.018,.012,.0014],Z)


def anchor(m):
    # A single fluke torn from a grapnel. The cutting edge has a separate bevel.
    m.pin("oak",(0,0,.319),(0,0,-1.458),.044,.051,n=12)
    m.pin("wrought",(0,0,-1.096),(0,0,-1.604),.068,.081,n=12)
    m.wrap("hide",(0,0,.158),(0,0,-.304),.042,.011,9,n=6)
    m.pin("patina",(0,0,.23),(0,0,.377),.061,.077,n=10)
    m.torus("brass",(0,0,.446),X,.083,.018,n=17)
    m.pin("wrought",(0,-.071,-1.394),(0,.307,-1.393),.074,.039,n=9)
    m.tube("wrought",[(0,.204,-1.403),(0,.305,-1.39),(0,.36,-1.321),
               (0,.384,-1.237)],[.055,.052,.04,.004],7,smooth=False)
    path=[(0,.026,-1.529),(0,-.136,-1.493),(0,-.306,-1.427),
          (0,-.429,-1.311),(0,-.487,-1.154)]
    m.tube("patina",path,[(.077,.152),(.073,.18),(.059,.201),(.043,.124),(.003,.005)],
           9,smooth=False)
    m.tube("edge",[(0,.083,-1.697),(0,-.157,-1.648),(0,-.387,-1.574),
        (0,-.498,-1.39),(0,-.487,-1.154)],[.027,.023,.024,.021,.004],8)
    for z in (.19,-.411,-.795,-1.149,-1.219,-1.331,-1.524):
        m.torus("brass",(0,0,z),Z,.053 if z> -1 else .081,.012,13,5)
    for s in (-1,1):
        m.pin("wrought",(.044*s,-.113,-1.471),(.094*s,-.113,-1.471),.083,.062,n=11)
        m.pin("brass",(.092*s,-.113,-1.471),(.109*s,-.113,-1.471),.034,n=7)


def gun(m):
    # Long flintlock with a brass rammer, whale-bone cap and glowing match.
    m.tube("oak",[(0,-.051,.367),(0,.043,.194),(0,.044,-.086),
                 (0,.036,-.32),(0,.028,-.886)],[(.029,.084),(.035,.039),(.04,.053),
                 (.034,.031),(.027,.018)],10)
    m.pin("brass",(0,-.047,.36),(0,-.047,.398),.077,.073,n=10)
    m.pin("wrought",(0,.077,.117),(0,.077,-1.18),.042,.027,n=11)
    m.pin("edge",(0,.077,-1.073),(0,.077,-1.194),.033,.049,n=12)
    m.pin("pitch",(0,.077,-1.191),(0,.077,-1.2),.034,n=15)
    for z in (.11,-.145,-.399,-.636,-.881,-1.143):
        m.torus("brass",(0,.069,z),Z,.044,.008,n=15,m=6,oval=1.19)
    m.pin("patina",(0,.005,-.289),(0,.005,-1.039),.012,n=7)
    m.torus("brass",(0,-.015,-.097),X,.059,.009,n=15)
    m.tube("edge",[(.018,.066,.136),(.042,.146,.11),(.035,.161,.054)],[.022,.013,.018],6)
    m.tube("linen",[(.033,.139,.064),(.031,.153,.038),(.036,.113,-.059)],.008,n=5)
    m.bead("coal",(.036,.112,-.057),.013,8,4)
    m.beam("tallow",(0,.091,-1.092),(0,.141,-1.092),.012,.025)


def shield(m):
    # A raised centre ridge, six separately bound staves, cutouts near
    # the chin and an aperture whose iron ring matches the Widow's heart.
    levels=[(-.866,.07),(-.727,.306),(-.537,.447),(-.126,.468),
            (.361,.47),(.621,.46),(.689,.265),(.811,.093)]
    def at(j,u,x=0):
        y,r=levels[j]
        return (u*r,y-.062*abs(u)**1.85*(j/7),-.142+.165*u*u+x)
    for i in range(8):
        u=(i-4)/4
        band=[]
        for j in range(len(levels)):
            band.append([at(j,u+.004),at(j,u+.122),at(j,u+.246)])
        m.skin("oak" if i%3==1 else "indra",band,closed=False,double=True)
        m.tube("wrought",[at(j,u,-.005) for j in range(len(levels))],.018,n=6)
    for k in (0,2,4,5,7):
        line=[at(k,j/8,-.012) for j in range(-8,9)] if k not in (0,7) else [
            (levels[k][1]*u,levels[k][0],-.013) for u in (-1,1)]
        m.tube("brass" if k==5 else "wrought",line,.036,n=8)
        if k not in (0,7):
            for j in range(1,17,3):
                m.bead("edge",plus(line[j],Z,-.021),.021,6,3)
    for s in (-1,1):
        path=[at(j,s)for j in range(len(levels))]
        m.tube("patina",path,.046,n=9)
        for k in range(3):
            m.tube("wrought",[(s*.055,.072,-.157),(s*.165,.224+.047*k,-.152),
                     (s*.329,.287+.091*k,-.097),(s*.387,.396+.076*k,-.061)],
                   [.053,.028,.022,.005],7,smooth=False)
        m.pin("hide",(s*.06,.023,.012),(s*.115,.039,-.126),.029,n=7)
    m.pin("oak",(-.084,.014,.025),(.084,.014,.025),.029,n=9)
    m.pin("wrought",(0,.11,-.103),(0,.11,-.211),.183,.156,n=25)
    m.pin("brine",(0,.11,-.201),(0,.11,-.221),.117,.106,n=16,smooth=False)
    m.torus("tallow",(0,.11,-.228),Z,.139,.018,22,6)
    m.torus("wrought",(0,.11,-.282),Z,.118,.026,24,8)
    m.pin("brass",(0,.231,-.217),(0,.231,-.282),.036,n=7)
    m.torus("edge",(0,.233,-.277),X,.037,.008,n=12,m=5)
    for j in (0,1,2):
        m.pin("wrought",(0,-.101-.16*j,-.139),(0,-.224-.16*j,-.237),.045,.007,n=6)
    constellation(m,[(-.33,.047,-.052,.049),(-.299,.149,-.107,.023),
                 (.205,-.365,-.111,.039),(.117,-.524,-.132,.028)],890)
