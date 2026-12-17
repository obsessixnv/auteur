"""Sailcloth, cork armour and brass breathing gear. Local Y is up."""
from math import cos, sin, pi, tau
from random import Random

from crew_mask import constellation
from foundry import X,Y,Z,angle_at,mix,plus,radial


def heart(m,role):
    # The shoulders sit at local Y=.53 above the pelvis. A dropped hem
    # continues onto the separate skirt panels at each hip.
    bulk=(.94,1.34,.88)[role]
    colour=("indra","hide","tar")[role]
    def gather(j,a,p):
        u=1+.049*sin(11*a+.75*j)+.018*cos(18*a-.17*j)
        return p[0]*bulk*u,p[1]+.007*cos(a*3+.69*j),p[2]*bulk*u
    m.bowl(colour,[(-.084,.176,.124),(-.019,.2,.13),(.044,.17,.13),
          (.086,.163,.123),(.176,.167,.139),(.226,.193,.145),(.31,.211,.144),
          (.406,.219,.153),(.474,.24,.148),(.536,.22,.115),(.58,.14,.098),
          (.593,.093,.092)],32,shape=gather)
    m.pin("skin" if role==0 else "pitch",(0,.54,0),(0,.698,-.067),.084,.079,n=12)
    m.bowl("hide",[(.021,.18*bulk,.144*bulk),(.085,.18*bulk,.14*bulk)],22)
    for y in (.022,.082):
        m.torus("linen",(0,y,0),Y,.184*bulk,.0062,20,5,oval=.8)
    m.beam("brass",(0,.012,-.149*bulk),(0,.096,-.144*bulk),.092,.014)
    m.beam("pitch",(0,.027,-.157*bulk),(0,.08,-.153*bulk),.068,.011)
    m.pin("edge",(-.04,.05,-.164*bulk),(.008,.066,-.166*bulk),.006,n=6)
    if role==0:weeds(m)
    elif role==1:cistern(m)
    else:cape(m)
    for s in (-1,1):
        p=(s*.161*bulk,.078,.067*bulk)
        q=(s*.191*bulk,-.038,.106*bulk)
        m.beam("hide",p,q,.094,.069)
        m.beam("tar",plus(p,Z,.037),plus(mix(p,q,.6),Z,.037),.096,.019)
        m.bead("brass",plus(mix(p,q,.43),Z,.048),.011,7,3)


def weeds(m):
    # Bare ribs between the remains of a blue coat and threadbare neckerchief.
    m.bead("pitch",(0,.346,-.124),(.124,.178,.043),13,7)
    for s in (-1,1):
        for i in range(6):
            y=.227+i*.043
            r=.083+sin(pi*i/7)*.043
            m.tube("tallow",[(s*.004,y,-.169),(s*.047,y+.022,-.164),
                  (s*r,y-.011,-.14),(s*(r+.048),y-.036,-.104)],[.01,.013,.012,.006],6)
    m.tube("skin",[(0,.487,-.16),(0,.326,-.169),(.013,.247,-.168)],[.03,.024,.016],9)
    for i in range(3):
        m.torus("sail",(0,.519+i*.031,-.04),Y,.214-i*.028,.043,n=23,m=8,oval=.795)
    # A casting net, wound diagonally across the back in two families.
    def net(t,k):
        gap=.145+.021*sin(t*pi)
        a=(k+.5)*.51+.65*t
        return (.202*sin(a),.489-.441*t+.037*cos(a),gap*cos(a)+.008)
    for s in (-1,1):
        for k in range(-3,3):
            path=[net(j/6,k)for j in range(7)]
            m.tube("linen",[(x*s,y,z) for x,y,z in path],.0078,5)
            if s==1:
                m.bead("wrought",path[-1],(.016,.03,.016),7,3)
    for a in range(8):
        s=-1 if a%2 else 1
        x=(.12+.0068*a)*s
        m.ribbons("indra",[(x,.502,.087),(x*1.12,.431,.11),(x*1.07,.371,.123),
                 (x*1.17,.162+.023*a,.119)],[.018,.024,.02,.004],Z)
    constellation(m,[(-.121,.47,-.124,.033),(-.106,.394,-.126,.022),
                     (.069,.522,-.193,.031),(.128,.48,-.148,.021)],104)


