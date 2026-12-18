"""Working fittings for the sea locks. Local +Z faces the operator."""
from math import cos, sin, tau

from shoal import CRANK, DIAL
from foundry import X,Y,Z,angle_at,mix,plus,radial


def circle(m,name,profile,n=20):
    m.bowl(name,[(y,r,r) for y,r in profile],n)


def bolts(m,p,n,r,stock=.022,coat="brass"):
    for a in angle_at(n):
        q=radial(p,a,r)
        m.pin(coat,q,plus(q,Y,stock*1.1),stock,n=6,smooth=False)


def wheel(m,r=CRANK[0]):
    """Unbalanced hand wheel, with a white position index on the crank."""
    for name,y,stock in [("wrought",1,.033),("brass",.899,.019)]:
        m.torus(name,(0,0,0),Z,r*y,stock,36,9)
    m.tube("brass",[(0,0,z)for z in (-.12,-.019,.054,.077)],
           [.081,.113,.098,.053],16)
    m.pin("edge",(0,0,.057),(0,0,.083),.049,n=6,smooth=False)
    for i,a in enumerate(angle_at(8)):
        p=(cos(a),sin(a),0)
        q=plus((0,0,0),p,r)
        m.beam("patina",plus((0,0,0),p,.075),q,.053,.027,Z)
        m.pin("brass",plus(q,Z,-.042),plus(q,Z,.05),.032,n=9)
        m.pin("coal",plus(q,Z,.047),plus(q,Z,.054),.019,n=9)
        if i%2==0:
            b=plus(q,p,.071)
            m.tube("edge",[q,plus(q,p,.048),b],[.036,.022,.031],8)
        if i==2:
            m.pin("wrought",q,plus(q,Z,.169),.022)
            m.tube("tallow",[plus(q,Z,z) for z in (.063,.087,.138,CRANK[1])],
                   [.033,.026,.031,.023],11)


def pump(m):
    """Salvage diver's air receiver, feed hose, burner and pressure gauge."""
    circle(m,"patina",[(-.11,.302),(.064,.375),(.126,.377),(.159,.321),
                       (.196,.224),(.838,.224),(.933,.188),(1.016,.134)],28)
    bolts(m,(0,.131,0),12,.319)
    for a in angle_at(12):
        m.pin("wrought",radial((0,.169,0),a,.224),radial((0,.873,0),a,.224),.014,n=6)
    for y,r in ((.215,.228),(.346,.23),(.716,.228),(.823,.232),(1.016,.164)):
        m.torus("brass",(0,y,0),Y,r,.021,24,7)
    for s in (-1,1):
        m.tube("brass",[(s*.18,.813,0),(s*.294,.82,0),(s*.324,.926,0),
                        (s*.329,1.35,0),(s*.267,1.453,0),(s*.162,1.47,0)],
               [.064,.054,.043,.039,.037,.039],11,prefer=Z)
        m.torus("wrought",(s*.33,1.039,0),Y,.047,.013,11,6)
    # A ribbed hose coils around the pressure vessel. The hose travels
    # outside the tank and disappears into the pipe at the bottom.
    pipe=[(.359,.916,0),(.379,.799,.034)]
    for k in range(41):
        a=k*tau/20+.14
        pipe.append((.307*cos(a),.742-.478*k/40,.307*sin(a)))
    pipe.append((.204,.222,.037))
    m.tube("tar",pipe,.036,10)
    m.tube("brass",[(0,.966,.106),(0,.966,.218),(0,.966,.271)],[.056,.136,.143],24)
    m.pin("tallow",(0,.966,.267),(0,.966,.28),.123,n=24)
    m.torus("edge",(0,DIAL[0],DIAL[1]),Z,DIAL[2],DIAL[3],24,7)
    for i in range(-6,7):
        a=i*.291
        v=(sin(a),cos(a),0)
        m.pin("wrought",plus((0,.966,.282),v,.083 if i%3==0 else .094),
              plus((0,.966,.282),v,.109),.004,n=5)
    m.pin("pitch",(0,.966,.287),(.057,1.038,.287),.012,.003)
    # Slender flame inside the cage, capped with pierced cooling fins.
    circle(m,"coal",[(1.031,.075),(1.084,.15),(1.404,.142),(1.52,.087)],19)
    for a in angle_at(9):
        m.tube("wrought",[radial((0,y,0),a,r)for y,r in
                [(1.02,.148),(1.096,.197),(1.428,.167),(1.51,.115)]],.018,6)
    circle(m,"brass",[(1.441,.188),(1.478,.208),(1.53,.126),(1.624,.103)],19)
    for y in (1.544,1.583,1.64):m.torus("wrought",(0,y,0),Y,.117,.016,17,5)
    m.torus("edge",(0,1.707,0),Z,.098,.015)
    m.torus("coal",(0,1.707,0),Z,.072,.009)