def cistern(m):
    # Each horizontal rib overlaps the next. Tabs leave the arms clear.
    for i in range(5):
        h=.095+i*.077
        r=.233+sin((i+.4)*.43)*.061
        m.bowl("wrought" if i%2 else "patina",[(h,r,.205),(h+.012,r+.006,.209),
          (h+.081,r-.019,.193),(h+.092,r-.029,.188)],21)
        m.torus("brass",(0,h+.016,0),Y,r+.006,.009,22,6,oval=.211/(r+.006))
        for s in (-1,1):
            m.pin("edge",(.09*s,h+.04,-.184),(.09*s,h+.04,-.213),.012,n=7)
    m.bowl("wrought",[(.444,.313,.219),(.522,.309,.207),(.574,.263,.193),(.59,.192,.172)],26)
    m.torus("brass",(0,.558,0),Y,.253,.023,24,7,oval=.76)
    # Twin cylinders tied to the bell helmet.
    for s in (-1,1):
        x=s*.133
        m.pin("brass",(x,.087,.234),(x,.602,.234),.079,.081,n=17)
        m.bead("patina",(x,.595,.234),(.082,.069,.083),13,5)
        for y in (.104,.296,.561):
            m.torus("hide",(x,y,.234),Y,.081,.013,16,6)
        m.tube("tar",[(x,.617,.234),(.214*s,.64,.19),(.23*s,.562,.123),
               (.255*s,.48,.055)],[.033,.036,.034,.026],9)
    m.pin("brass",(0,.408,-.179),(0,.408,-.254),.074,.089,n=20)
    m.torus("edge",(0,.408,-.255),Z,.079,.014,n=21)
    m.pin("pitch",(0,.408,-.253),(0,.408,-.26),.068,n=16)
    for a in angle_at(6):
        m.pin("brass",(0,.408,-.265),(.063*cos(a),.408+.063*sin(a),-.265),.009,n=6)
    constellation(m,[(.174,.227,-.163,.031),(.121,.185,-.197,.02),
                 (-.175,.435,-.173,.031),(-.214,.368,-.146,.02)],462)


def cape(m):
    # A cloak with a scalloped edge and a leather cartridge bandolier.
    rows=[]
    for j in range(7):
        row=[]
        t=j/6
        for i in range(33):
            a=(-.281+i*.115)
            r=.117+.194*t+.014*sin(11*a+t*3)+.008*sin(19*a-t)
            row.append((r*cos(a),.622-.346*t-.058*sin(a)*t+.012*sin(8*a)*t,
                        r*.74*sin(a)+t*.032))
        rows.append(row)
    m.skin("ochre",rows[::-1],closed=False,double=True)
    m.tube("tallow",rows[-1],.0082,5)
    path=[(.139,.538,-.083),(.067,.443,-.153),(.01,.37,-.167),
          (-.091,.232,-.14),(-.146,.123,-.107)]
    m.ribbons("hide",path,[.054]*5,Z)
    for i in range(7):
        p=mix(path[1],path[-1],i/7)
        x,y,z=p
        m.pin("brass",(x-.019,y+.011,z-.039),(x+.028,y-.023,z-.039),.014,n=7)
        m.pin("coal" if i%3==1 else "pitch",(x+.022,y-.018,z-.039),(x+.033,y-.026,z-.039),.009,n=6)
    m.torus("tar",(0,.583,-.012),Y,.114,.033,22,9)
    m.torus("brass",(0,.562,-.022),Y,.146,.008,20,5)
    m.pin("hide",(-.162,.08,.137),(-.162,-.123,.164),.044,.056,n=11)
    m.pin("patina",(-.162,-.126,.164),(-.162,-.145,.162),.057,n=11)


def skirts(m,role,s):
    count=20
    rows=[]
    length=(.284,.387,.6)[role]
    bulk=(.96,1.34,.88)[role]
    for j in range(6):
        t=1-j/5
        row=[]
        for i in range(count+1):
            a=-1.24+(pi-.391)*i/count+(0 if s==1 else pi)
            hem=.041*sin(13*a+.48)+.018*sin(19*a+2)+.012*cos(i*27)
            r=.195*bulk+(.095+.083*role)*t+.017*sin(11*a+3*t)+.014*sin(a*7-t)
            row.append((r*cos(a),.036-t*(length+hem*t**3),r*.803*sin(a)+t*.063))
        rows.append(row)
    m.skin(("indra","hide","tar")[role],rows,closed=False,double=True)
    if role==1:
        for i in range(1,count-2,4):
            strip=[[plus(p,Y,.014) for p in row[i:i+4]] for row in rows[1:]]
            strip=[[(x*1.051,y,z*1.067)for x,y,z in row]for row in strip]
            m.skin("wrought",strip,closed=False,double=True,smooth=False)
            m.tube("brass",strip[0],.007,5)
    elif role==2:
        for i in range(2,count,5):
            m.tube("ochre",[row[i] for row in rows],.005,5)
    else:
        rng=Random(s+941)
        for i in range(2,count,3):
            p=rows[0][i]
            q=plus(p,Y,-rng.uniform(.047,.214))
            m.ribbons("sail",[p,mix(p,q,.45),q],[.016,.013,.003],X)