def winch(m):
    """Driven side spindles and a fixed housing behind the wheel."""
    for s in (-1,1):
        x=s*.319
        m.beam("oak",(x,-.06,-.31),(x,.036,.361),.156,.264)
        m.beam("patina",(x,.069,-.261),(x,.946,-.134),.116,.143)
        m.beam("wrought",(x,.073,.293),(x,1.069,-.134),.138,.111)
        m.pin("brass",(x,.44,.038),(x*1.34,.44,.038),.091,n=12)
        m.torus("wrought",(x*.836,.48,-.046),X,.253,.039)
        for t in (-1,1):
            m.pin("brass",(x,.112,t*.214),(x,.224,t*.214),.036,n=6)
    m.pin("oak",(-.31,.48,-.046),(.31,.48,-.046),.184,n=16)
    m.wrap("linen",(-.246,.48,-.046),(.246,.48,-.046),.193,.027,9,n=7)
    m.tube("tar",[(0,.544,.148),(0,.627,.184),(0,.789,.147),(0,1.02,-.04)],.036)
    m.beam("wrought",(-.441,.961,-.177),(.441,.961,-.177),.218,.192)
    m.beam("oak",(0,.783,-.171),(0,1.26,-.072),.38,.254)
    m.pin("patina",(0,1.131,-.297),(0,1.131,.133),.208,n=19)
    m.torus("brass",(0,1.131,.124),Z,.192,.023)
    m.pin("wrought",(0,1.131,.086),(0,1.131,.262),.091)
    for i in range(15):
        a=tau*i/15
        m.pin("brass",(.127*cos(a),1.131+.127*sin(a),.122),
              (.127*cos(a),1.131+.127*sin(a),.156),.014,n=6)
    for s in (-1,1):
        m.tube("brass",[(s*.163,1.11,-.193),(s*.33,1.264,-.173),
                        (s*.29,1.479,-.066),(s*.141,1.611,-.069),(0,1.674,-.07)],
               [.046,.044,.037,.031,.019])
    m.beam("coal",(0,1.541,-.063),(0,1.694,-.063),.067,.064)


def reliquary(m):
    circle(m,"oak",[(-.118,.25),(.041,.276),(.151,.265),(.179,.184),
                      (.623,.166),(.697,.244),(.76,.289)],9)
    for y,r in ((.155,.246),(.181,.216),(.643,.194),(.747,.293)):
        m.torus("patina",(0,y,0),Y,r,.022,18,6)
    for a in angle_at(9):
        m.tube("wrought",[radial((0,y,0),a,r)for y,r in
               [(.035,.272),(.258,.181),(.551,.182),(.794,.315),(.918,.286)]],
               [.031,.019,.016,.028,.008],7)
        m.pin("edge",radial((0,.781,0),a,.288),radial((0,.796,0),a,.334),.019,n=6)
    circle(m,"tar",[(.744,.261),(.806,.214),(.835,.159)],18)