def upper(m,role):
    size=1.27 if role==1 else .94
    def bulge(i,a,p):
        k=1+.053*sin(14*a+i*1.63)+.037*cos(6*a-i)
        return p[0]*k*size,p[1]+.008*cos(3*a+i*.67),p[2]*k*size
    m.bowl(("indra","hide","ochre")[role],[(-.36,.059,.058),(-.29,.076,.073),
          (-.239,.084,.085),(-.186,.104,.094),(-.099,.098,.094),
          (-.02,.105,.109),(.061,.081,.081),(.085,.04,.04)],21,shape=bulge)
    for j in range(3 if role==1 else 1):
        y=-.16+.048*j
        r=(.114+.009*j)*size
        m.bowl("patina" if role==1 else "hide",
              [(y,r,r*.99),(y+.026,r+.007,r),(y+.095,r*.87,r*.84),
               (y+.131,r*.49,r*.48)],13)
        m.torus("brass" if role else "linen",(0,y,0),Y,r,.009,15,6)
    if role==1:
        m.bead("wrought",(0,-.021,0),(.171,.134,.168),17,6)
        for i in range(7):
            a=tau*i/7
            p=radial((0,-.01,0),a,.156)
            q=radial((0,.027,0),a,.214)
            m.pin("edge",p,q,.019,.004,n=5)
    if role==0:constellation(m,[(.049,-.129,-.087,.026),(.017,-.169,-.093,.022)],807)


def forearm(m,role):
    main=("skin","wrought","hide")[role]
    r=(.064,.105,.069)[role]
    m.bowl(main,[(-.345,.79*r,.83*r),(-.303,.88*r,.92*r),
       (-.19,1.108*r,1.109*r),(-.086,1.197*r,1.212*r),
       (-.041,1.159*r,1.19*r),(.021,.89*r,.86*r),(.054,.49*r,.5*r)],14)
    for y,c in [(-.307,.897),(-.258,1),(-.061,1.17)]:
        m.torus("brass" if role==1 else "tar",(0,y,0),Y,c*r,.012,n=13,m=6)
    if role==0:
        m.wrap("linen",(0,-.26,0),(0,-.091,0),.071,.009,4)
        m.pin("tallow",(.046,-.279,-.027),(.061,-.03,-.034),.012,.018,n=7)
    if role==1:
        for a in angle_at(7):
            m.beam("patina",radial((0,-.29,0),a,.093),radial((0,-.089,0),a,.122),
                   .028,.027)


def fist(m,role):
    material="skin" if role==0 else "tar"
    m.bead(material,(0,0,0),(.066,.081,.077),11,5)
    for i in range(4):
        y=.024*(i-1.5)
        m.tube(material,[(.044,y,.032),(.061,y,-.024),(.038,y,-.064),
                          (-.01,y,-.072)],[.017,.015,.013,.011],6)
        m.bead("tallow" if role==0 else "hide",(.048,y,-.049),(.015,.014,.017),6,3)
    m.tube(material,[(-.044,.052,.025),(-.059,.028,-.041),(-.026,.007,-.067)],.021,n=7)


def thigh(m,role):
    r=(.101,.129,.096)[role]
    m.bowl("tar",[(-.485,.056,.06),(-.427,.083,.086),(-.329,r*.94,r*.96),
                 (-.18,r,r),(-.09,.98*r,r),(.018,r*.8,r*.81)],15)
    for j in range(3):
        m.torus("hide",(0,-.31+.041*j,0),Y,r-.002,.009,n=12,m=5)


def shank(m,role):
    r=(.087,.118,.089)[role]
    m.bowl(("hide","wrought","tar")[role],[(-.465,.064,.071),(-.367,.068,.069),
        (-.292,r*.91,r),(-.18,r,r*1.132),(-.06,.091,.092),(.019,.087,.089)],15)
    m.bead("patina" if role==1 else "hide",(0,-.022,-.071),(.084,.102,.056),12,5)
    for y,k in [(-.398,.83),(-.273,.96),(-.187,1.07),(-.082,1.038)]:
        m.torus("brass" if role==1 else "hide",(0,y,0),Y,k*r,.011,14,5)
    if role==1:m.beam("brass",(0,-.357,-.074),(0,-.051,-.133),.035,.035)


def shoe(m,role):
    bulk=1.1 if role==1 else 1
    m.bowl("tar",[(-.086,.092*bulk,.168,0,-.07),(-.058,.096*bulk,.178,0,-.069),
       (-.014,.096*bulk,.172,0,-.066),(.013,.085*bulk,.139,0,-.051),
       (.059,.071*bulk,.093,0,.002),(.092,.066*bulk,.075)],16)
    m.torus("hide",(0,-.061,-.066),Y,.095*bulk,.011,n=18,m=6,oval=1.8/bulk)
    m.bead("wrought" if role==1 else "hide",(0,-.033,-.156),
           (.093*bulk,.048,.095),14,5)
    m.torus("hide",(0,.058,0),Y,.078*bulk,.014,n=15,m=5)