def token(m,kind):
    if kind=="vial":
        circle(m,"coal",[(0,.094),(.054,.138),(.233,.108),(.263,.054),(.351,.054)])
        for a in angle_at(6):
            m.tube("brass",[radial((0,y,0),a,r)for y,r in
              [(.008,.1),(.065,.14),(.226,.111),(.269,.053)]],.014,6)
        for y,r in [(.037,.135),(.223,.111),(.297,.063)]:m.torus("patina",(0,y,0),Y,r,.018)
        m.pin("hide",(0,.317,0),(0,.373,0),.049,.063)
    elif kind=="heart":
        m.bead("coal",(0,.187,0),(.115,.148,.108),15,9)
        for s in (-1,1):
            m.tube("brass",[(0,.202,0),(.067*s,.284,0),(.084*s,.337,.016),(.06*s,.436,.016)],
                   [.057,.052,.045,.036],9)
            m.torus("patina",(.06*s,.436,.016),Y,.038,.011)
        for a in angle_at(5):
            m.tube("tallow",[radial((0,y,0),a+y,r)for y,r in
               [(.023,.011),(.112,.101),(.232,.113),(.319,.064)]],[.007,.012,.017,.024],6)
    else:
        m.beam("edge",(-.14,.017,0),(.147,.398,0),.132,.053)
        m.beam("coal",(-.111,.079,.027),(.122,.366,.027),.016,.015)
        m.beam("brass",(-.029,.406,0),(.166,.25,0),.049,.047)
        m.pin("tar",(.106,.333,0),(.217,.491,.003),.027)
        m.bead("brass",(.217,.491,.003),.044)
    m.torus("brass",(0,.226,0),Z,.274,.021,35,7)
    m.torus("coal",(0,.226,0),Z,.248,.009,36,6)
    for i in range(7):
        a=-1.047+.349*i
        v=(sin(a),cos(a),0)
        m.pin("brass",plus((0,.226,0),v,.257),plus((0,.226,0),v,.358 if i%2 else .317),.018,.006)


def jib(m,arm):
    """An offset crane leaves the lip traversable under its iron eye."""
    circle(m,"wrought",[(-.18,.27),(.082,.299),(.128,.25),(.251,.191)],12)
    bolts(m,(0,.12,0),10,.236)
    circle(m,"oak",[(.208,.194),(2.93,.155),(4.18,.119),(4.445,.081)],12)
    for y in (.341,.445,1.586,1.661,2.921,3.54,3.77,4.063,4.209):
        m.torus("wrought",(0,y,0),Y,.196-y*.015,.022,16,6)
    m.beam("oak",(.314,3.518,0),(-arm-.242,3.843,0),.199,.186,Z)
    m.beam("patina",(-.027,2.32,0),(-1.377,3.688,0),.118,.163,Z)
    for s in (-1,1):
        m.pin("tar",(.04,4.233,s*.065),(-arm,3.889,s*.069),.027,n=7)
        m.pin("brass",(-arm,3.778,s*.066),(-arm,3.778,s*.189),.139,n=17)
        m.torus("edge",(-arm,3.778,s*.183),Z,.119,.019)
        m.pin("tar",(-arm,3.748,s*.112),(-arm,3.236,s*.067),.026,n=6)
        m.pin("edge",(-arm,3.778,.21*s),(-arm,3.778,.24*s),.052,n=7)
        m.tube("brass",[(0,1.91,s*.121),(-.389,2.573,s*.081),
                (-.877,3.114,s*.079),(-1.674,3.704,s*.074)],[.026,.018,.016,.013],7)
    m.wrap("linen",(0,1.053,0),(0,1.403,0),.199,.026,7,steps=14)
    m.wrap("linen",(-.287,3.589,0),(-.651,3.641,0),.153,.024,8)
    m.torus("patina",(-arm,3.219,0),X,.119,.029)
    eye=(-arm,2.8,0)
    m.torus("wrought",eye,Z,.352,.071,36,11)
    m.torus("brine",eye,Z,.286,.034,32,8)
    m.pin("patina",plus(eye,Z,-.061),plus(eye,Z,.061),.081,n=12)
    m.torus("edge",eye,Z,.087,.024,17,7)
    for a in angle_at(3):
        direction=(sin(a),cos(a),0)
        m.tube("brass",[plus(eye,direction,r)for r in (.063,.127,.27,.333)],
               [.031,.018,.012,.038],7)
    for j in range(12):
        a=tau*j/12
        v=(cos(a),sin(a),0)
        p=plus(eye,v,.35)
        m.pin("brass",plus(p,Z,-.087),plus(p,Z,.087),.033,n=7)
        if j%3==0:
            m.pin("brine",plus(eye,v,.351),plus(eye,v,.443),.061,.014,n=6)
    m.tube("brass",[(.003,4.358,0),(.003,4.539,0),(.003,4.703,0)],[.107,.057,.003],8)
